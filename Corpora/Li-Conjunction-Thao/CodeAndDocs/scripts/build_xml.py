#!/usr/bin/env python3
"""Deterministically build the reviewed Li (2014) Thao example corpus."""

from __future__ import annotations

import csv
import re
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DOCS = ROOT / "CodeAndDocs"
RECORDS = DOCS / "reviewed_examples.tsv"
CORRECTIONS = DOCS / "source_corrections.tsv"
XML = ROOT / "XML" / "Thao" / "li_2014_conjunction_in_thao.xml"
LEDGER = DOCS / "source_ledger.csv"

CITATION = ("Li, P. J.-K. (2014). Conjunction in Thao. In I Wayan Arka & N. L. K. "
            "Mas Indrawati (Eds.), Papers from 12-ICAL, Volume 2: Argument realisations "
            "and related constructions in Austronesian languages (pp. 401-409). "
            "Asia-Pacific Linguistics.")
BIBTEX = ("@incollection{li2014conjunctionthao, author={Li, Paul Jen-Kuei}, "
          "title={Conjunction in Thao}, booktitle={Papers from 12-ICAL, Volume 2: "
          "Argument realisations and related constructions in Austronesian languages}, "
          "editor={Arka, I Wayan and Indrawati, N. L. K. Mas}, publisher={Asia-Pacific "
          "Linguistics}, year={2014}, pages={401--409}, url={https://openresearch-"
          "repository.anu.edu.au/items/8bfb8bf0-2f58-4eae-947c-bf9af50faf9f}}")
COPYRIGHT = "CC BY 4.0"
EDGE_PUNCTUATION = ".,!?;:…"
INFIX_SITE = "\x00"  # transient marker for an infix extraction site (see parse_morphemes)


def corrected_record(record: dict[str, str]) -> dict[str, str]:
    """Apply exact reviewed corrections while preserving the printed input."""
    result = record.copy()
    with CORRECTIONS.open(encoding="utf-8", newline="") as handle:
        for correction in csv.DictReader(handle, delimiter="\t"):
            if correction["id"] != result["id"]:
                continue
            field = correction["field"]
            if result[field] != correction["before"]:
                raise ValueError(f"Correction source changed: {result['id']} {field}")
            result[field] = correction["after"]
    return result


def word_tokens(text: str) -> list[str]:
    return [token.strip(EDGE_PUNCTUATION) for token in text.split()]


def _split_base_morphemes(text: str) -> tuple[list[str], list[str]]:
    parts = re.split(r"([-=])", text)
    values: list[str] = []
    boundaries: list[str] = []
    pending = ""
    for part in parts:
        if part in {"-", "="}:
            pending = part
        elif part:
            values.append(part)
            boundaries.append(pending)
            pending = ""
    return values, boundaries


def _split_two_gloss_hosts(form: str, gloss: str) -> tuple[str, str]:
    """A unit whose one infix sits between two differently glossed pieces
    ('m<in>aɬi' glossed 'AF<PFV>give.birth') is two morphemes, each with its own
    gloss (maintainer 2026-12-16, page "Why morpheme glosses disagree with word
    glosses", card 2: "Split into two morphemes, each with its own source
    gloss"). Returns form and gloss with that infix replaced by a plain '-'
    boundary ('m-aɬi' / 'AF-give.birth'), so the base morphemes come out as
    'm' AF and 'aɬi' give.birth; the infix itself is still taken from the
    unchanged form and gloss. Other units are returned unchanged."""
    forms, glosses = re.split(r"([-=])", form), re.split(r"([-=])", gloss)
    if len(forms) != len(glosses):
        return form, gloss
    for i in range(0, len(forms), 2):
        f, g = forms[i], glosses[i]
        if len(re.findall(r"<[^<>]+>", f)) != 1 or len(re.findall(r"<[^<>]+>", g)) != 1:
            continue
        fa, fb = re.split(r"<[^<>]+>", f)
        ga, gb = re.split(r"<[^<>]+>", g)
        if fa and fb and ga and gb and ga != gb:
            forms[i] = f"{fa}-{fb}"
            glosses[i] = f"{ga}-{gb}"
    return "".join(forms), "".join(glosses)


