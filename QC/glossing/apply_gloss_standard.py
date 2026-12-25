"""Write the standard gloss tier from a conversion table + rules file.

For every W/M-level TRANSL gloss in the target XML:
  * stamps ``kindOf="original"`` where the attribute is absent (the bare
    forms are legal; stamping is the maintainer's g5 decision), and
  * adds a sibling ``TRANSL kindOf="standard"`` in the same ``xml:lang``,
    whose text is the gloss with every CONVERT atom mapped to its standard
    (honoring per-language ``language_overrides``), KEEP and UNDECIDED atoms
    copied as-is, separators and infix angle-brackets preserved.

A gloss the rules cannot segment (it contains characters the rules mark
INVESTIGATE/RESIDUE, e.g. parentheses) is copied verbatim and listed in the
residue report. ``NOTE-PARENS <regex>`` (maintainer 2026-11-15) marks
clarifier chunks that are removed from the standard text and stored on the
standard TRANSL's ``notes`` attribute. LGR Rule 7 parentheses are handled by
``RULE7-PARENS`` / ``RULE7-PARENS-SPACED`` (below). ``EMBEDDED-CODE <regex>``
(maintainer 2026-11-17, Chang) rewrites a bracketed code attached to a lexical
gloss as period-joined — 他（屬格） → 他.GEN — BEFORE the RULE7-PARENS mask
(so a corpus can route case codes to Rule 4 periods while its voice codes,
excluded from the regex, still take Rule 7 parens), converting the inner code
(capture group 1) like any other atom. Other parens remain residue. Elements that already carry a standard TRANSL for that
language are left exactly as they are (preexisting hand-made standards are
never overwritten). Originals are never modified beyond the kindOf stamp
(POL-036/POL-062). S-level TRANSLs are never touched (V151).

Leipzig Rule 7 for voice (maintainer, 2026-11-15, unvoiced-verbs audit: Rule 7 "see(AV)", "All 12,001 with a
lexical gloss; the 3,684 on affixes/auxiliaries stay as they are"):
  * a gloss piece group that fuses ONE voice code (AV/PV/LV/OV) with a lexical gloss by periods (Rule 4,
    ``AV.see``) is written ``see(AV)``; groups whose other pieces are all codes (affixes, auxiliaries:
    ``AUX.AV``, ``PV.IMP``) stay as they are. A piece is lexical when it is not a code of the table.
  * a rules file may declare ``RULE7-PARENS``: parentheses attached to a gloss and holding only codes
    (``die(AV)``, ``打（AF）``) are then a Rule 7 category, converted, and no longer residue; all other
    parentheses stay residue (maintainer, 2026-11-11: "parens/brackets shouldn't be in glosses").
  * a gloss that would be residue only because of parentheses (round or full-width) still has its codes converted,
    on either side of the parentheses and inside them; the parentheses and every word stay as written, and the gloss
    is listed in the "parentheses kept" report (maintainer, 2026-12-16: "what i meant was to fix the converter to
    handle codes in parentheses"; infix-gloss page round 4, card 1: "Yes, but not in YeddaPalemeqBlog"):
    ``主事焦點-完成貌-爬(山)`` -> ``AV-PFV-爬(山)``, ``（主格）`` -> ``（NOM）``. Any other residue character
    (square brackets) still makes the whole gloss residue. A rules file may declare ``PARENS-RESIDUE-WHOLE`` to keep
    the earlier behavior, copying such glosses whole (YeddaPalemeqBlog, whose parenthesised glosses are prose).
    ``RULE7-PARENS-SPACED`` also accepts whitespace between the gloss and such parentheses and drops it
    (``go (AV)`` -> ``go(AV)``); it is per corpus because prose glosses define codes the same way
    (Yedda ``conjunction (CONJ)``). It replaces the former KEEP-PARENS (maintainer, 2026-11-17: "Bracket
    fold: Approved.").
  * a rules file may declare ``INFIX-GLOSS-BRACKETS``: in a word-level gloss, the gloss of each morpheme
    whose original FORM is an infix written ``-X-`` (POL-014) is put in angle brackets, LGR Rule 9:
    ``AV-talk`` -> ``<AV>talk`` for r-em-eŋaw (maintainer, 2026-11-17: "All this should go into our
    pending PR").
  * ``<gloss>&=<stem>  CONTEXT-ADD→<V>`` rules add a voice the source leaves unglossed: on a word whose
    form (lower case, = clitics removed) is <stem> and which carries no voice code at all, the morpheme
    whose original gloss is exactly <gloss> gets ``(<V>)`` in every standard tier, and so does that morpheme's
    piece of the word-level standard gloss (``see=PFV`` -> ``see(AV)=PFV``; maintainer, 2026-12-24).
    A word whose morphemes carry no gloss, or which has no morpheme elements, is found through its own
    word-level gloss: the piece that reads exactly <gloss> gets the voice, in every gloss language whose
    word gloss has the same number of pieces (maintainer, 2026-12-25).
A rules file may declare ``<a.b>  ATOMS→<X>`` (maintainer 2026-11-27, pronoun glosses page round 2, card t1: "Yes,
add it, tests first"): wherever the atoms a, b (more than one, written joined by periods) stand next to each other
joined by periods inside a gloss piece, they become the single label X, which is not converted again (RauDong
``3.S.GEN`` -> ``3SG.GEN``; HPS ``3rd.pers`` -> ``3``). ``<a.b>  ATOMS-KEEP`` leaves such a run exactly as written
(``I.wonder`` stays while ``I`` converts). Atoms match whole and literally; longer runs are tried first; a rules file
without these lines converts exactly as before.
A rules file may also declare ``<exact gloss>  WHOLE-GLOSS→<CODE>``: a gloss (or gloss segment) that is exactly
``<exact gloss>`` (after stripping outer whitespace) becomes ``<CODE>`` (maintainer, 2026-11-16, unvoiced-verbs audit
whole_gloss_rule_r8: "Yes"), e.g. Yedda ``ligature (LIG)`` -> LNK, HPS ``(name)`` -> PN. The pattern is literal text,
not a regular expression, and nothing but an exact match converts. ``<exact gloss>&+dialect=A|B  WHOLE-GLOSS→<CODE>``
converts only in text of those dialects (see ``+dialect`` below); no other condition is accepted on a WHOLE-GLOSS line.
A rules file may declare ``<form>@<Language>  TWIN-VOICE``: on a morpheme of that language whose original FORM is
<form> (affix marks removed), when one gloss language's new standard only repeats the form (``<m>``) and the other
language's standard is a voice code and nothing else (``<AV>``), the voice code replaces the self-gloss (maintainer,
2026-11-17: "If a verb has an affix that is self-glossed in one language but glossed as a voice marker in the other
language AND its form is one that often appears voice-glossed, replace the self-gloss with the voice gloss.").
``ATOM&<pattern>  CONTEXT-CONVERT→<CODE>`` patterns may join several conditions with ``&`` (all must hold). Besides a
morpheme form, ``^X``/``X$`` and ``+bound``: ``+free`` = the word is a single morpheme; ``+novoice`` = the word carries
no voice code in any original gloss, voice fused into a lexical gloss included (maintainer 2026-11-30: "Approved — add
+novoice and run stage 2"); when +novoice rules with different voice-bearing targets would both fire on one word,
the target listed first in the rules file wins and the others see a voiced word (maintainer 2026-12-12: "Do the
engine fix, it's approved."); ``>A|B`` = the NEXT word in the
same sentence has atom A or B in its original gloss; ``!>X|Y`` = it has none of them (maintainer, 2026-11-24, Paiwan a
page q1: "NLK before a voice-marked word for sure."), e.g. HPS ``c&+free&>af|pf|lf|if&!>nom  CONTEXT-CONVERT→LNK``;
``+dialect=A|B`` = the word's S has dialect A or B (the TEXT's dialect when the S has none; no dialect never matches),
so a rule can be limited to the dialects whose grammars justify it (maintainer 2026-12-12, HPS bound-pronoun page
card A: "Agreed.").
``--redo-changed`` re-derives EXISTING standard glosses: one is replaced only if it is exactly what this tool
produced before these rules (so hand-made standards stay untouched) and the new rules change it.

The ``voice`` attribute (POL-066; maintainer 2026-11-30: "Standardization of glossing will need to standardize that
attribute, too"): a word (a W, or a single-word S that has no W tier) whose original FORM carries ``voice="<source code>"`` gets ``voice`` on its standard FORM, set
to what the table converts that code to for the file's language, when that is one of AV/PV/LV/OV. Several codes joined
by ``/`` (alternative readings) or ``.`` (all apply) are converted one by one and joined the same way (``AF/PF`` ->
``AV/PV``); a label in such a cluster that is not a voice is kept as the source has it (``使役.受事`` -> ``使役.PV``).
A value in which no code converts to one of the four leaves the standard FORM without the attribute (counted
``voice_attribute_unmapped``),
and a stale standard ``voice`` whose original is gone is removed. ``--voice-attribute-only`` does this and nothing
else: no TRANSL is stamped or added (for a corpus whose glosses have not been through gloss standardization).

Dry-run by default; ``--write`` modifies the XML in place. Run:

  python QC/glossing/apply_gloss_standard.py --corpus NTUFormosanCorpus [--write]
  python QC/glossing/apply_gloss_standard.py --path <XML dir> --table T.tsv --rules R.tsv [--write]
"""
from __future__ import annotations

