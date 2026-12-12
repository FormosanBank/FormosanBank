"""welcome_page: the Welcome page's generated totals and its two summary figures."""

import re
from pathlib import Path

import pytest

import site_stats
import translated_editions
import welcome_page as wp

FIXTURES = Path(__file__).parent / "fixtures" / "statistics"


@pytest.fixture
def rows():
    return site_stats.load_stats(FIXTURES)


def _row(language: str, words: int, transcribed_s: float = 0.0, untranscribed_s: float = 0.0) -> dict:
    return {"language_name": language, "word_count": words, "transcribed_audio_seconds": transcribed_s,
            "untranscribed_audio_seconds": untranscribed_s}


def test_totals_sentence_counts_languages_beyond_16_as_dormant():
    # Maintainer, 2026-12-12: "There are only 16 extant languages, so any additional are dormant."
    rows = [_row(f"L{i}", 1_000_000) for i in range(19)]
    rows[0]["transcribed_audio_seconds"] = 723.7 * 3600
    rows[0]["untranscribed_audio_seconds"] = 47.8 * 3600
    assert wp.totals_sentence(rows) == (
        "Currently, the corpus covers 19 languages, including 16 extant languages and three dormant "
        "languages. In total, the current public corpus includes about 19.0 million words and 772 hours "
        "of audio, 724 of them transcribed."
    )


def test_totals_sentence_singular_dormant_and_none():
    one = [_row(f"L{i}", 10) for i in range(17)]
    assert "16 extant languages and one dormant language." in wp.totals_sentence(one)
    none = [_row(f"L{i}", 10) for i in range(16)]
    assert "including 16 extant languages. In total" in wp.totals_sentence(none)


def test_languages_without_words_are_not_counted():
    rows = [_row(f"L{i}", 10) for i in range(17)] + [_row("Empty", 0)]
    assert wp.totals_sentence(rows).startswith("Currently, the corpus covers 17 languages")


def test_fill_welcome_replaces_the_markers_and_writes_both_figures(rows, tmp_path):
    page = (
        "Intro.\n\n"
        f"{wp.TOTALS_START}placeholder{wp.TOTALS_END} Much of it is translated.\n\n"
        f"{wp.FIGURES_START}{wp.FIGURES_END}\n\nMore.\n"
    )
    out = wp.fill_welcome(page, rows, tmp_path)
    assert "placeholder" not in out
    assert f"{wp.TOTALS_START}Currently, the corpus covers " in out
    assert f"{wp.TOTALS_END} Much of it is translated." in out
    assert "](figures/scale-ladder.svg)" in out and "](figures/audio-hours.svg)" in out
    ladder = (tmp_path / "figures" / "scale-ladder.svg").read_text(encoding="utf-8")
    audio = (tmp_path / "figures" / "audio-hours.svg").read_text(encoding="utf-8")
    assert "FormosanBank: median language" in ladder and "Brown Corpus" in ladder
    assert "LibriSpeech" in audio and "Whisper (2022) was trained on 680,000 h" in audio


def test_fill_welcome_without_markers_fails_loudly(rows, tmp_path):
    with pytest.raises(ValueError, match="WELCOME TOTALS"):
        wp.fill_welcome("No markers here.\n", rows, tmp_path)


def test_the_real_welcome_page_has_both_marker_pairs():
    text = (Path(__file__).resolve().parents[2] / "docs/site/en-us/README.md").read_text(encoding="utf-8")
    for marker in (wp.TOTALS_START, wp.TOTALS_END, wp.FIGURES_START, wp.FIGURES_END):
        assert text.count(marker) == 1, marker


def test_translated_editions_drop_figures_they_cannot_redraw(tmp_path):
    # Only word-growth figures are redrawn in translated editions; the Welcome page's and the
    # dictionary figures are dropped even if their alt text were approved.
    approved = {"Alt": "譯"}
    markdown = (
        "![Alt](figures/scale-ladder.svg)\n"
        "![Alt](figures/amis-dictionaries-growth.svg)\n"
        "![Alt](figures/amis-dictionaries.svg)\n"
    )
    out = translated_editions._translate_figures(markdown, "README.md", tmp_path, tmp_path, approved, [])
    assert not re.search(r"figures/", out)