def parse_morphemes(form: str, gloss: str) -> list[tuple[str, str]]:
    """Return source-supported M form/gloss pairs in canonical infix notation."""
    form_infixes = re.findall(r"<([^<>]+)>", form)
    gloss_infixes = re.findall(r"<([^<>]+)>", gloss)
    if len(form_infixes) != len(gloss_infixes):
        raise ValueError(f"infix mismatch: {form!r} / {gloss!r}")

    # Mark each infix extraction site with '-' in the base form so the root
    # morpheme records where the infix was removed: 'ʃ<uŋ>kaʃ' -> root 'ʃ-kaʃ'
    # (+ infix '-uŋ-'), matching the 'k-uda'/'-em-' convention in published
    # glossed corpora. A NUL sentinel marks the site through the '-'/'=' split
    # so it is not mistaken for a morpheme boundary, then becomes '-'. The gloss
    # side keeps deleting infix groups (the root gloss is not site-marked).
    base_form, base_gloss = _split_two_gloss_hosts(form, gloss)
    form_values, form_boundaries = _split_base_morphemes(
        re.sub(r"<[^<>]+>", INFIX_SITE, base_form)
    )
    form_values = [value.replace(INFIX_SITE, "-") for value in form_values]
    gloss_values, gloss_boundaries = _split_base_morphemes(
        re.sub(r"<[^<>]+>", "", base_gloss)
    )
    if len(form_values) != len(gloss_values):
        raise ValueError(f"morpheme mismatch: {form!r} / {gloss!r}")
    # Preserve the published partial analysis until the specific M-coverage
    # ruling requested in the merged corpus README is supplied.
    if len(form_values) + len(form_infixes) == 1:
        return []
    result: list[tuple[str, str]] = []
    for form_value, form_boundary, gloss_value, gloss_boundary in zip(
        form_values,
        form_boundaries,
        gloss_values,
        gloss_boundaries,
        strict=True,
    ):
        m_form = f"={form_value}" if form_boundary == "=" else form_value
        m_gloss = f"={gloss_value}" if gloss_boundary == "=" else gloss_value
        result.append((m_form, m_gloss))
    for form_infix, gloss_infix in zip(form_infixes, gloss_infixes, strict=True):
        result.append((f"-{form_infix}-", f"<{gloss_infix}>"))
    return result


def rows() -> list[dict[str, str]]:
    with RECORDS.open(encoding="utf-8", newline="") as handle:
        data = list(csv.DictReader(handle, delimiter="\t"))
    if len(data) != 28 or any(r["included"] != "yes" for r in data):
        raise SystemExit("Expected 24 numbered examples and four footnote examples")
    data = [corrected_record(record) for record in data]

    expected_pages = {
        **{str(number): ("395", "402") for number in range(1, 6)},
        **{str(number): ("396", "403") for number in range(6, 9)},
        **{str(number): ("397", "404") for number in range(9, 15)},
        **{str(number): ("398", "405") for number in range(15, 21)},
        **{str(number): ("399", "406") for number in range(21, 25)},
        "fn7-1": ("399", "406"),
        "fn7-2": ("399", "406"),
        "fn7-3": ("399", "406"),
        "fn5-1": ("396", "403"),
    }
    for r in data:
        expected_pdf, expected_printed = expected_pages[r["example_label"]]
        expected_locator = f"PDF p. {expected_pdf}; printed p. {expected_printed};"
        if (r["pdf_page"], r["printed_page"]) != (expected_pdf, expected_printed):
            raise SystemExit(
                f"Wrong reviewed page pair for {r['example_label']}: "
                f"{r['pdf_page']}/{r['printed_page']} != {expected_pdf}/{expected_printed}"
            )
        if not r["source_locator"].startswith(expected_locator):
            raise SystemExit(
                f"Wrong reviewed locator for {r['example_label']}: {r['source_locator']!r}"
            )
        forms = word_tokens(r["original"])
        glosses = r["gloss"].split()
        if r["gloss"] and len(forms) != len(glosses):
            raise SystemExit(
                f"Word/gloss mismatch for {r['example_label']}: "
                f"{len(forms)} forms != {len(glosses)} glosses"
            )
        if r["gloss"]:
            for form, gloss in zip(forms, glosses, strict=True):
                parse_morphemes(form, gloss)
    return data