import argparse
import collections
import csv
import pathlib
import re
import sys
import xml.etree.ElementTree as ET

XMLLANG = "{http://www.w3.org/XML/1998/namespace}lang"
GLOSS_LANGS = {"eng", "zho"}
ISO_TO_LANGUAGE = {
    "ami": "Amis", "tay": "Atayal", "bnn": "Bunun", "xnb": "Kanakanavu",
    "ckv": "Kavalan", "pwn": "Paiwan", "pyu": "Puyuma", "dru": "Rukai",
    "sxr": "Saaroa", "xsy": "Saisiyat", "szy": "Sakizaya", "ssf": "Thao",
    "tsu": "Tsou", "tao": "Yami",
}


VOICES = ("AV", "PV", "LV", "OV")
DIALECT_MARK = "#dialect:"   # context mark: the word's dialect, for +dialect=A|B
LEXICAL = re.compile(r"[a-z\u3400-\u9fff]")
RULE7_GROUP = re.compile(r"(?<=\S)[(（]([^()（）]+)[)）]")
RULE7_GROUP_SPACED = re.compile(r"\s*[(（]([^()（）]+)[)）]")
PAREN_CHARS = re.compile(r"[()（）]")
INFIX_FORM = re.compile(r"-[^-=\s]+-")
CHUNK_SPLIT = re.compile(r"([-=<>\s]+)")


def rule7_voice(text: str, table: "Table") -> str:
    """Rule 4 -> Rule 7 for voice: in each period-joined group, one voice code fused with a lexical gloss
    (AV.see, say.AV, AV.FUT.go) becomes see(AV) / say(AV) / FUT.go(AV). Groups with no lexical piece
    (AUX.AV, PV.IMP) and groups already holding parentheses are left alone."""
    out = []
    for chunk in CHUNK_SPLIT.split(text):
        pieces = chunk.split(".")
        if len(pieces) > 1 and "(" not in chunk and ")" not in chunk:
            v = [p for p in pieces if p in VOICES]
            lex = [p for p in pieces if p not in VOICES and p not in table.codes and LEXICAL.search(p)]
            if len(v) == 1 and lex:
                chunk = ".".join(p for p in pieces if p not in VOICES) + f"({v[0]})"
        out.append(chunk)
    return "".join(out)


def bracket_infixes(text: str, infix_glosses) -> str:
    """LGR Rule 9 on a word gloss: each infix morpheme's gloss g, written ``g-`` at the start or after a
    boundary (- = >), becomes ``<g>``: AV-talk -> <AV>talk, AV-PRF-meet -> <AV><PRF>meet."""
    for g in infix_glosses:
        text = re.sub(r"(^|(?<=[-=>]))" + re.escape(g) + r"-", "<" + g.replace("\\", "\\\\") + ">", text, count=1)
    return text


def add_voice(text: str, voice: str) -> str:
    return text if text.endswith(")") else f"{text}({voice})"


def add_voice_to_word(text: str, adds) -> str:
    """The word-level side of CONTEXT-ADD: ``adds`` is one (index, standard gloss, voice) per morpheme the rule
    gave a voice. The morpheme's piece of the word gloss (between ``-`` and ``=``) gets the same ``(voice)``:
    ``see=PFV`` -> ``see(AV)=PFV``. The piece is the one at the morpheme's own position when the word gloss has
    one piece per morpheme, else the only piece that reads exactly as the morpheme's gloss; a word gloss in which
    neither identifies the piece is left as it is."""
    parts = re.split(r"([-=])", text)
    pieces = parts[0::2]
    for index, n_morphs, gloss, voice in adds:
        if gloss is None:                 # a word whose morphemes carry no gloss: the piece is known by position
            if len(pieces) != n_morphs:
                continue
            at, gloss = index, pieces[index]
        elif len(pieces) == n_morphs and pieces[index] == gloss:
            at = index
        elif pieces.count(gloss) == 1:
            at = pieces.index(gloss)
        else:
            continue
        pieces[at] = add_voice(gloss, voice)
    parts[0::2] = pieces
    return "".join(parts)


