"""Language pages and growth figures for the documentation site.

Generated when the site is built, never committed:

* ``languages/README.md`` -- every language with data, linked to its page;
* ``languages/<language>.md`` -- one per language: its statistics, a table per
  dialect when ``dialects.csv`` lists two or more dialects for it (files
  without a dialect are "unknown"), the corpora with data for it, and a growth
  figure;
* growth figures for the corpora index page: all data, and all data except
  the Wikipedias corpus;
* dictionary figures (headwords and unique spellings, by dialect and over
  time) for the corpora index page and for each language with dictionaries.

Current numbers come from ``statistics/*_corpora_stats.csv`` (via site_stats);
growth over time from ``statistics/language_history.csv`` (written by
QC/language_history.py); dictionary counts from
``statistics/dictionary_history.csv`` (written by QC/dictionary_history.py).

Figures (maintainer, 2026-12-12, statistics decision page): wide, 6.4 x 4.0
inches, so that two sit side by side on a laptop screen; log scales. The
corpora index page's growth figures follow the October 2026 talk figure the
maintainer picked for that page, with a segmented-words line added; the
language pages' growth figures use the same style, with the legend moved to
where it covers no line or value (round 3 of the same page: "Corpora-page style on every
language page (with the legend moved)"). Dictionary figures show only
headwords and unique spellings.
"""

from __future__ import annotations

import csv
import datetime as dt
import io
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

import site_stats

# Every word-growth figure (the corpora index page's two and each language's):
# the talk figure's lines plus segmented words, each line ending in its current
# value. Segmented and glossed counts are often equal; segmented is drawn as a
# wide, light band under the glossed line so neither hides the other.
MAIN_SERIES = (
    ("words", "Total words"),
    ("zho_transl_count", "Translated into Mandarin"),
    ("transcribed_words", "Transcribed words"),
    ("segmented_words", "Segmented words"),
    ("glossed_words", "Glossed words"),
)
MAIN_COLORS = ("#1F2A44", "#B5123A", "#2F6DB5", "#C98A00", "#2E8B57")
MAIN_STYLES = (
    {"linewidth": 2.6},
    {"linewidth": 2.0},
    {"linewidth": 2.0},
    {"linewidth": 4.5, "alpha": 0.55, "zorder": 2},
    {"linewidth": 1.8},
)
DICTIONARY_SERIES = (
    ("headwords", "Headwords (entries with a definition)"),
    ("unique_spellings", "Unique spellings (standard)"),
)
DICTIONARY_COLORS = ("#1F2A44", "#C98A00")
FIGURE_SIZE = (6.4, 4.0)  # inches; maintainer, 2026-12-12: "Wide (6.4 × 4.0 in)"
ALL_DIALECTS = ""  # dictionary_history.csv: the dialect of a language's pooled row
EXCLUDED_FROM_SECOND_FIGURE = frozenset({"Wikipedias"})
# Dated notes on the "All FormosanBank data" figure (English site only).
ALL_DATA_NOTES = (
    ("2026-10-18T00:00:00+00:00",
     "Wikipedias: 490 duplicate copies\nof articles removed (−1.3M words\nthat had been counted twice)"),
)
# The same change on each language page it affected (English site only).
# Words are those in the removed copies (corpus_counts rules); Seediq's page
# fell by less because the same change restored cut-off Seediq text.
LANGUAGE_NOTES = {
    language: (("2026-10-18T00:00:00+00:00", text),)
    for language, text in {
        "Amis": "Wikipedias: 108 duplicate copies\nof articles removed (−1.13M words\nthat had been counted twice)",
        "Atayal": "Wikipedias: 81 duplicate copies\nof articles removed (−26k words\nthat had been counted twice)",
        "Paiwan": "Wikipedias: 17 duplicate copies\nof articles removed (−7k words\nthat had been counted twice)",
        "Sakizaya": "Wikipedias: 194 duplicate copies\nof articles removed (−82k words\nthat had been counted twice)",
        "Seediq": "Wikipedias: 90 duplicate copies\nof articles removed (−65k words\nthat had been counted twice);\n9k words of cut-off text restored",
    }.items()
}
LANGUAGES_DIR = "languages"
GLOSS_DICTIONARIES = Path(__file__).resolve().parents[2] / "Glossing" / "GlossDictionaries"


