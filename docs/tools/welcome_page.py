"""The Welcome page's generated totals and summary figures.

Maintainer, 2026-12-12 (statistics decision page): the word and audio totals
are generated when the site is built; the language sentence keeps its wording
("There are only 16 extant languages, so any additional are dormant. Easy
math. Otherwise wording is good."); audio is given as "Both: 771 hours of
audio, 724 of them transcribed"; and two of the October 2026 talk figures go
on the page, redrawn from the statistics at every build: the scale ladder with
FormosanBank on it (talk figure 03b) and transcribed audio hours per language
with reference lines (talk figure 10).

The reference sizes in both figures are fixed numbers, copied from the talk
figures' script (claudeplans/talk-figures-2026-10-19/make_figures.py, not in
git), with that script's source notes. Only the FormosanBank numbers update.
"""

from __future__ import annotations

import io
import statistics
from pathlib import Path

import site_stats

EXTANT_LANGUAGES = 16  # maintainer, 2026-12-12: "There are only 16 extant languages"
TOTALS_START = "<!-- WELCOME TOTALS START -->"
TOTALS_END = "<!-- WELCOME TOTALS END -->"
FIGURES_START = "<!-- WELCOME FIGURES START -->"
FIGURES_END = "<!-- WELCOME FIGURES END -->"
FIGURES_DIR = "figures"
LADDER_FIGURE = "scale-ladder.svg"
AUDIO_FIGURE = "audio-hours.svg"

# (label, size, colour key, source note as recorded in the talk-figures script)
REFERENCE_CORPORA = (
    ("Llama 3 training data (2024)*", 15_000_000_000_000, "grey", "Meta 2024: >15T tokens"),
    ("Enron SentCorpus", 13_800_000, "blue", "maintainer: 13.8 million words"),
    ("CHILDES (American English)", 12_400_000, "blue", "maintainer: 12.4m words"),
    ("Penn Treebank (POS-tagged)", 7_000_000, "blue", "Taylor, Marcus & Santorini 2003: ~7M"),
    ("Brown Corpus", 1_014_312, "blue", "Kučera & Francis: 1,014,312"),
    ("Adam, Eve & Sarah corpus", 672_429, "blue", "maintainer: 672,429 words"),
    ("NTU Corpus of Formosan Languages", 136_132, "blue", "maintainer: 136,132 words"),
)
# (hours, label): TIMIT 5.4 h; Switchboard-1 ~260 h (LDC97S62); LibriSpeech
# ~1,000 h (Panayotov et al. 2015). Whisper 680,000 h (Radford et al. 2022).
AUDIO_REFERENCES = ((5.4, "TIMIT (1990)\n5.4 h"), (260, "Switchboard-1\n~260 h"), (1000, "LibriSpeech\n~1,000 h"))
WHISPER_NOTE = "Whisper (2022) was trained on 680,000 h"
COLOURS = {"grey": "#9AA0A6", "blue": "#2F6DB5", "fb": "#B5123A"}
NUMBER_WORDS = ("zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten")


def _number(n: int) -> str:
    return NUMBER_WORDS[n] if 0 <= n < len(NUMBER_WORDS) else f"{n:,}"


def _hours(seconds: float) -> int:
    return int(seconds / 3600 + 0.5)  # nearest hour, halves up


def language_words(stats_rows: list[dict]) -> dict[str, int]:
    """Words per language with data, largest first."""
    totals = site_stats.aggregate(stats_rows, lambda row: row["language_name"])
    words = {name: int(bucket["word_count"] or 0) for name, bucket in totals.items()}
    return dict(sorted(((n, w) for n, w in words.items() if w > 0), key=lambda item: (-item[1], item[0])))


def totals_sentence(stats_rows: list[dict]) -> str:
    """'Currently, the corpus covers N languages, … of them transcribed.'"""
    languages = len(language_words(stats_rows))
    dormant = languages - EXTANT_LANGUAGES
    words = sum(int(row["word_count"] or 0) for row in stats_rows)
    transcribed = sum(float(row.get("transcribed_audio_seconds") or 0) for row in stats_rows)
    untranscribed = sum(float(row.get("untranscribed_audio_seconds") or 0) for row in stats_rows)
    if dormant > 0:
        dormant_text = f" and {_number(dormant)} dormant language{'s' if dormant != 1 else ''}"
    else:
        dormant_text = ""
    return (
        f"Currently, the corpus covers {languages} languages, including {EXTANT_LANGUAGES} extant "
        f"languages{dormant_text}. In total, the current public corpus includes about "
        f"{words / 1e6:.1f} million words and {_hours(transcribed + untranscribed):,} hours of audio, "
        f"{_hours(transcribed):,} of them transcribed."
    )


def _pyplot():
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    matplotlib.rcParams["svg.hashsalt"] = "formosanbank"
    return matplotlib, plt


TALK_STYLE = {
    "font.family": "STIXGeneral", "mathtext.fontset": "stix", "font.size": 11,
    "axes.labelsize": 11.5, "xtick.labelsize": 10, "ytick.labelsize": 10,
    "axes.spines.top": False, "axes.spines.right": False,
}


