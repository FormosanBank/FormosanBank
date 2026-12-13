"""Helpers shared by build_variants.py: strip a corpus's standard gloss tier, run the unmodified
QC/glossing/apply_gloss_standard.py under a rule set with some judgment mechanisms switched off, and read glosses."""
import argparse, collections, csv, json, pathlib, re, shutil, subprocess, sys
from lxml import etree as ET

XMLLANG = "{http://www.w3.org/XML/1998/namespace}lang"
JUDGMENT = {"CONTEXT-CONVERT": "context", "CONTEXT-ADD": "add_voice",
            "TWIN-VOICE": "twin_voice", "WHOLE-GLOSS": "whole_gloss"}
TOKEN_MECHS = list(JUDGMENT.values())
SPLIT_RE = re.compile(r"[.\-=<>\s()/（）~]+")
AFFIX_MARKS = "-=<>⟨⟩"


def form_core(form):
    return re.sub(f"[{re.escape(AFFIX_MARKS)} ]", "", form or "").lower()


def pieces(text):
    return {a for a in SPLIT_RE.split(text or "") if a}


def gtext(t):
    return "".join(t.itertext()).strip()


def strip_copy(src_files, xml_root, dest):
    for f in src_files:
        out = dest / f.relative_to(xml_root)
        out.parent.mkdir(parents=True, exist_ok=True)
        tree = ET.parse(str(f))
        for el in tree.getroot().iter("W", "M"):
            for t in el.findall("TRANSL"):
                if t.get("kindOf") == "standard":
                    el.remove(t)
        tree.write(str(out), encoding="UTF-8", xml_declaration=True)


def write_variant(table, rules, off, dest):
    """Copy the table/rules with the mechanisms in `off` switched off."""
    dest.mkdir(parents=True, exist_ok=True)
    with open(table, newline="", encoding="utf-8") as h:
        rows = list(csv.DictReader(h, delimiter="\t"))
    fields = list(rows[0].keys())
    if "override" in off:
        for r in rows:
            r["language_overrides"] = ""
    tv = dest / "table.tsv"
    with open(tv, "w", newline="", encoding="utf-8") as h:
        w = csv.DictWriter(h, fieldnames=fields, delimiter="\t")
        w.writeheader(); w.writerows(rows)
    # a corpus with a table but no rules file (e.g. ILRDF_Dicts): header-only rules = no token-level rules
    lines = rules.read_text(encoding="utf-8").splitlines() if rules.exists() else ["pattern\treplacement\tdescription"]
    kept = [lines[0]]
    for ln in lines[1:]:
        repl = (ln.split("\t") + [""])[1]
        mech = next((m for p, m in JUDGMENT.items() if repl.startswith(p)), None)
        if not (mech and mech in off):
            kept.append(ln)
    rv = dest / "rules.tsv"
    rv.write_text("\n".join(kept) + "\n", encoding="utf-8")
    return tv, rv


def run_tool(fb, xml_dir, table, rules, log):
    cmd = [sys.executable, str(fb / "QC/glossing/apply_gloss_standard.py"), "--path", str(xml_dir),
           "--table", str(table), "--rules", str(rules), "--write"]
    p = subprocess.run(cmd, capture_output=True, text=True, cwd=fb)
    log.write_text(p.stdout + p.stderr, encoding="utf-8")
    if p.returncode:
        raise SystemExit(f"tool failed ({log}):\n{p.stderr[-2000:]}")


def iter_glosses(xml_dir, rel_files):
    """Yields (key, transl element, element, word, sentence id, language) for every W/M TRANSL."""
    for rel in rel_files:
        root = ET.parse(str(xml_dir / rel)).getroot()
        iso, dialect = root.get(XMLLANG) or "", root.get("dialect") or ""
        lang = ("Truku" if dialect == "Truku" else "Seediq") if iso == "trv" else iso
        for w in root.iter("W"):
            s = w.getparent()
            for el in [w] + w.findall("M"):
                for t in el.findall("TRANSL"):
                    yield (str(rel), el.get("id"), t.get(XMLLANG), t.get("ver") or ""), t, el, w, \
                        (s.get("id") if s is not None else ""), lang


def standards(xml_dir, rel_files):
    return {k: gtext(t) for k, t, *_ in iter_glosses(xml_dir, rel_files) if t.get("kindOf") == "standard"}
