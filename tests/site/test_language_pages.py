"""language_pages: per-language pages and the wide, log-scale growth figures."""

import re
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

import language_pages as lp
import prepare_site
import site_stats

HISTORY = [
    # commit 1: Amis only
    {"date": "2025-01-01T00:00:00+00:00", "commit": "c1", "corpus": "A", "language": "Amis", "dialect": "Coastal",
     "words": "100", "transcribed_words": "40", "segmented_words": "0", "glossed_words": "0",
     "zho_transl_count": "100", "eng_transl_count": "0"},
    # commit 2: Amis grows, Wikipedias adds Amis, Thao appears
    {"date": "2025-06-01T00:00:00+00:00", "commit": "c2", "corpus": "A", "language": "Amis", "dialect": "Coastal",
     "words": "150", "transcribed_words": "40", "segmented_words": "10", "glossed_words": "10",
     "zho_transl_count": "150", "eng_transl_count": "0"},
    {"date": "2025-06-01T00:00:00+00:00", "commit": "c2", "corpus": "Wikipedias", "language": "Amis", "dialect": "unknown",
     "words": "1000", "transcribed_words": "0", "segmented_words": "0", "glossed_words": "0",
     "zho_transl_count": "0", "eng_transl_count": "0"},
    {"date": "2025-06-01T00:00:00+00:00", "commit": "c2", "corpus": "B", "language": "Thao", "dialect": "unknown",
     "words": "7", "transcribed_words": "0", "segmented_words": "0", "glossed_words": "0",
     "zho_transl_count": "0", "eng_transl_count": "0"},
]


def test_growth_series_language_and_exclusion():
    amis = lp.growth_series(HISTORY, language="Amis")
    assert [p.values["words"] for p in amis][:2] == [100, 1150]
    thao = lp.growth_series(HISTORY, language="Thao")
    assert [p.values["words"] for p in thao][:2] == [0, 7]  # absent at c1 counts zero
    no_wiki = lp.growth_series(HISTORY, exclude_corpora=frozenset({"Wikipedias"}))
    assert [p.values["words"] for p in no_wiki][:2] == [100, 157]


def test_growth_series_extends_last_state_to_today():
    series = lp.growth_series(HISTORY)
    assert series[-1].values == series[-2].values
    assert series[-1].date > series[-2].date


def _size_in_inches(svg: str) -> tuple[float, float]:
    root = ET.fromstring(svg)
    return (float(root.get("width").removesuffix("pt")) / 72, float(root.get("height").removesuffix("pt")) / 72)


def test_language_figure_is_wide_and_in_the_corpora_page_style():
    # Maintainer, 2026-12-12: "Wide (6.4 × 4.0 in)", replacing the tall shape of 2026-10-18;
    # round 3: "Corpora-page style on every language page (with the legend moved)".
    svg = lp.render_growth_svg(lp.growth_series(HISTORY, language="Amis"), "Amis: words over time", legend="clear")
    assert _size_in_inches(svg) == pytest.approx((6.4, 4.0), abs=0.01)
    for label in ("Total words", "Translated into Mandarin", "Transcribed words", "Segmented words", "Glossed words"):
        assert label in svg
    # log axis labelled 10, 100, 1k (not 10^1, 10^2, 10^3), lines end in their values
    assert "<!-- 1k -->" in svg and "mathdefault" not in svg
    assert "<!-- 40 -->" in svg  # transcribed words at the last commit


def test_language_page_alt_text_is_the_translatable_label(rows):
    # translated editions find the language figure by this exact alt text
    import site_labels

    text = lp.language_page("Amis", rows, HISTORY, [], "amis-growth.svg", set())
    assert f"![{site_labels.FIGURE_ALT.format(language='Amis')}](figures/amis-growth.svg)" in text


def _capture_figure(monkeypatch):
    figures = []

    def keep(fig, plt):
        fig.tight_layout()
        fig.canvas.draw()
        figures.append(fig)
        return "<svg/>"

    monkeypatch.setattr(lp, "_svg", keep)
    return figures


def _drawn_points(ax, per_piece=200):
    """Points along every drawn line (flat then vertical pieces), in display pixels."""
    import numpy as np

    out = []
    for line in ax.get_lines():
        xy = ax.transData.transform(line.get_xydata())
        for (x0, y0), (x1, y1) in zip(xy, xy[1:]):
            if np.isnan([x0, y0, x1, y1]).any():
                continue
            t = np.linspace(0, 1, per_piece)
            out += list(zip(x0 + (x1 - x0) * t, np.full_like(t, y0)))
            out += list(zip(np.full_like(t, x1), y0 + (y1 - y0) * t))
    return out