def _svg(fig, plt) -> str:
    buffer = io.StringIO()
    fig.savefig(buffer, format="svg", bbox_inches="tight", metadata={"Date": None})
    plt.close(fig)
    return buffer.getvalue()


def render_scale_ladder_svg(stats_rows: list[dict]) -> str:
    """Talk figure 03b: reference corpora and FormosanBank on one log scale."""
    from language_pages import _log_axis

    words = language_words(stats_rows)
    total = sum(words.values())
    items = list(REFERENCE_CORPORA) + [
        (f"FormosanBank: all {len(words)} languages", total, "fb", ""),
        ("FormosanBank: Amis", words.get("Amis", 0), "fb", ""),
        ("FormosanBank: median language", statistics.median(words.values()), "fb", ""),
    ]
    items.sort(key=lambda item: -item[1])
    matplotlib, plt = _pyplot()
    with matplotlib.rc_context(TALK_STYLE):
        fig, ax = plt.subplots(figsize=(8, 0.42 * len(items) + 1.1))
        for i, (_label, value, colour, _note) in enumerate(items):
            ax.barh(i, value, color=COLOURS[colour], height=0.68)
            ax.text(value * 1.25, i, f"{int(round(value)):,}" if value < 1e9 else "15T", va="center", fontsize=10)
        ax.set_yticks(range(len(items)), [label for label, *_ in items])
        ax.invert_yaxis()
        for tick, (_label, _value, colour, _note) in zip(ax.get_yticklabels(), items):
            tick.set_color(COLOURS["fb"] if colour == "fb" else "#1f1f1f")
        ax.set_xscale("log")
        _log_axis(ax.xaxis)
        ax.set_xlim(5e4, 3e15)
        ax.set_xlabel("Words (log scale)")
        ax.text(0.99, 0.02, "* tokens, not words", transform=ax.transAxes, ha="right", fontsize=9, color="#555555")
        return _svg(fig, plt)


def render_audio_hours_svg(stats_rows: list[dict]) -> str:
    """Talk figure 10: transcribed audio hours per language, with reference lines."""
    from matplotlib.ticker import FuncFormatter

    names = list(language_words(stats_rows))
    totals = site_stats.aggregate(stats_rows, lambda row: row["language_name"])
    hours = [float(totals[name].get("transcribed_audio_seconds") or 0) / 3600 for name in names]
    matplotlib, plt = _pyplot()
    with matplotlib.rc_context(TALK_STYLE):
        fig, ax = plt.subplots(figsize=(8, 0.25 * len(names) + 1.4))
        ax.barh(range(len(names)), hours, color=COLOURS["blue"], height=0.72)
        for i, h in enumerate(hours):
            text = (f"{h:.1f} h" if h < 10 else f"{h:.0f} h") if h > 0 else "none"
            ax.text(h * 1.15 if h > 0 else 0.13, i, text, va="center", fontsize=9,
                    color="#aaaaaa" if h == 0 else "#222222")
        for x, label in AUDIO_REFERENCES:
            ax.axvline(x, color=COLOURS["grey"], ls="--", lw=1.3)
            ax.text(x, -1.0, label, color=COLOURS["grey"], ha="center", va="bottom", fontsize=9)
        ax.set_yticks(range(len(names)), names)
        ax.invert_yaxis()
        ax.set_xscale("log")
        ax.set_xlim(0.1, 3000)
        ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g} h"))
        ax.set_xlabel("Transcribed audio (hours, log scale)")
        ax.text(0.99, 0.02, WHISPER_NOTE, transform=ax.transAxes, ha="right", fontsize=9, color="#555555")
        return _svg(fig, plt)


def figures_markdown() -> str:
    return (
        '<div class="fb-figure-pair" markdown>\n\n'
        f"![FormosanBank's size beside other corpora, log scale]({FIGURES_DIR}/{LADDER_FIGURE})\n"
        f"![Transcribed audio hours per language beside TIMIT, Switchboard-1 and LibriSpeech, log scale]"
        f"({FIGURES_DIR}/{AUDIO_FIGURE})\n\n"
        "</div>"
    )


def _replace_between(text: str, start: str, end: str, body: str) -> str:
    i, j = text.find(start), text.find(end)
    if i == -1 or j == -1 or j < i:
        raise ValueError(f"Welcome page has no {start} … {end} markers")
    return text[: i + len(start)] + body + text[j:]


def fill_welcome(text: str, stats_rows: list[dict], staging_root: Path) -> str:
    """Fill the Welcome page's markers and write its two figures under ``staging_root``."""
    figures = staging_root / FIGURES_DIR
    figures.mkdir(parents=True, exist_ok=True)
    (figures / LADDER_FIGURE).write_text(render_scale_ladder_svg(stats_rows), encoding="utf-8")
    (figures / AUDIO_FIGURE).write_text(render_audio_hours_svg(stats_rows), encoding="utf-8")
    text = _replace_between(text, TOTALS_START, TOTALS_END, totals_sentence(stats_rows))
    return _replace_between(text, FIGURES_START, FIGURES_END, "\n\n" + figures_markdown() + "\n\n")