def _word_only_adds(word, rules, stem, table, language, context) -> dict:
    """CONTEXT-ADD for a word whose morphemes carry no gloss (or which has no morpheme elements): the rule's gloss
    is looked for among the pieces of the word's own original gloss. When exactly one piece reads as the rule's
    gloss and the word carries no voice, every gloss language whose word gloss has the same number of pieces gets
    the voice on the piece at that position (maintainer, 2026-12-25)."""
    if not any(k[0] == stem for k in rules.add_rules) or _word_has_voice([word], table, rules, language, context):
        return {}
    originals = {t.get(XMLLANG): [p.strip() for p in re.split(r"[-=]", "".join(t.itertext()).strip())]
                 for t in word.findall("TRANSL")
                 if t.get("kindOf") != "standard" and t.get(XMLLANG) in GLOSS_LANGS and not len(t)
                 and "".join(t.itertext()).strip()}
    for pieces in originals.values():
        hits = [(i, rules.add_rules[(stem, p)]) for i, p in enumerate(pieces) if (stem, p) in rules.add_rules]
        if len(hits) == 1:
            index, voice = hits[0]
            return {lang: [(index, len(pieces), None, voice)]
                    for lang, other in originals.items() if len(other) == len(pieces)}
    return {}


def language_of(root: ET.Element) -> str:
    iso = root.get(XMLLANG) or ""
    if iso == "trv":  # trv is Seediq-or-Truku; the dialect attribute decides
        return "Truku" if root.get("dialect") == "Truku" else "Seediq"
    return ISO_TO_LANGUAGE.get(iso, iso)


class Table:
    def __init__(self, path: pathlib.Path):
        self.map: dict[str, tuple[str, str, dict[str, str]]] = {}
        with open(path, newline="", encoding="utf-8") as handle:
            for row in csv.DictReader(handle, delimiter="\t"):
                code = row["source_code"]
                overrides = {}
                for part in re.findall(r"(\S+?)→(\S+)", row.get("language_overrides") or ""):
                    overrides[part[0]] = part[1]
                self.map[code] = (row["status"], row.get("standard") or "", overrides)
        # every code the table knows (source codes, standards, override targets): what is NOT here is lexical.
        # A KEEP row with an empty standard is a lexical gloss that has a row only for its per-language
        # overrides (NTU become/變成/變/state: "lexical gloss elsewhere", Bunun→COS), so it stays lexical.
        lexical_rows = {c for c, (t, s, _o) in self.map.items() if t == "KEEP" and not s}
        self.codes = (set(self.map) - lexical_rows) | {s for _t, s, _o in self.map.values() if s} \
            | {x for _t, _s, o in self.map.values() for x in o.values()}

    def standard_for(self, atom: str, language: str) -> str:
        entry = self.map.get(atom)
        if entry is None:
            return atom                      # unknown atom: copied as-is
        status, standard, overrides = entry
        if language in overrides:
            return overrides[language]
        if status == "CONVERT" and standard:
            return standard
        return atom                          # KEEP and UNDECIDED copy


AFFIX_MARKS = "-=<>⟨⟩"


def form_core(form: str) -> str:
    """A morpheme form with affix punctuation removed (also word-internally:
    a source may write an infixed prefix as s-i), lowercased."""
    return re.sub(f"[{re.escape(AFFIX_MARKS)} ]", "", form).lower()


def context_matches(pattern: str, context_forms) -> bool:
    """Does a context-rule form pattern match the word?

    context_forms holds the cores of the word's segmented morpheme FORMs plus,
    marked "~"-prefixed, the whole word's own form — so that an unsegmented
    word (Yedda) can satisfy an affix pattern by its shape: "-an" matches a
    morpheme an or a word ending in an; "si-" a morpheme si or a word starting
    with si; a bare pattern only an exact morpheme.
    """
    if "&" in pattern:
        # Conditions joined by "&" must all hold (maintainer 2026-11-24, Paiwan a page q1).
        return all(context_matches(p.strip(), context_forms) for p in pattern.split("&"))
    if pattern == "+free":
        # Reserved: the word is a single morpheme (the complement of +bound).
        return "#multi" not in context_forms
    if pattern.startswith("+dialect="):
        # Reserved: the word's sentence (or, failing that, its TEXT) has one of these dialect attributes
        # (maintainer 2026-12-12, HPS bound-pronoun page card A: "Agreed."). No dialect: never matches.
        return any(DIALECT_MARK + d in context_forms for d in pattern[len("+dialect="):].split("|"))
    if pattern.startswith("!>"):
        # Reserved: the NEXT word's original gloss has none of these atoms.
        return not any("#next:" + a in context_forms for a in pattern[2:].split("|"))
    if pattern.startswith(">"):
        # Reserved: the NEXT word in the same sentence has one of these atoms
        # in its original gloss (">af|pf": a voice-marked next word).
        return any("#next:" + a in context_forms for a in pattern[1:].split("|"))
    if pattern == "+bound":
        # Reserved pattern: the word is morphologically complex (>= 2 M
        # children) — maintainer q_cmpr 2026-11-16 ("only when tja is bound")
        return "#multi" in context_forms
    if pattern == "+novoice":
        # Reserved: the word carries no voice code in any original gloss
        # (computed with _word_has_voice, the same test CONTEXT-ADD uses) —
        # maintainer 2026-11-30, double-duty batch stage-2 gate: "Approved —
        # add +novoice and run stage 2."
        return "#novoice" in context_forms
    # Opt-in positional patterns (maintainer 2026-11-17, Bunun 處格-on-an):
    # "X$" matches only a NON-INITIAL morpheme spelled X (a suffix position),
    # "^X" only an initial one — via the "#i0:"/"#i+:" marks process_file adds.
    if pattern.endswith("$"):
        return ("#i+:" + form_core(pattern[:-1])) in context_forms
    if pattern.startswith("^"):
        return ("#i0:" + form_core(pattern[1:])) in context_forms
    core = form_core(pattern)
    if not core:
        return False
    for f in context_forms:
        if f.startswith("~"):
            word = f[1:]
            if pattern.startswith("-") and word.endswith(core):
                return True
            if pattern.endswith("-") and word.startswith(core):
                return True
        elif f.startswith("#"):
            continue          # positional marks and #multi: not plain cores
        elif f == core:
            return True
    return False