def _flat_low_history():
    # Total words flat near the top; glossed words flat along the bottom for the whole
    # period: the bottom corners are covered, so "lower right" cannot be used.
    rows = []
    for i, date in enumerate(("2025-01-01", "2025-04-01", "2025-07-01", "2025-10-01", "2026-01-01")):
        rows.append({"date": f"{date}T00:00:00+00:00", "commit": f"c{i}", "corpus": "A", "language": "Amis",
                     "dialect": "", "words": "100000", "transcribed_words": "0", "segmented_words": "10",
                     "glossed_words": "10", "zho_transl_count": "0", "eng_transl_count": "0"})
    return rows


def test_language_legend_moves_off_the_lines(monkeypatch):
    figures = _capture_figure(monkeypatch)
    lp.render_growth_svg(lp.growth_series(_flat_low_history(), language="Amis"), "Amis", legend="clear")
    ax = figures[0].axes[0]
    legend = ax.get_legend()
    renderer = figures[0].canvas.get_renderer()
    box = legend.get_window_extent(renderer)
    assert legend._loc != 4  # 4 = "lower right", which the low flat line covers
    inside = [(x, y) for x, y in _drawn_points(ax) if box.x0 <= x <= box.x1 and box.y0 <= y <= box.y1]
    assert inside == []
    assert not any(box.overlaps(t.get_window_extent(renderer)) for t in ax.texts)


def test_corpora_figures_keep_the_legend_lower_right(monkeypatch):
    figures = _capture_figure(monkeypatch)
    lp.render_growth_svg(lp.growth_series(_flat_low_history()), "All FormosanBank data")
    assert figures[0].axes[0].get_legend()._loc == 4  # "lower right", as approved for that page


def test_main_figure_adds_mandarin_and_ends_each_line_in_its_value():
    series = lp.growth_series(HISTORY)
    assert [p.values["zho_transl_count"] for p in series][:2] == [100, 150]
    svg = lp.render_growth_svg(series, "All FormosanBank data")
    assert _size_in_inches(svg) == pytest.approx((6.4, 4.0), abs=0.01)
    for label in ("Total words", "Translated into Mandarin", "Transcribed words", "Segmented words", "Glossed words"):
        assert label in svg
    # end-of-line values: 1157 total words at c2 -> "1.2k"; 150 Mandarin -> "150"
    assert "<!-- 1.2k -->" in svg and "<!-- 150 -->" in svg


DICT_HISTORY = [
    {"date": "2026-12-11T00:00:00+00:00", "commit": "d1", "language": "Paiwan", "dialect": "Central",
     "headwords": "10", "unique_spellings": "9"},
    {"date": "2026-12-11T00:00:00+00:00", "commit": "d1", "language": "Paiwan", "dialect": "",
     "headwords": "10", "unique_spellings": "9"},
    {"date": "2026-12-12T00:00:00+00:00", "commit": "d2", "language": "Amis", "dialect": "Coastal",
     "headwords": "300", "unique_spellings": "250"},
    {"date": "2026-12-12T00:00:00+00:00", "commit": "d2", "language": "Amis", "dialect": "unknown",
     "headwords": "400", "unique_spellings": "390"},
    {"date": "2026-12-12T00:00:00+00:00", "commit": "d2", "language": "Amis", "dialect": "Xiuguluan",
     "headwords": "50", "unique_spellings": "50"},
    {"date": "2026-12-12T00:00:00+00:00", "commit": "d2", "language": "Amis", "dialect": "",
     "headwords": "750", "unique_spellings": "600"},
    {"date": "2026-12-12T00:00:00+00:00", "commit": "d2", "language": "Paiwan", "dialect": "Central",
     "headwords": "10", "unique_spellings": "9"},
    {"date": "2026-12-12T00:00:00+00:00", "commit": "d2", "language": "Paiwan", "dialect": "",
     "headwords": "10", "unique_spellings": "9"},
]


def test_dictionary_series_sums_the_pooled_language_rows():
    all_points = lp.dictionary_series(DICT_HISTORY)
    assert [(p.values["headwords"], p.values["unique_spellings"]) for p in all_points][:2] == [(10, 9), (760, 609)]
    amis = lp.dictionary_series(DICT_HISTORY, language="Amis")
    assert [p.values["headwords"] for p in amis][:2] == [0, 750]