def gloss_dictionary_section(language: str) -> list[str]:
    """The language's ruled gloss codes, read from Glossing/GlossDictionaries.

    The TSV is the single source of truth (tests/glossing/test_gloss_dictionaries.py
    keeps it in step with the conversion tables); the site renders it directly,
    so there is nothing to sync by hand. No TSV, no section.
    """
    path = GLOSS_DICTIONARIES / f"{language}.tsv"
    if not path.exists():
        return []
    with path.open(encoding="utf-8") as handle:
        rows = [row for row in csv.DictReader(handle, delimiter="\t") if row.get("gloss")]
    if not rows:
        return []
    lines = [
        "## Ruled gloss codes",
        "",
        "Gloss codes that FormosanBank's standard gloss tier maps onto for this language, "
        "with their meanings. A code that is **not** in this table is an original source "
        "gloss whose standardization is still to be decided.",
        "",
        "| Gloss | Meaning |",
        "| --- | --- |",
    ]
    for row in sorted(rows, key=lambda r: r["gloss"]):
        lines.append(f"| `{row['gloss']}` | {row['definition']} |")
    lines.append("")
    return lines


@dataclass(frozen=True)
class Point:
    date: dt.datetime
    values: dict[str, int]


def language_slug(name: str) -> str:
    return name.casefold().replace(" ", "-")