class Rules:
    """Separator, residue and context-rule behavior from the corpus's .rules.tsv."""

    def __init__(self, path: pathlib.Path):
        self.separators: list[str] = []
        self.keep_brackets = False
        self.residue_chars = ""
        note_parens: list[str] = []
        embedded: list[str] = []
        # (atom, form core, target, language-or-None), in file order:
        # "UV&-an / CONTEXT-CONVERT→LV" means an atom UV on a word one of
        # whose morphemes is -an becomes LV; "處格@Bunun&an$" scopes the rule
        # to Bunun (maintainer 2026-11-17). An atom with no matching rule
        # falls through to the table.
        self.context_rules: list[tuple[str, str, str, str | None]] = []
        self.rule7_parens = False
        self.rule7_spaced = False
        self.infix_gloss_brackets = False
        self.parens_whole = False                           # PARENS-RESIDUE-WHOLE
        self.paren_kept: collections.Counter = collections.Counter()   # glosses converted with parentheses kept
        self.add_rules: dict[tuple[str, str], str] = {}     # (word stem, morpheme gloss) -> voice
        self.whole_gloss: dict[str, str] = {}               # exact whole gloss -> standard
        # exact whole gloss -> [(dialects, standard)]: WHOLE-GLOSS lines limited by +dialect=A|B
        self.whole_gloss_limited: dict[str, list[tuple[frozenset, str]]] = {}
        self.atom_runs: list[tuple[tuple[str, ...], str | None]] = []   # ATOMS→X / ATOMS-KEEP (None)
        self.twin_voice: set[tuple[str, str]] = set()      # (form core, language) for TWIN-VOICE
        with open(path, newline="", encoding="utf-8") as handle:
            for row in csv.DictReader(handle, delimiter="\t"):
                repl = row["replacement"]
                pat = row["pattern"]
                add = re.fullmatch(r"CONTEXT-ADD→(\S+)", repl)
                if add and "&=" in pat:
                    gloss, stem = pat.rsplit("&=", 1)
                    self.add_rules[(stem.strip().lower(), gloss.strip())] = add.group(1)
                    continue
                atoms_to = re.fullmatch(r"ATOMS→(\S+)", repl)
                if atoms_to or repl == "ATOMS-KEEP":
                    run = tuple(pat.strip().split("."))
                    if len(run) < 2 or not all(run):
                        raise SystemExit(f"{path}: ATOMS rule needs two or more period-joined atoms: {pat!r}")
                    self.atom_runs.append((run, atoms_to.group(1) if atoms_to else None))
                    continue
                if repl == "PARENS-RESIDUE-WHOLE":
                    self.parens_whole = True
                    continue
                whole = re.fullmatch(r"WHOLE-GLOSS→(\S+)", repl)
                if whole:
                    gloss_text, *conditions = pat.split("&")
                    if not conditions:
                        self.whole_gloss[gloss_text.strip()] = whole.group(1)
                        continue
                    # "<gloss>&+dialect=A|B": only in text of those dialects (maintainer 2026-12-12, HPS
                    # bound-pronoun page card A: "Agreed."). No other condition on a whole-gloss rule.
                    if len(conditions) != 1 or not conditions[0].strip().startswith("+dialect="):
                        raise SystemExit(f"{path}: a WHOLE-GLOSS rule takes no condition but one "
                                         f"+dialect=A|B: {pat!r}")
                    dialects = frozenset(conditions[0].strip()[len("+dialect="):].split("|"))
                    self.whole_gloss_limited.setdefault(gloss_text.strip(), []).append(
                        (dialects, whole.group(1)))
                    continue
                if repl == "RULE7-PARENS":
                    self.rule7_parens = True
                    continue
                if repl == "RULE7-PARENS-SPACED":
                    self.rule7_parens = self.rule7_spaced = True
                    continue
                if repl == "TWIN-VOICE" and "@" in pat:
                    form, lang = pat.rsplit("@", 1)
                    self.twin_voice.add((form_core(form.strip()), lang.strip()))
                    continue
                if repl == "INFIX-GLOSS-BRACKETS":
                    self.infix_gloss_brackets = True
                    continue
                ctx = re.fullmatch(r"CONTEXT-CONVERT→(\S+)", repl)
                if ctx and "&" in pat:
                    atom, form = pat.split("&", 1)
                    # "ATOM@Language&form" scopes the rule to one language
                    # (maintainer, 2026-11-17); a bare atom applies to all.
                    lang = None
                    if "@" in atom:
                        atom, lang = atom.split("@", 1)
                    self.context_rules.append((atom, form.strip(), ctx.group(1), lang))
                elif "&" in pat:
                    continue                    # documented fallback (KEEP-*)
                elif repl in ("KEEP-SEPARATOR", "INFIX-BREAK"):
                    self.separators.append(pat)
                elif repl == "KEEP-BRACKETS":
                    self.keep_brackets = True
                elif repl == "NOTE-PARENS":
                    note_parens.append(pat)
                elif repl == "EMBEDDED-CODE":
                    embedded.append(pat)
                elif repl in ("INVESTIGATE", "RESIDUE") and pat not in ("…",):
                    self.residue_chars += pat.strip("[]")
        # Clarifier chunks (moved to the standard TRANSL's notes attribute);
        # whitespace before the chunk is consumed; recognized before the
        # residue check.
        self.note_parens_re = re.compile(
            r"\s*(" + "|".join(note_parens) + r")") if note_parens else None
        # EMBEDDED-CODE (maintainer 2026-11-17, Chang 他（屬格）): each pattern
        # must capture the inner code as group 1; applied before the
        # RULE7-PARENS mask in convert_gloss.
        self.embedded_res = [re.compile(p) for p in embedded]
        self.context_atoms = {a for a, _f, _t, _l in self.context_rules}
        # Words need a context (cores) when any rule can test one: context rules, or dialect-limited whole glosses.
        self.needs_context = bool(self.context_rules or self.whole_gloss_limited)
        self.atom_runs_sorted = sorted(self.atom_runs, key=lambda r: -len(r[0]))
        sep = "|".join(self.separators) or r"\."
        self.split_re = re.compile(f"({sep})")
        self.residue_re = re.compile(f"[{re.escape(self.residue_chars)}]") \
            if self.residue_chars else None

    def whole_for(self, text: str, context_forms) -> str | None:
        """The WHOLE-GLOSS code for an exact gloss text: a dialect-limited line whose dialect is the word's, else
        an unlimited line, else None."""
        text = text.strip()
        for dialects, code in self.whole_gloss_limited.get(text, ()):
            if any(DIALECT_MARK + d in context_forms for d in dialects):
                return code
        return self.whole_gloss.get(text)