def build(data: list[dict[str, str]]) -> ET.ElementTree:
    root = ET.Element("TEXT", {
        "id": "li_2014_conjunction_in_thao", "citation": CITATION,
        "BibTeX_citation": BIBTEX, "copyright": COPYRIGHT,
        "{http://www.w3.org/XML/1998/namespace}lang": "ssf", "dialect": "Thao",
        "glottocode": "thao1240",
        "source": "Li 2014 PDF pp. 394-402 (printed pp. 401-409)",
    })
    for r in data:
        sentence = ET.SubElement(root, "S", {"id": r["id"], "source": r["source_locator"]})
        original = ET.SubElement(sentence, "FORM", {"kindOf": "original"})
        original.text = r["original"]
        translation = ET.SubElement(sentence, "TRANSL", {"xml:lang": "eng"})
        translation.text = r["translation"]
        word_pairs = (
            zip(word_tokens(r["original"]), r["gloss"].split(), strict=True)
            if r["gloss"]
            else ()
        )
        for word_number, (word_form, word_gloss) in enumerate(word_pairs, start=1):
            word = ET.SubElement(
                sentence, "W", {"id": f"{r['id']}_w{word_number:02d}"}
            )
            form = ET.SubElement(word, "FORM", {"kindOf": "original"})
            form.text = word_form
            gloss = ET.SubElement(
                word, "TRANSL", {"xml:lang": "eng"}
            )
            gloss.text = word_gloss
            for morpheme_number, (m_form, m_gloss) in enumerate(
                parse_morphemes(word_form, word_gloss), start=1
            ):
                morpheme = ET.SubElement(
                    word,
                    "M",
                    {"id": f"{r['id']}_w{word_number:02d}_m{morpheme_number:02d}"},
                )
                m_original = ET.SubElement(morpheme, "FORM", {"kindOf": "original"})
                m_original.text = m_form
                m_translation = ET.SubElement(
                    morpheme,
                    "TRANSL",
                    {"xml:lang": "eng"},
                )
                m_translation.text = m_gloss
    ET.indent(root, space="    ")
    return ET.ElementTree(root)


def write_xml(tree: ET.ElementTree) -> None:
    XML.parent.mkdir(parents=True, exist_ok=True)
    tree.write(XML, encoding="utf-8", xml_declaration=True)
    text = XML.read_text(encoding="utf-8")
    text = re.sub(r" ns0:lang=", " xml:lang=", text)
    text = text.replace(' xmlns:ns0="http://www.w3.org/XML/1998/namespace"', "")
    XML.write_text(text, encoding="utf-8")


def write_evidence(data: list[dict[str, str]]) -> None:
    LEDGER.parent.mkdir(parents=True, exist_ok=True)
    fields = ["source_locator", "page", "entry_or_record", "target_language_text",
              "translation", "gloss", "extraction_method", "review_note",
              "included_in_xml", "exclusion_reason", "final_xml_filename", "final_s_id"]
    with LEDGER.open("w", encoding="utf-8", newline="") as handle:
        out = csv.DictWriter(handle, fieldnames=fields, lineterminator="\n")
        out.writeheader()
        for r in data:
            out.writerow({"source_locator": r["source_locator"], "page": r["pdf_page"],
                "entry_or_record": r["example_label"], "target_language_text": r["original"],
                "translation": r["translation"], "gloss": r["gloss"],
                "extraction_method": "embedded text plus rendered-page manual review",
                "review_note": r["notes"] or "visually reviewed", "included_in_xml": "yes",
                "exclusion_reason": "", "final_xml_filename": XML.name, "final_s_id": r["id"]})
        exclusions = {
            394: ("printed p. 401", "title, introduction, rights notice; no example utterances"),
            400: ("printed p. 407", "summary prose only; no quoted Thao utterances"),
            401: ("printed p. 408", "frequency table contains counts, not utterances"),
            402: ("printed p. 409", "references only; no Thao utterances"),
        }
        for page, (entry, reason) in exclusions.items():
            out.writerow({"source_locator": f"PDF p. {page}; {entry}", "page": page,
                "entry_or_record": "page coverage", "target_language_text": "",
                "translation": "", "gloss": "", "extraction_method": "rendered-page review",
                "review_note": "whole page inventoried", "included_in_xml": "no",
                "exclusion_reason": reason, "final_xml_filename": "", "final_s_id": ""})

def main() -> None:
    data = rows()
    write_xml(build(data))
    write_evidence(data)
    print(f"Wrote {XML} ({len(data)} sentences)")


if __name__ == "__main__":
    main()