def load_history(path: Path) -> list[dict]:
    if not Path(path).is_file():
        return []
    with open(path, newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def growth_series(
    history: list[dict],
    *,
    language: str | None = None,
    exclude_corpora: frozenset[str] = frozenset(),
) -> list[Point]:
    """One point per commit: the counts summed over the selected rows.

    Every commit in the history gets a point (a language absent at a commit
    counts zero), so lines don't interpolate across commits that removed data.
    """
    fields = [f for f, _ in MAIN_SERIES]
    order: list[str] = []
    dates: dict[str, str] = {}
    sums: dict[str, dict[str, int]] = {}
    for row in history:
        commit = row["commit"]
        if commit not in dates:
            order.append(commit)
            dates[commit] = row["date"]
            sums[commit] = {f: 0 for f in fields}
        if language is not None and row["language"] != language:
            continue
        if row["corpus"] in exclude_corpora:
            continue
        for field in fields:
            sums[commit][field] += int(row.get(field) or 0)
    return _carry_to_today([Point(dt.datetime.fromisoformat(dates[c]), sums[c]) for c in order])


def _carry_to_today(points: list[Point]) -> list[Point]:
    if points:
        # Steps are drawn from each change to the next; carry the last state to
        # today so the most recent change is visible.
        last = points[-1]
        today = dt.datetime.now(last.date.tzinfo)
        if today > last.date:
            points.append(Point(today, dict(last.values)))
    return points


def _human(value, _position=None) -> str:
    """1234567 -> 1.2M; 23000 -> 23k."""
    if value <= 0:
        return "0"
    for size, suffix in ((1e9, "B"), (1e6, "M"), (1e3, "k")):
        if value >= size:
            q = value / size
            return f"{q:.0f}{suffix}" if q >= 10 or q == int(q) else f"{q:.1f}{suffix}"
    return f"{value:.0f}"


def _pyplot():
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    matplotlib.rcParams["svg.hashsalt"] = "formosanbank"
    return matplotlib, plt


def _svg(fig, plt) -> str:
    fig.tight_layout()
    buffer = io.StringIO()
    fig.savefig(buffer, format="svg", metadata={"Date": None})
    plt.close(fig)
    return buffer.getvalue()


def _end_labels(ax, ends: list[tuple[object, float, str]]) -> None:
    """Write each line's last value beside its end, nudged apart so none overlap.

    ``ends``: (x, y, colour) per line. Positions are spread in log space, at
    least a fixed share of the axis's decades apart.
    """
    import math

    if not ends:
        return
    low, high = ax.get_ylim()
    gap = 0.065 * (math.log10(high) - math.log10(low))
    placed: list[float] = []
    for x, y, colour in sorted(ends, key=lambda end: end[1]):
        position = math.log10(y)
        if placed and position - placed[-1] < gap:
            position = placed[-1] + gap
        placed.append(position)
        ax.annotate(_human(y), (x, 10 ** position), xytext=(4, 0), textcoords="offset points",
                    va="center", color=colour, fontsize=9.5, fontweight="bold", annotation_clip=False)


def _decade_floor(ax, values: list[float]) -> None:
    """Start a log y axis at the decade below the smallest value, so it has a labelled tick there.

    When the smallest value is less than 25% above that decade, its line would
    lie on the bottom axis line, so the axis starts one decade lower.
    """
    import math

    positive = [v for v in values if v > 0]
    if positive:
        low = min(positive)
        floor = 10 ** math.floor(math.log10(low))
        if low < floor * 1.25:
            floor /= 10
        ax.set_ylim(bottom=floor)


def _log_axis(axis) -> None:
    from matplotlib.ticker import FuncFormatter, LogLocator, NullFormatter

    axis.set_major_locator(LogLocator(base=10))
    axis.set_major_formatter(FuncFormatter(_human))
    axis.set_minor_formatter(NullFormatter())


# Where a language page's legend may go, in order of preference; the first
# that covers no line and no end value is used.
LEGEND_PLACES = (
    "lower right", "upper left", "lower left", "upper right",
    "center left", "center right", "lower center", "upper center", "center",
)
LEGEND_CLEARANCE_PX = 6  # space kept between the legend and any line or value


def _step_segments(ax) -> list[tuple[float, float, float, float]]:
    """Every drawn line's horizontal and vertical pieces, in display pixels.

    The lines are drawn with drawstyle="steps-post": from each point the line
    runs flat to the next date, then straight up or down to the next value.
    A piece touching a missing value (a zero on the log axis) is not drawn.
    """
    import math

    pieces = []
    for line in ax.get_lines():
        points = ax.transData.transform(line.get_xydata())
        for (x0, y0), (x1, y1) in zip(points, points[1:]):
            if any(math.isnan(v) for v in (x0, y0, x1, y1)):
                continue
            pieces.append((x0, y0, x1, y0))  # flat
            pieces.append((x1, y0, x1, y1))  # up or down
    return pieces


def _covers(box, piece) -> bool:
    """Whether a horizontal or vertical piece passes through the box."""
    x0, y0, x1, y1 = piece
    return (min(x0, x1) <= box.x1 and max(x0, x1) >= box.x0
            and min(y0, y1) <= box.y1 and max(y0, y1) >= box.y0)


def _legend_is_clear(fig, ax, legend) -> bool:
    """Whether the legend covers no line and no end-of-line value."""
    renderer = fig.canvas.get_renderer()
    box = legend.get_window_extent(renderer).padded(LEGEND_CLEARANCE_PX)
    if any(_covers(box, piece) for piece in _step_segments(ax)):
        return False
    return not any(box.overlaps(text.get_window_extent(renderer)) for text in ax.texts)


def _place_legend_clear(fig, ax, **options):
    """Put the legend at the first place in LEGEND_PLACES where it covers nothing.

    When every place inside the plot covers something, the legend goes below
    the plot, outside it.
    """
    fig.tight_layout()
    for place in LEGEND_PLACES:
        legend = ax.legend(loc=place, **options)
        fig.canvas.draw()
        if _legend_is_clear(fig, ax, legend):
            return legend
        legend.remove()
    return ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.28), ncol=3, **options)


NOTE_HEIGHTS = (0.56, 0.46, 0.66, 0.36, 0.76, 0.26, 0.86)  # tried in order, axes fraction
NOTE_CLEARANCE_PX = 10  # more than the legend's: lines are measured at their centre, not their width


def _draw_notes(fig, ax, notes, *, bottom: float) -> None:
    """Each note: a dashed vertical line from ``bottom`` (axes fraction) to the
    top, and its text to the left, at the first of NOTE_HEIGHTS where the text
    covers no line and no end value.

    The line is drawn in data units, as an unlabelled line, so that
    _place_legend_clear (which reads ax.get_lines()) keeps the legend off it.
    """
    if not notes:
        return
    fig.tight_layout()
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    segments = _step_segments(ax)  # the data lines only, before any note line
    taken = [t.get_window_extent(renderer) for t in ax.texts]
    ylim = ax.get_ylim()
    to_data = ax.transData.inverted()
    for date, text in notes:
        when = dt.datetime.fromisoformat(date)
        label = ax.text(when, NOTE_HEIGHTS[0], text + " ", transform=ax.get_xaxis_transform(),
                        ha="right", va="center", fontsize=7.5, color="#555555")
        for height in NOTE_HEIGHTS:
            label.set_y(height)
            box = label.get_window_extent(renderer).padded(NOTE_CLEARANCE_PX)
            if not any(_covers(box, p) for p in segments) and not any(box.overlaps(t) for t in taken):
                break
        taken.append(label.get_window_extent(renderer))
        low = to_data.transform(ax.transAxes.transform((0, bottom)))[1]
        ax.plot([when, when], [low, ylim[1]], color="#777777", linestyle="--", linewidth=0.8)
    ax.set_ylim(ylim)