def convert_gloss(gloss: str, table: Table, rules: Rules, language: str,
                  context_forms: frozenset = frozenset(), new: bool = True,
                  report: collections.Counter | None = None):
    """Returns (standard_text, is_residue, note). context_forms are the cores
    of the word's morpheme FORMs, for the rules file's context rules. ``note``
    holds any NOTE-PARENS chunks removed from the text (empty otherwise).
    new=False reproduces the behavior before the 2026-11-15 voice Rule 7 rules
    (RULE7-PARENS, the Rule 4 -> Rule 7 voice restyle; used by --redo-changed).

    Order: an exact WHOLE-GLOSS match (whole gloss, else each piece between separators); NOTE-PARENS chunks moved
    to the note;
    RULE7-PARENS code-only groups after a gloss (masked; with -SPACED, also
    after whitespace, which is dropped); the residue check on what is left;
    conversion; the voice restyle."""
    whole = rules.whole_for(gloss, context_forms)
    if whole is not None:
        return whole, False, ""
    original = gloss
    if rules.whole_gloss or rules.whole_gloss_limited:
        # A WHOLE-GLOSS text that is exactly one piece between separators converts too, before the residue check
        # (maintainer 2026-11-28, PERF/NMLZ page card hps_pieces: "Approve the shared-tool change; rebuild HPS
        # (2 word glosses change)"): HPS go<perf>-(place)-nom -> go<PFV>-PN-NMLZ, (name)-(name) -> PN-PN.
        parts = rules.split_re.split(gloss)
        gloss = "".join((rules.whole_for(p, context_forms) or p) if i % 2 == 0 else p for i, p in enumerate(parts))
    note = ""
    for cre in rules.embedded_res:   # 他（屬格） → 他.屬格 (before the Rule 7 mask)
        gloss = cre.sub(lambda m: "." + m.group(1), gloss)
    if rules.note_parens_re and rules.note_parens_re.search(gloss):
        note = " ".join(m.group(1)
                        for m in rules.note_parens_re.finditer(gloss))
        gloss = rules.note_parens_re.sub("", gloss)
    groups: list[str] = []
    if new and rules.rule7_parens:
        def keep(m):
            if not m.string[:m.start()].strip():
                return m.group(0)             # nothing before it: not attached to a gloss
            inner = [a for a in re.split(r"[.\s]+", m.group(1)) if a]
            if inner and all(a in table.codes for a in inner):
                groups.append(".".join(table.standard_for(a, language) for a in inner))
                return f"\uE000{len(groups) - 1}\uE001"
            return m.group(0)
        gloss = (RULE7_GROUP_SPACED if rules.rule7_spaced else RULE7_GROUP).sub(keep, gloss)

    def std_atom(atom: str) -> str:
        if atom in rules.context_atoms:
            for rule_atom, pattern, target, rule_lang in rules.context_rules:
                if rule_atom == atom and (rule_lang is None or rule_lang == language) \
                        and context_matches(pattern, context_forms):
                    if "+novoice" in pattern and _novoice_blocked(target, context_forms):
                        continue
                    return target
            # No diagnostic form: fall through to the table (maintainer card
            # Q5, 2026-11-15). A table row with an empty standard still keeps
            # the atom, which preserves the documented Yedda UV fallback.
        return table.standard_for(atom, language)

    def convert_tokens(tokens: list[str]) -> str:
        """tokens alternate atom, separator, atom, ... (split_re.split). ATOMS runs first (longest first): a run of
        atoms joined by '.' becomes its label, or stays as written (ATOMS-KEEP); every other atom converts alone."""
        out, i = [], 0
        while i < len(tokens):
            if i % 2 == 0 and tokens[i]:
                for run, label in rules.atom_runs_sorted:
                    k = len(run)
                    span = tokens[i:i + 2 * k - 1]
                    if len(span) == 2 * k - 1 and tuple(span[0::2]) == run and all(x == "." for x in span[1::2]):
                        out.append("".join(span) if label is None else label)
                        i += 2 * k - 1
                        break
                else:
                    out.append(std_atom(tokens[i]))
                    i += 1
                continue
            out.append(tokens[i])
            i += 1
        return "".join(out)

    def convert_flat(text: str, split: re.Pattern) -> str:
        out = []
        for part in (re.split(r"(<[^<>]+>)", text)
                     if rules.keep_brackets else [text]):
            if part.startswith("<") and part.endswith(">") and rules.keep_brackets:
                out.append("<" + convert_tokens(split.split(part[1:-1])) + ">")
            else:
                out.append(convert_tokens(split.split(part)))
        return "".join(out)

    split = rules.split_re
    if rules.residue_re and rules.residue_re.search(gloss):
        # Parentheses alone no longer make a gloss residue (maintainer 2026-12-16: "what i meant was to fix the
        # converter to handle codes in parentheses"; infix-gloss page round 4, card 1: "Yes, but not in
        # YeddaPalemeqBlog"): its codes convert on either side of the parentheses and inside them, the parentheses
        # stay, and the gloss is reported. Not for new=False (--redo-changed must reproduce the earlier output), not
        # under PARENS-RESIDUE-WHOLE, and not when any other residue character is left.
        if not new or rules.parens_whole or rules.residue_re.search(PAREN_CHARS.sub("", gloss)):
            return original, True, ""
        split = re.compile(f"({rules.split_re.pattern[1:-1]}|{PAREN_CHARS.pattern})")
        if report is not None:      # the main conversion only; the context checks call this function too
            report[original[:60]] += 1
    text = convert_flat(gloss, split).strip()
    for i, g in enumerate(groups):
        text = text.replace(f"\uE000{i}\uE001", f"({g})")
    if new:
        text = rule7_voice(text, table)
    return text, False, note


NOVOICE_TARGET = "#novoice-target:"


def _has_voice_code(target: str) -> bool:
    return any(p in VOICES for p in target.split("."))