def test_dictionary_bars_group_by_language_with_unknown_last():
    assert lp.dictionary_bars(DICT_HISTORY) == [
        ("Amis · Coastal", 300, 250), ("Amis · Xiuguluan", 50, 50), ("Amis · unknown", 400, 390),
        ("Paiwan · Central", 10, 9),
    ]
    assert lp.dictionary_bars(DICT_HISTORY, language="Paiwan") == [("Central", 10, 9)]
    assert lp.dictionary_bars([], language="Amis") == []


def test_dictionary_figures_are_written_only_where_there_are_dictionaries(tmp_path):
    markdown = lp.dictionary_figures_markdown(tmp_path, DICT_HISTORY, language="Amis",
                                              prefix="amis-", heading="## Dictionaries")
    assert markdown.startswith("## Dictionaries\n")
    assert "](figures/amis-dictionaries.svg)" in markdown and "](figures/amis-dictionaries-growth.svg)" in markdown
    bars = (tmp_path / "amis-dictionaries.svg").read_text(encoding="utf-8")
    growth = (tmp_path / "amis-dictionaries-growth.svg").read_text(encoding="utf-8")
    for svg in (bars, growth):
        assert "Headwords (entries with a definition)" in svg and "Unique spellings (standard)" in svg
        assert "Glossed words" not in svg and "Segmented words" not in svg
    assert _size_in_inches(growth) == pytest.approx((6.4, 4.0), abs=0.01)
    assert lp.dictionary_figures_markdown(tmp_path, DICT_HISTORY, language="Thao",
                                          prefix="thao-", heading="## Dictionaries") == ""
    assert not (tmp_path / "thao-dictionaries.svg").exists()


def test_figure_survives_all_zero_series():
    svg = lp.render_growth_svg(lp.growth_series(HISTORY, language="Kavalan"), "Kavalan")
    assert svg.startswith("<?xml")



@pytest.fixture
def rows():
    return site_stats.load_stats(Path(__file__).parent / "fixtures" / "statistics")


def test_language_page_sections_and_links(rows):
    pages = [prepare_site.CorpusPage("Mini", "mini", "Mini corpus", "", "", "")]
    multi = {"Amis", "Seediq", "Babuza-Favorlang"}
    text = lp.language_page("Amis", rows, HISTORY, pages, "amis-growth.svg", multi)
    assert text.startswith("# Amis\n")
    assert "FormosanBank holds 350 words of Amis, in 1 corpus." in text
    assert "## Dialects" in text and "| | Coastal | unknown |" in text
    assert "* [Mini corpus](../the-bank-architecture/corpora/mini.md): 350 words" in text
    assert "](figures/amis-growth.svg)" in text
    yami = lp.language_page("Yami", rows, HISTORY, pages, "yami-growth.svg", multi)
    assert "## Dialects" not in yami


def test_languages_nav_inserted_before_corpora():
    summary = "* Arch\n  * [Corpora](the-bank-architecture/corpora/README.md)\n    * [A](x.md)\n"
    out = lp.languages_nav(summary, ["Amis", "Thao"])
    assert out.index("[Languages](languages/README.md)") < out.index("[Corpora]")
    assert "    * [Amis](languages/amis.md)" in out


def test_real_stats_give_one_page_per_language(tmp_path):
    root = Path(prepare_site.__file__).resolve().parents[2]
    rows = site_stats.load_stats(root / "statistics")
    names = lp.write_language_pages(tmp_path, rows, [], prepare_site.load_corpus_pages(root))
    assert len(names) == len({r["language_name"] for r in rows if r["word_count"]})
    assert {"Amis", "Truku", "Seediq", "Babuza-Favorlang"} <= set(names)
    for name in names:
        assert (tmp_path / "languages" / f"{lp.language_slug(name)}.md").is_file()
        assert (tmp_path / "languages" / "figures" / f"{lp.language_slug(name)}-growth.svg").is_file()


def test_axis_starts_a_decade_lower_when_a_line_would_lie_on_it(monkeypatch):
    # Tsou on 2026-12-12: glossed words 10,049 would sit on an axis starting at 10k.
    figures = _capture_figure(monkeypatch)
    rows = [dict(row, glossed_words="10049", segmented_words="10049", words="90000") for row in _flat_low_history()]
    lp.render_growth_svg(lp.growth_series(rows, language="Amis"), "Tsou-like", legend="clear")
    assert figures[0].axes[0].get_ylim()[0] == pytest.approx(1000)
    rows = [dict(row, glossed_words="13000", segmented_words="13000", words="90000") for row in _flat_low_history()]
    lp.render_growth_svg(lp.growth_series(rows, language="Amis"), "30% above", legend="clear")
    assert figures[1].axes[0].get_ylim()[0] == pytest.approx(10000)