def render_growth_svg(
    series: list[Point],
    title: str,
    labels: dict[str, str] | None = None,
    *,
    legend: str = "lower right",
    notes: tuple[tuple[str, str], ...] = (),
) -> str:
    """A word-growth figure as SVG text: wide, log y axis, MAIN_SERIES lines,
    each line ending in its current value.

    ``legend``: a matplotlib legend location (the corpora index page's figures
    use "lower right"), or "clear" for the first place in LEGEND_PLACES that
    covers no line and no value (the language pages).
    ``labels`` translates the axis label ("ylabel") and the series names
    (keyed by their English names); translated editions pass it.
    ``notes``: (ISO date, text) pairs, each drawn as a dashed vertical line
    with its text to the left. English only: translated editions pass none.
    """
    labels = labels or {}
    matplotlib, plt = _pyplot()
    import matplotlib.dates as mdates

    style = {"font.family": "STIXGeneral", "mathtext.fontset": "stix",
             "axes.spines.top": False, "axes.spines.right": False}
    with matplotlib.rc_context(style):
        fig, ax = plt.subplots(figsize=FIGURE_SIZE)
        plotted = 0
        ends: list[tuple[object, float, str]] = []
        values: list[float] = []
        for (field, label), color, line_style in zip(MAIN_SERIES, MAIN_COLORS, MAIN_STYLES):
            xs = [p.date for p in series]
            # log scale: a zero has no position, so it is a gap in the line
            ys = [p.values[field] if p.values[field] > 0 else float("nan") for p in series]
            if any(y == y for y in ys):  # at least one non-NaN
                ax.plot(xs, ys, label=labels.get(label, label), color=color, drawstyle="steps-post", **line_style)
                plotted += 1
                values += [y for y in ys if y == y]
                if ys[-1] == ys[-1]:
                    ends.append((xs[-1], ys[-1], color))
        ax.set_yscale("log")
        _log_axis(ax.yaxis)
        _decade_floor(ax, values)
        _end_labels(ax, ends)
        _draw_notes(fig, ax, notes, bottom=0 if legend == "clear" else 0.36)
        ax.grid(True, axis="y", which="major", color="#e5e5e5")
        ax.set_title(title, fontsize=12.5)
        ax.set_ylabel(labels.get("ylabel", "Words (log scale)"))
        ax.xaxis.set_major_locator(mdates.MonthLocator(bymonth=(1, 7)))
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m"))
        for tick in ax.get_xticklabels():
            tick.set_rotation(45)
            tick.set_horizontalalignment("right")
        if plotted:
            if legend == "clear":
                _place_legend_clear(fig, ax, fontsize=8.5, frameon=False)
            else:
                ax.legend(loc=legend, fontsize=8.5, frameon=False)
        return _svg(fig, plt)


# ---------- dictionaries ----------

def load_dictionary_history(path: Path) -> list[dict]:
    """Rows of statistics/dictionary_history.csv; [] when there is none yet."""
    return load_history(path)


def dictionary_series(history: list[dict], *, language: str | None = None) -> list[Point]:
    """One point per commit: headwords and unique spellings, from the pooled rows.

    With no ``language``, the sum over languages of each language's pooled row
    (a spelling is unique within its language). A commit before the language
    had a dictionary counts zero.
    """
    order: list[str] = []
    dates: dict[str, str] = {}
    sums: dict[str, dict[str, int]] = {}
    for row in history:
        commit = row["commit"]
        if commit not in dates:
            order.append(commit)
            dates[commit] = row["date"]
            sums[commit] = {f: 0 for f, _ in DICTIONARY_SERIES}
        if row["dialect"] != ALL_DIALECTS or (language is not None and row["language"] != language):
            continue
        for field, _label in DICTIONARY_SERIES:
            sums[commit][field] += int(row[field])
    return _carry_to_today([Point(dt.datetime.fromisoformat(dates[c]), sums[c]) for c in order])