def _novoice_blocked(target: str, context_forms) -> bool:
    """A +novoice rule with a voice-bearing target is skipped when another target won the word."""
    winners = [c for c in context_forms if c.startswith(NOVOICE_TARGET)]
    return bool(winners) and _has_voice_code(target) and NOVOICE_TARGET + target not in winners


def _novoice_winner(elements, table, rules, language, cores) -> str | None:
    """The voice-bearing +novoice target that gives a voiceless word its voice, when more than one could.

    Each +novoice rule tests the word as it was before any of them fired, so two of them (a bare perfective and a
    bare causative) could both add a voice to one word. Maintainer 2026-12-12, "Do the engine fix, it's approved.":
    the first voice-bearing target in rules-file order that fires on the word wins, and rules with other
    voice-bearing targets then see a voiced word (Kanakanavu ni-pa-ara-kuracʉ, 語法概論 9-3b p.95, is
    完成貌.受事焦點-使動-…: PFV.PV + plain CAUS). Rules with the same target (one per gloss language) fire together.
    """
    targets = []
    for _atom, pattern, target, rule_lang in rules.context_rules:
        if "+novoice" in pattern and (rule_lang is None or rule_lang == language) \
                and _has_voice_code(target) and target not in targets:
            targets.append(target)
    if len(targets) < 2:
        return None
    texts = ["".join(t.itertext()).strip() for el in elements for t in el.findall("TRANSL")
             if t.get("kindOf") != "standard" and t.get(XMLLANG) in GLOSS_LANGS]
    texts = [x for x in texts if x]
    unexpanded = [convert_gloss(x, table, rules, language, frozenset(cores - {"#novoice"}))[0] for x in texts]
    for target in targets:
        only = frozenset(cores | {NOVOICE_TARGET + target})
        if [convert_gloss(x, table, rules, language, only)[0] for x in texts] != unexpanded:
            return target
    return None


def _word_has_voice(elements, table, rules, language, context, new=False) -> bool:
    """Does any original gloss of the word (W or its M) carry a voice code once converted (old rules)?

    ``new=True`` (the +novoice condition) also restyles Rule-7 parens, so voice fused into a
    lexical gloss (``eat(AF)`` -> ``eat(AV)``) is detected too."""
    for el in elements:
        for t in el.findall("TRANSL"):
            if t.get("kindOf") == "standard" or t.get(XMLLANG) not in GLOSS_LANGS:
                continue
            text = "".join(t.itertext()).strip()
            if not text:
                continue
            conv, _res, _note = convert_gloss(text, table, rules, language, context, new=new)
            if any(p in VOICES for p in re.split(r"[.\-=<>\s/()（）]+", conv)):
                return True
    return False


def standard_voice(code: str, table: "Table", language: str) -> str | None:
    """The standard value of an original ``voice``: one of the four, or a cluster of them.

    A source that gives a word more than one voice writes them joined by ``/`` (alternative readings) or ``.``
    (all apply to the one word), the signs of the gloss tiers. Each code is looked up on its own and the
    result is joined by the same signs: ``AF/PF`` -> ``AV/PV``, ``AF.LF`` -> ``AV.LV``. Maintainer, 2026-12-10:
    "Standardize and then write the whole voice cluster."; 2026-12-11, asked whether to change this tool so:
    chose "Corpus gloss notation".

    A label inside a cluster that does not convert to one of AV/PV/LV/OV is kept as the source has it, beside the
    voices that do convert (``使役.受事`` -> ``使役.PV``). A value in which no code converts to a voice (a single
    unmapped code, or a cluster of them) is unmapped (None), and so is one with an empty piece.
    """
    pieces = re.split(r"([./])", code.strip())
    converted = []
    has_voice = False
    for position, piece in enumerate(pieces):
        if position % 2:
            converted.append(piece)
            continue
        if not piece.strip():
            return None
        target = table.standard_for(piece, language)
        if target in VOICES:
            has_voice = True
            converted.append(target)
        else:
            converted.append(piece)
    return "".join(converted) if has_voice else None


def standardize_voice_attribute(word: ET.Element, table: "Table", language: str, stats: collections.Counter) -> bool:
    """POL-066: derive the standard FORM's ``voice`` from the original FORM's, through the conversion table."""
    def base(kind):
        return next((f for f in word.findall("FORM") if f.get("kindOf") == kind and f.get("ver") is None), None)
    original, standard = base("original"), base("standard")
    code = original.get("voice") if original is not None else None
    if standard is None:
        if code:
            stats["voice_attribute_no_standard_form"] += 1
        return False
    target = standard_voice(code, table, language) if code else None
    if target is None:
        if code:
            stats["voice_attribute_unmapped"] += 1
        if standard.get("voice") is not None:
            del standard.attrib["voice"]
            stats["voice_attribute_removed"] += 1
            return True
        return False
    if standard.get("voice") == target:
        return False
    standard.set("voice", target)
    stats["voice_attribute_standardized"] += 1
    return True


def process_file(path: pathlib.Path, table: Table, rules: Rules, write: bool,
                 stats: collections.Counter, residue: collections.Counter, redo: bool = False,
                 voice_only: bool = False):
    tree = ET.parse(path)
    root = tree.getroot()
    language = language_of(root)
    changed = False
    # the next W sibling of each word (same parent, i.e. same sentence), for
    # the ">X" / "!>X" next-word context patterns (2026-11-24)
    next_word = {}
    for parent in root.iter():
        ws = parent.findall("W")
        for a, b in zip(ws, ws[1:]):
            next_word[id(a)] = b
    word_dialect = {}
    for sentence in root.iter("S"):
        dialect = sentence.get("dialect") or root.get("dialect")
        if dialect:
            for w in sentence.iter("W"):
                word_dialect[id(w)] = dialect
    for sentence in root.iter("S"):
        # POL-066: a single-word entry with no W tier carries voice on its own FORM
        if sentence.find("W") is None:
            changed |= standardize_voice_attribute(sentence, table, language, stats)
    for word in root.iter("W"):
        changed |= standardize_voice_attribute(word, table, language, stats)
        if voice_only:
            continue
        morphs = word.findall("M")
        if rules.needs_context:
            cores = set()
            if id(word) in word_dialect:
                cores.add(DIALECT_MARK + word_dialect[id(word)])
            for i, m in enumerate(morphs):
                for f in m.findall("FORM"):
                    if not f.text:
                        continue
                    core = form_core(f.text)
                    cores.add(core)
                    # positional marks for the opt-in "X$" (non-initial) and
                    # "^X" (initial) context patterns (2026-11-17)
                    cores.add(("#i0:" if i == 0 else "#i+:") + core)
            if len(morphs) >= 2:
                cores.add("#multi")   # for the reserved "+bound" pattern
            if not morphs:
                # unsegmented word: its own shape may satisfy affix patterns
                cores |= {"~" + form_core(f.text)
                          for f in word.findall("FORM") if f.text}
            nxt = next_word.get(id(word))
            if nxt is not None:
                for t in nxt.findall("TRANSL"):
                    if t.get("kindOf") in (None, "original"):
                        cores |= {"#next:" + a for a in re.split(r"\W+", "".join(t.itertext())) if a}
            if any("+novoice" in f for _a, f, _t, _l in rules.context_rules):
                # +novoice: the voice test runs with the context built so far,
                # so +novoice-conditioned rules do not fire inside it (a word
                # is judged on the voice it carries BEFORE these conversions).
                if not _word_has_voice([word] + morphs, table, rules, language,
                                       frozenset(cores), new=True):
                    cores.add("#novoice")
                    winner = _novoice_winner([word] + morphs, table, rules, language, cores)
                    if winner:
                        cores.add(NOVOICE_TARGET + winner)
            context = frozenset(cores)
        else:
            context = frozenset()
        to_add = {}
        if rules.add_rules:
            wf = next((f.text for f in word.findall("FORM") if f.get("kindOf") in (None, "original") and f.text),
                      None) or next((f.text for f in word.findall("FORM") if f.text), "") or ""
            stem = wf.strip().lower().split("=")[0]
            if any(k[0] == stem for k in rules.add_rules) and \
                    not _word_has_voice([word] + morphs, table, rules, language, context):
                for m in morphs:
                    for t in m.findall("TRANSL"):
                        v = rules.add_rules.get((stem, "".join(t.itertext()).strip()))
                        if v and t.get("kindOf") != "standard":
                            to_add[id(m)] = v
        word_adds: dict[str, list] = {}
        for i, m in enumerate(morphs):
            if id(m) in to_add:
                for t in m.findall("TRANSL"):
                    text = "".join(t.itertext()).strip()
                    if t.get("kindOf") != "standard" and t.get(XMLLANG) in GLOSS_LANGS and text and not len(t):
                        word_adds.setdefault(t.get(XMLLANG), []).append(
                            (i, len(morphs), convert_gloss(text, table, rules, language, context)[0], to_add[id(m)]))
        if rules.add_rules and not to_add and not any(
                "".join(t.itertext()).strip() for m in morphs for t in m.findall("TRANSL")
                if t.get("kindOf") != "standard"):
            word_adds = _word_only_adds(word, rules, stem, table, language, context)
        infixes: dict[str, list[str]] = {}
        if rules.infix_gloss_brackets:
            # glosses of the word's infix morphemes (original FORM -X-, POL-014), per gloss language
            for m in morphs:
                form = next((f.text for f in m.findall("FORM")
                             if f.get("kindOf") in (None, "original") and f.text), "") or ""
                if INFIX_FORM.fullmatch(form.strip()):
                    for t in m.findall("TRANSL"):
                        text = "".join(t.itertext()).strip()
                        if t.get("kindOf") != "standard" and t.get(XMLLANG) in GLOSS_LANGS and text:
                            infixes.setdefault(t.get(XMLLANG), []).append(
                                convert_gloss(text, table, rules, language, context)[0])
        for parent in [word] + morphs:
            before = {id(t) for t in parent.findall("TRANSL") if t.get("kindOf") == "standard"}
            changed |= _process_element(parent, table, rules, write, stats,
                                        residue, language, context, redo=redo,
                                        voice_to_add=to_add.get(id(parent)),
                                        infixes=infixes if parent is word else None,
                                        word_adds=word_adds if parent is word else None)
            if rules.twin_voice and parent is not word:
                changed |= _twin_voice(parent, rules, language, before, stats)
    if write and changed:
        tree.write(path, encoding="UTF-8", xml_declaration=True)
    return changed


def _twin_voice(m, rules, language, before, stats) -> bool:
    """TWIN-VOICE: a newly written standard gloss that only repeats the morpheme's form takes the voice code of
    the other gloss language's standard, if that is a voice code and nothing else."""
    form = next((f.text for f in m.findall("FORM") if f.get("kindOf") in (None, "original") and f.text), "") or ""
    fc = form_core(form.strip())
    if (fc, language) not in rules.twin_voice:
        return False
    std = {t.get(XMLLANG): t for t in m.findall("TRANSL")
           if t.get("kindOf") == "standard" and t.get(XMLLANG) in GLOSS_LANGS and not t.get("ver")}
    changed = False
    for lang, t in std.items():
        if id(t) in before or len(t) or form_core((t.text or "").strip()) != fc:
            continue
        for other_lang, o in std.items():
            atoms = [a for a in re.split(r"[.\-=<>\s()（）]+", o.text or "") if a]
            if other_lang != lang and atoms and all(a in VOICES for a in atoms):
                t.text = o.text
                stats["twin_voice"] += 1
                changed = True
                break
    return changed