def dictionary_bars(history: list[dict], *, language: str | None = None) -> list[tuple[str, int, int]]:
    """(label, headwords, unique spellings) per dialect at the latest commit.

    With no ``language``: every language and dialect, labelled
    "Language · dialect", grouped by language (most headwords first),
    "unknown" last within a language. With a language: its dialects.
    """
    if not history:
        return []
    last = history[-1]["commit"]
    rows = [r for r in history if r["commit"] == last and r["dialect"] != ALL_DIALECTS
            and (language is None or r["language"] == language)]
    totals: dict[str, int] = defaultdict(int)
    for r in rows:
        totals[r["language"]] += int(r["headwords"])
    rows.sort(key=lambda r: (-totals[r["language"]], r["language"], r["dialect"] == "unknown",
                             -int(r["headwords"]), r["dialect"]))
    return [
        (r["dialect"] if language else f"{r['language']} · {r['dialect']}",
         int(r["headwords"]), int(r["unique_spellings"]))
        for r in rows
    ]


def render_dictionary_bars_svg(bars: list[tuple[str, int, int]], title: str) -> str:
    """Paired horizontal bars, log x axis: headwords and unique spellings per dialect."""
    matplotlib, plt = _pyplot()
    height = max(2.2, 0.26 * len(bars) + 1.3)
    fig, ax = plt.subplots(figsize=(FIGURE_SIZE[0], height))
    width = 0.4
    positions = list(range(len(bars)))
    for offset, index, (_field, label), color, text_color in (
        (-width / 2, 1, DICTIONARY_SERIES[0], DICTIONARY_COLORS[0], "#222222"),
        (width / 2, 2, DICTIONARY_SERIES[1], DICTIONARY_COLORS[1], "#7a5600"),
    ):
        values = [bar[index] for bar in bars]
        ax.barh([y + offset for y in positions], values, width, color=color, label=label)
        for y, value in zip(positions, values):
            ax.text(value * 1.12, y + offset, f"{value:,}", va="center", fontsize=7.5, color=text_color)
    ax.set_yticks(positions, [bar[0] for bar in bars])
    ax.invert_yaxis()
    ax.set_xscale("log")
    ax.set_xlim(50, max(bar[1] for bar in bars) * 8)
    _log_axis(ax.xaxis)
    ax.set_xlabel("Entries (log scale)")
    ax.set_title(title, fontsize=12)
    ax.grid(True, axis="x", color="#eeeeee")
    ax.set_axisbelow(True)
    ax.legend(loc="lower right", frameon=False, fontsize=8.5)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    return _svg(fig, plt)


def render_dictionary_growth_svg(series: list[Point], title: str) -> str:
    """Headwords and unique spellings over time, log y axis."""
    matplotlib, plt = _pyplot()
    import matplotlib.dates as mdates

    fig, ax = plt.subplots(figsize=FIGURE_SIZE)
    # Start at the first commit with a dictionary; before it every count is zero.
    first = next((i for i, p in enumerate(series) if p.values["headwords"] > 0), None)
    shown = series[first:] if first is not None else []
    ends: list[tuple[object, float, str]] = []
    values: list[float] = []
    for (field, label), color, linewidth in zip(DICTIONARY_SERIES, DICTIONARY_COLORS, (2.6, 2.0)):
        xs = [p.date for p in shown]
        ys = [p.values[field] if p.values[field] > 0 else float("nan") for p in shown]
        if any(y == y for y in ys):
            ax.plot(xs, ys, label=label, color=color, linewidth=linewidth, drawstyle="steps-post")
            values += [y for y in ys if y == y]
            ends.append((xs[-1], ys[-1], color))
    ax.set_yscale("log")
    _log_axis(ax.yaxis)
    _decade_floor(ax, values)
    _end_labels(ax, ends)
    locator = mdates.AutoDateLocator()
    ax.xaxis.set_major_locator(locator)
    ax.xaxis.set_major_formatter(mdates.ConciseDateFormatter(locator))
    ax.set_ylabel("Entries (log scale)")
    ax.set_title(title, fontsize=12)
    ax.grid(True, axis="y", color="#e5e5e5")
    if shown:
        ax.legend(loc="lower right", frameon=False, fontsize=8.5)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    return _svg(fig, plt)


DICTIONARY_NOTE = (
    "Dictionaries and word lists. A headword is an entry with a definition; unique spellings counts "
    "each standard spelling once within a language (on the bars, once within a dialect, so a "
    "language's bars can add up to more than its total). Log scales; each step of the second figure "
    "is a change to the published corpus on `main`."
)


def dictionary_figures_markdown(
    figures_dir: Path, history: list[dict], *, language: str | None, prefix: str, heading: str
) -> str:
    """Write the two dictionary figures; return the Markdown that shows them ("" if none)."""
    bars = dictionary_bars(history, language=language)
    if not bars:
        return ""
    name = language or "All languages"
    by = "dialect" if language else "language and dialect"
    figures_dir.mkdir(parents=True, exist_ok=True)
    (figures_dir / f"{prefix}dictionaries.svg").write_text(
        render_dictionary_bars_svg(bars, f"{name}: dictionary entries by {by}"), encoding="utf-8"
    )
    (figures_dir / f"{prefix}dictionaries-growth.svg").write_text(
        render_dictionary_growth_svg(dictionary_series(history, language=language), f"{name}: dictionaries over time"),
        encoding="utf-8",
    )
    return (
        f"{heading}\n\n{DICTIONARY_NOTE}\n\n"
        '<div class="fb-figure-pair" markdown>\n\n'
        f"![{name}: dictionary headwords and unique spellings by {by}, log scale](figures/{prefix}dictionaries.svg)\n"
        f"![{name}: dictionary headwords and unique spellings over time, log scale]"
        f"(figures/{prefix}dictionaries-growth.svg)\n\n"
        "</div>\n"
    )


def site_stats_relative(page) -> str:
    return f"the-bank-architecture/corpora/{page.slug}.md"


def language_page(
    language: str,
    stats_rows: list[dict],
    history: list[dict],
    corpus_pages: list,
    figure_name: str,
    multi: set[str],
    dictionaries: str = "",
) -> str:
    rows = [row for row in stats_rows if row["language_name"] == language]
    totals = site_stats.aggregate(rows, lambda _row: language)[language]
    by_corpus = site_stats.aggregate(rows, lambda row: row["corpus"])
    labels = {page.corpus: page for page in corpus_pages}
    lines = [
        f"# {language}",
        "",
        f"FormosanBank holds {site_stats.fmt_count(totals['word_count'])} words of {language}, "
        f"in {len(by_corpus)} corpus{'es' if len(by_corpus) != 1 else ''}. These numbers are "
        "generated from the corpus statistics every time the site is published.",
        "",
        "## Statistics",
        "",
        site_stats.markdown_table([language], [totals]),
        "",
    ]
    dialects = site_stats.dialect_table(stats_rows, language, multi=multi)
    if dialects:
        lines += [
            "## Dialects",
            "",
            "One column per dialect; *unknown* is data whose source does not record the dialect.",
            "",
            dialects,
            "",
        ]
    lines += ["## Corpora", ""]
    for corpus in sorted(by_corpus, key=lambda c: (-(by_corpus[c]["word_count"] or 0), c)):
        page = labels.get(corpus)
        name = f"[{page.nav_label}](../{site_stats_relative(page)})" if page else corpus
        lines.append(f"* {name}: {site_stats.fmt_count(by_corpus[corpus]['word_count'])} words")
    lines += [""]
    lines += gloss_dictionary_section(language)
    lines += [
        "",
        "## Growth over time",
        "",
        f"![Growth of {language} in FormosanBank: total, Mandarin-translated, transcribed, segmented "
        f"and glossed words over time, log scale](figures/{figure_name})",
        "",
        "Each step is a change to the published corpus on `main`, counted with today's counting rules. "
        "A line starts where its count first rises above zero.",
        "",
    ]
    if dictionaries:
        lines.append(dictionaries)
    return "\n".join(lines)