def _process_element(parent, table, rules, write, stats, residue, language,
                 context, redo: bool = False, voice_to_add: str | None = None,
                 infixes: dict | None = None, word_adds: dict | None = None) -> bool:
    changed = False
    existing_standard = {(t.get(XMLLANG), t.get("ver"))
                         for t in parent.findall("TRANSL")
                         if t.get("kindOf") == "standard"}
    for transl in list(parent.findall("TRANSL")):
        kind = transl.get("kindOf")
        lang = transl.get(XMLLANG)
        ver = transl.get("ver")
        # A gloss may hold child elements (POL-021 <UNCLEAR/>); its text then
        # lives in transl.text AND the children's tails. Convert each text
        # segment, keep the children in place.
        segments = [("text", transl.text or "")] + \
                   [(child, child.tail or "") for child in transl]
        # A gloss that is only <UNCLEAR/> (the source's "?") is content too: its standard twin copies it (maintainer
        # 2026-11-27, Paiwan plan page card r7b, "Yes, fix it, tests first"; the standard tier is always complete).
        has_content = any(s.strip() for _, s in segments) or any(child.tag == "UNCLEAR" for child in transl)
        if kind == "standard" or lang not in GLOSS_LANGS or not has_content:
            continue
        if kind is None and not ver:
            # ver= variants stay unstamped: V022 forbids two same-lang
            # kindOf="original" TRANSLs and is not ver-aware
            transl.set("kindOf", "original")   # g5 stamp
            stats["stamped"] += 1
            changed = True
        full = "".join(s for _, s in segments).strip()
        if (lang, ver) in existing_standard:
            std = next((t for t in parent.findall("TRANSL") if t.get("kindOf") == "standard"
                        and t.get(XMLLANG) == lang and t.get("ver") == ver), None)
            if not redo or std is None:
                stats["preexisting_standard_kept"] += 1
                continue
            if len(std) or len(transl):               # <UNCLEAR/> children: not re-derived
                stats["redo_skipped_children"] += 1
                continue
            old, _r, _n = convert_gloss(full, table, rules, language, context, new=False)
            new_text, res, new_note = convert_gloss(full, table, rules, language, context, new=True)
            if infixes and infixes.get(lang) and not res:
                new_text = bracket_infixes(new_text, infixes[lang])
            if voice_to_add and not res:
                new_text = add_voice(new_text, voice_to_add)
                stats["voice_added"] += 1
            if word_adds and word_adds.get(lang) and not res:
                new_text = add_voice_to_word(new_text, word_adds[lang])
            cur = (std.text or "").strip()
            if cur != old.strip():
                stats["handmade_standard_kept"] += 1
            elif new_text != cur:
                std.text = new_text
                if new_note:
                    std.set("notes", new_note)
                stats["redone"] += 1
                changed = True
            else:
                stats["preexisting_standard_kept"] += 1
            continue
        converted_segments = []
        any_res = False
        note_parts = []
        kept = collections.Counter()    # segments converted with their parentheses kept
        for where, seg in segments:
            if seg.strip():
                std_seg, is_res, seg_note = convert_gloss(
                    seg.strip(), table, rules, language, context, report=kept)
                any_res = any_res or is_res
                if seg_note:
                    note_parts.append(seg_note)
            else:
                std_seg = seg
            converted_segments.append((where, std_seg))
        if not any_res:
            rules.paren_kept.update(kept)
        if any_res:   # any residue segment: the whole gloss copies verbatim
            converted_segments = segments
            stats["residue"] += 1
            residue[full[:60]] += 1
        elif "".join(s for _, s in converted_segments) != "".join(
                s for _, s in segments):
            stats["converted"] += 1
        else:
            stats["copied"] += 1
        if infixes and infixes.get(lang) and not any_res and len(converted_segments) == 1:
            converted_segments = [("text", bracket_infixes(converted_segments[0][1], infixes[lang]))]
            stats["infix_bracketed"] += 1
        if voice_to_add and not any_res and len(converted_segments) == 1:
            converted_segments = [("text", add_voice(converted_segments[0][1], voice_to_add))]
            stats["voice_added"] += 1
        if word_adds and word_adds.get(lang) and not any_res and len(converted_segments) == 1:
            with_voice = add_voice_to_word(converted_segments[0][1], word_adds[lang])
            if with_voice != converted_segments[0][1]:
                converted_segments = [("text", with_voice)]
                stats["voice_added_to_word"] += 1
        new = ET.Element("TRANSL")
        new.set(XMLLANG, lang)
        new.set("kindOf", "standard")
        if ver:
            # V085: same-lang standards are discriminated by ver
            new.set("ver", ver)
        if note_parts and not any_res:
            # NOTE-PARENS chunks removed from the text live on the notes attr
            new.set("notes", " ".join(note_parts))
        new.text = converted_segments[0][1]
        for (child, _), (_w, std_tail) in zip(segments[1:],
                                              converted_segments[1:]):
            copy = ET.Element(child.tag, dict(child.attrib))
            copy.tail = std_tail
            new.append(copy)
        new.tail = transl.tail
        idx = list(parent).index(transl)
        parent.insert(idx + 1, new)
        existing_standard.add((lang, ver))
        changed = True
        stats["standard_added"] += 1
    return changed


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--corpus", help="corpus name under Corpora/ (uses the "
                    "repo's Glossing/ConversionTables/<corpus>[.rules].tsv)")
    ap.add_argument("--corpora_path", default="Corpora")
    ap.add_argument("--path", help="explicit XML file/dir (with --table/--rules)")
    ap.add_argument("--table")
    ap.add_argument("--rules")
    ap.add_argument("--redo-changed", action="store_true",
                    help="re-derive existing tool-made standard glosses that the Rule 7 rules change")
    ap.add_argument("--voice-attribute-only", action="store_true",
                    help="only derive FORM/@voice on standard FORMs (POL-066); leave every gloss untouched")
    ap.add_argument("--write", action="store_true",
                    help="modify XML in place (default: dry run)")
    args = ap.parse_args()

    repo = pathlib.Path(__file__).resolve().parents[2]
    if args.corpus:
        xml_root = pathlib.Path(args.corpora_path) / args.corpus / "XML"
        table_p = repo / "Glossing" / "ConversionTables" / f"{args.corpus}.tsv"
        rules_p = repo / "Glossing" / "ConversionTables" / f"{args.corpus}.rules.tsv"
    else:
        if not (args.path and args.table and args.rules):
            ap.error("need --corpus, or --path with --table and --rules")
        xml_root, table_p, rules_p = (pathlib.Path(args.path),
                                      pathlib.Path(args.table),
                                      pathlib.Path(args.rules))
    table, rules = Table(table_p), Rules(rules_p)
    files = ([xml_root] if xml_root.is_file()
             else sorted(xml_root.rglob("*.xml")))
    stats: collections.Counter = collections.Counter()
    residue: collections.Counter = collections.Counter()
    nfiles = 0
    for f in files:
        try:
            process_file(f, table, rules, args.write, stats, residue, redo=args.redo_changed,
                         voice_only=args.voice_attribute_only)
            nfiles += 1
        except ET.ParseError as err:
            print(f"PARSE ERROR {f}: {err}", file=sys.stderr)
    mode = "WROTE" if args.write else "DRY RUN"
    print(f"{mode}: {nfiles} files | " +
          " ".join(f"{k}={v}" for k, v in sorted(stats.items())))
    if residue:
        print(f"residue ({sum(residue.values())} glosses copied verbatim; "
              "top 10):")
        for g, n in residue.most_common(10):
            print(f"  {g!r} ×{n}")
    if rules.paren_kept:
        print(f"parentheses kept, codes converted ({sum(rules.paren_kept.values())} glosses; top 10):")
        for g, n in rules.paren_kept.most_common(10):
            print(f"  {g!r} ×{n}")


if __name__ == "__main__":
    main()