def languages_index(stats_rows: list[dict], names: list[str]) -> str:
    totals = site_stats.aggregate(stats_rows, lambda row: row["language_name"])
    lines = [
        "# Languages",
        "",
        "Statistics and growth for each language in FormosanBank. Click a language for its page.",
        "",
        "| Language | Words | Corpora |",
        "| --- | ---: | ---: |",
    ]
    for name in sorted(names, key=lambda n: (-(totals[n]["word_count"] or 0), n)):
        corpora = len({row["corpus"] for row in stats_rows if row["language_name"] == name and row["word_count"]})
        lines.append(
            f"| [{name}]({language_slug(name)}.md) | {site_stats.fmt_count(totals[name]['word_count'])} | {corpora} |"
        )
    return "\n".join(lines) + "\n"


def write_language_pages(
    staging: Path, stats_rows: list[dict], history: list[dict], corpus_pages: list,
    dictionary_history: list[dict] | None = None,
) -> list[str]:
    """Write the language pages and figures into the English staging tree.

    Returns the language names, alphabetically (the nav order).
    """
    multi = site_stats.multi_dialect_languages()
    names = sorted(
        {row["language_name"] for row in stats_rows if row["word_count"]},
    )
    out = staging / LANGUAGES_DIR
    (out / "figures").mkdir(parents=True, exist_ok=True)
    for name in names:
        figure = f"{language_slug(name)}-growth.svg"
        (out / "figures" / figure).write_text(
            render_growth_svg(
                growth_series(history, language=name), f"{name}: words over time", legend="clear",
                notes=LANGUAGE_NOTES.get(name, ()),
            ),
            encoding="utf-8",
        )
        dictionaries = dictionary_figures_markdown(
            out / "figures", dictionary_history or [], language=name,
            prefix=f"{language_slug(name)}-", heading="## Dictionaries",
        )
        (out / f"{language_slug(name)}.md").write_text(
            language_page(name, stats_rows, history, corpus_pages, figure, multi, dictionaries),
            encoding="utf-8",
        )
    (out / "README.md").write_text(languages_index(stats_rows, names), encoding="utf-8")
    return names


def write_main_figures(
    figures_dir: Path, history: list[dict], dictionary_history: list[dict] | None = None
) -> str:
    """Write the corpus-wide figures; return the Markdown that shows them."""
    figures_dir.mkdir(parents=True, exist_ok=True)
    (figures_dir / "growth-all.svg").write_text(
        render_growth_svg(growth_series(history), "All FormosanBank data", notes=ALL_DATA_NOTES),
        encoding="utf-8",
    )
    (figures_dir / "growth-without-wikipedias.svg").write_text(
        render_growth_svg(
            growth_series(history, exclude_corpora=EXCLUDED_FROM_SECOND_FIGURE),
            "All data except Wikipedias",
        ),
        encoding="utf-8",
    )
    growth = (
        "#### Growth over time\n\n"
        "Words over time, log scale; each step is a change to the published corpus on `main`, "
        "counted with today's counting rules. The second figure leaves out the Wikipedias corpus.\n\n"
        '<div class="fb-figure-pair" markdown>\n\n'
        "![All FormosanBank data: total, Mandarin-translated, transcribed, segmented and glossed words "
        "over time](figures/growth-all.svg)\n"
        "![FormosanBank data except Wikipedias: total, Mandarin-translated, transcribed, segmented and "
        "glossed words over time](figures/growth-without-wikipedias.svg)\n\n"
        "</div>\n"
    )
    dictionaries = dictionary_figures_markdown(
        figures_dir, dictionary_history or [], language=None, prefix="", heading="#### Dictionaries"
    )
    return growth + ("\n" + dictionaries if dictionaries else "")


LANGUAGES_NAV_ANCHOR = "* [Corpora](the-bank-architecture/corpora/README.md)"


def languages_nav(summary: str, names: list[str]) -> str:
    """Add a Languages entry (with one sub-entry per language) before Corpora."""
    import re

    match = re.search(r"(?m)^(?P<indent>[ \t]*)\* \[[^\]]+\]\(the-bank-architecture/corpora/README\.md\)", summary)
    if not match:
        raise ValueError("SUMMARY.md has no Corpora entry to put Languages beside")
    indent = match.group("indent")
    entries = [f"{indent}* [Languages]({LANGUAGES_DIR}/README.md)"] + [
        f"{indent}  * [{name}]({LANGUAGES_DIR}/{language_slug(name)}.md)" for name in names
    ]
    return summary[: match.start()] + "\n".join(entries) + "\n" + summary[match.start():]
