#!/usr/bin/env python3
"""NonAVDetector: does the case marking around a verb suggest a non-Actor-Voice verb?

For a list of verbs (a CSV naming each word by file and W id), run each language's case-marking tests and report, per
verb, whether the "hard" suite (every chosen test above 95% precision) and the "soft" suite (above 80%) flag it as
non-AV. It is a smell test for groups of verbs (e.g. do zero-marked verbs look like glossed AV or glossed non-AV verbs?),
NOT accurate enough to be used for glossing. Documentation:
docs/site/en-us/the-bank-architecture/developers/utilities/nonavdetector.md

    python QC/utilities/NonAVDetector.py --verbs verbs.csv --out results.csv --summary-by group
    python QC/utilities/NonAVDetector.py --retrain [--verbs verbs.csv] [--write]

The input CSV is also the definition of "verb": wherever a test asks whether a neighbouring word is a verb, the answer is
"it is listed". So list every verb in the sentences you care about and pick out groups with a column. Without --verbs,
--retrain uses the definitions the tests were developed with (words carrying a voice label; see VERB_DEFAULTS).

Every rule below was decided by the maintainer on the "AV from Case Marking" decision page (claudeplans/
av-case-marking-handoff.md has the record); the comments quote him where a rule is his.
"""
from __future__ import annotations

import argparse
import collections
import copy
import csv
import datetime
import json
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))
from QC.corpus_counts import is_published_xml, load_language_codes  # noqa: E402

MODEL_PATH = Path(__file__).resolve().with_name("nonav_detector_model.json")
DOC_PATH = _REPO_ROOT / "docs/site/en-us/the-bank-architecture/developers/utilities/nonavdetector.md"
XL = "{http://www.w3.org/XML/1998/namespace}lang"
RESERVED = ["language", "glossed_voice", "hard", "soft", "na_reason", "tests_fired"]

# ---------------------------------------------------------------------------------------------------------------------
# Glosses
# ---------------------------------------------------------------------------------------------------------------------
SPLIT = re.compile(r"[-=.:+\s/\\()\[\]、,;<>⟨⟩~＋]+")
VOICE_NONAV = {"PV", "LV", "OV", "UV", "UV1", "UV2", "NAF", "IV", "BV"}
PRON_ZH = set("我你他她它") | {"我們", "你們", "他們", "咱們"}
NMLZ = {"NMLZ", "NMZ", "名物化"}   # maintainer 2026-11-27: "all languages should lose anything with NMLZ"
# A word with a piece glossed as a relativizer. These were excluded for part of 2026-12-22 (card r14-ckv-ni-an) and
# put back the same day: maintainer, chat: "OK, I changed my mind about REL. Those stay in our analyses." The grammars
# say relative clauses keep their voice (the head must be the subject of the relative clause's verb). has_rel() is kept
# so that reports can count them.
REL = {"REL", "關係詞", "關係化"}


def comps(g):
    return [p for p in SPLIT.split(g or "") if p]


def units(w):
    """(form, gloss) per glossed morpheme; the word itself when no morpheme carries a gloss."""
    ms = [(f, g) for f, g in w["morphs"] if g]
    return ms if ms else ([(w["form"], w["gloss"])] if w["gloss"] else [])


def is_gen(g, lang):
    c = comps(g)
    if lang == "Truku" and "屬" in c:
        return True   # Nowbucyang thesis writes the genitive in Chinese
    return any(p == "GEN" or re.fullmatch(r"[123][A-Z]*GEN", p) for p in c)


def is_person(g):
    c = comps(g)
    return any(re.match(r"[123]", p) for p in c) or any(p in PRON_ZH for p in c)


def gen_pron(g, lang):
    return is_gen(g, lang) and is_person(g)


_VOICES = VOICE_NONAV | {"AV"}
_LEXICAL = re.compile(r"[a-z\u4e00-\u9fff]")
# Maintainer 2026-12-19: "for Tsou, Seediq, and Thao, the final voice suffix determines the voice of the verb" (Thao is
# not covered by the detector).
FINAL_SUFFIX_LANGS = {"Seediq", "tsu"}


def tier_voices(w):
    """(voice labels in the word's English standard glosses, in its Chinese ones). Maintainer 2026-12-19: a voice
    label counts "in either English or Chinese, only excluding cases where the English and Chinese disagree"."""
    ve, vz = set(), set()
    for e, z in w.get("tiers", ()):
        ve |= set(comps(e)) & _VOICES
        vz |= set(comps(z)) & _VOICES
    return ve, vz


def tiers_disagree(w):
    ve, vz = tier_voices(w)
    return bool(ve and vz and ve != vz)


def final_suffix_voice(w):
    """The voice label of the word's final voice suffix, or None: the last morpheme with a voice label must stand
    after every morpheme that has a meaning gloss, have no meaning gloss itself, and carry exactly one voice label."""
    t = w.get("tiers", ())
    if len(t) < 2:
        return None
    vs = [(set(comps(e)) | set(comps(z))) & _VOICES for e, z in t]
    lex = [i for i, (e, z) in enumerate(t) if any(_LEXICAL.search(c) for c in comps(e) + comps(z) if c not in _VOICES)]
    vi = [i for i, v in enumerate(vs) if v]
    if not vi or not lex or vi[-1] <= max(lex) or len(vs[vi[-1]]) != 1:
        return None
    return next(iter(vs[vi[-1]]))


def voice(w):
    c = set()
    for _, g in units(w):
        c |= set(comps(g))
    ve, vz = tier_voices(w)
    return (c & _VOICES) | ve | vz


def has(w, code):
    return any(code in comps(g) for _, g in units(w))


def has_nmlz(w):
    return any(set(comps(g)) & NMLZ for _, g in units(w))


def has_rel(w):
    return any(set(comps(g)) & REL for _, g in units(w))


def untested(w):
    """Nominalised: never a training word and never classified (reported NA). Relativised words are tested."""
    return has_nmlz(w)


def gold(w):
    """The glossers' voice for a word: AV, nonAV, mixed (both), or None (no voice label, or nominalised)."""
    if untested(w):
        return None
    if tiers_disagree(w):
        return None
    v = voice(w)
    if not v:
        return None
    if len(v) > 1 and w.get("lang") in FINAL_SUFFIX_LANGS:
        fv = final_suffix_voice(w)
        if fv:
            v = {fv}
    if v == {"AV"}:
        return "AV"
    if "AV" not in v:
        return "nonAV"
    return "mixed"


def scored(w):
    return gold(w) in ("AV", "nonAV") and not has(w, "AUX")


def is_nom(g):
    return any(p == "NOM" or re.fullmatch(r"[123][A-Z]*NOM", p) for p in comps(g))


# ---------------------------------------------------------------------------------------------------------------------
# "Is this word a verb?"  A word's "_v" is True/False when a verb list was given, None otherwise; with None each check
# uses the definition the tests were developed with (there are four, kept so --retrain reproduces the record).
# ---------------------------------------------------------------------------------------------------------------------
VERB_DEFAULTS = {
    "label": lambda w: gold(w) is not None,                    # tests A (Paiwan proclitic), B, C, D
    "label_scored": lambda w: gold(w) in ("AV", "nonAV"),      # test F
    "any_voice": lambda w: bool(voice(w)),                     # tests E, E', NB, OB, the Truku filter, rule (a)
    "voice_not_aux": lambda w: bool(voice(w)) and not has(w, "AUX"),   # tests PC, SP
    "scored": scored,                                          # test FW
}


def is_verb(w, kind):
    v = w.get("_v")
    return VERB_DEFAULTS[kind](w) if v is None else v


# ---------------------------------------------------------------------------------------------------------------------
# Grammar tables
# ---------------------------------------------------------------------------------------------------------------------
# Tests each language's grammar licenses (2026-11-30 rule: a licensed test is always in the pool).
LIC = {"Seediq": ["A", "B", "D"], "Truku": ["A", "B"], "ami": ["A", "C"], "szy": ["C", "D"], "ckv": ["A", "C", "D"],
       "tay": ["A", "B"], "xnb": ["A", "B", "KE"], "tsu": ["B", "C", "F"], "tao": ["B", "C"], "pwn": ["A"], "bnn": [], "xsy": []}
# Maintainer 2026-12-12, card pwn_nb: "Count it as licensed by the grammar (PDF 59): Paiwan hard becomes A+NB+D, 316 / 5".
NB_LICENSED = {"pwn"}
FUNC = {"NEG", "AUX", "PFV", "PROG", "PRG", "PST", "PAST", "FUT", "IRR", "HAB", "CFACT", "NFAC", "CONT", "COS", "ASP", "PRF",
        "PERF", "進行貌", "完成貌", "未來式", "否定", "否定詞", "助動詞", "RLS"}
# Forms each grammar's pronoun table shows as nominative, or as both nominative and genitive: a GEN label on them is the
# glosser's call, so a pronoun hit made only of these forms does not count.
SAMEFORM = {
    "Seediq": {"su", "ta", "nami", "miyan", "namu"},             # 賽德克語 表5.1 PDF 86
    "tay": {"su'", "ta'", "su", "ta"},                            # 泰雅語 表5.2 PDF 89
    "ckv": {"iku", "isu", "ita", "imi", "imu"},                  # 噶瑪蘭語 表5.2 PDF 81
    "xnb": {"in", "ni", "ini", "nni", "iini", "'in", "'ini", "ku", "kia", "kasu", "kita", "kim", "kamu"},  # 卡那卡那富語 表5.1 PDF 82
    "tsu": {"'o", "'u", "ko", "ta", "to", "mza", "mu", "hin'i"},  # 鄒語 表5.2 PDF 65
    "tao": {"ko", "namen", "ta", "tamo", "takamo", "tanyo"},     # 達悟語 表5.2 PDF 119
    "pwn": {"su", "sun"},                                         # 排灣語 PDF 78
    "Truku": {"su", "ta", "nami", "namu"},                       # 太魯閣語 表5.1 PDF 99
}
# Genitive-only bound pronouns in each grammar's table: candidates for the 90% rule. Maintainer 2026-12-11: "If the grammar
# says a form is genitive-only, at at least 90% of the times that it is glossed in our corpora it is glossed as genitive,
# then treat as being genitive for AV case-marking test."
GEN_ONLY = {
    "pwn": {"ku", "nia", "tja", "'u"},                 # Whitehorn 1967 + 排灣語語法概論 表5.2 PDF 76–77
    "ckv": {"ku", "su", "na", "ta", "niaq", "numi"},   # 噶瑪蘭語 表5.2 PDF 81
    "Seediq": {"mu", "na", "daha"},                    # 賽德克語 表5.1 PDF 86
    "Truku": {"mu", "na", "nia", "deha"},              # 太魯閣語 表5.1 PDF 99
    "tay": {"maku'", "mu", "nya'", "myan", "mamu"},    # 泰雅語 表5.2 PDF 89
    "tsu": {"si", "he"},                               # 鄒語 表5.2 PDF 65
    "bnn": set(),                                      # 布農語 表5.3 PDF 109: no genitive-only form
    "xnb": {"maku", "musu", "kee", "mita", "mia", "mu"},  # 卡那卡那富語 表5.1 PDF 82
}
# Maintainer 2026-12-11, pronoun page card pwn_rule: "Keep my card answer: treat tja and nia as GEN (no Paiwan corpus to
# check against), with the proclitic reading" -- replaces the 90% rule for Paiwan.
PAIWAN_GEN = {"tja", "nia"}
CASEPAT = re.compile(r"(NOM|GEN|OBL|ACC|ERG|POSS|LOC|TOP|AGT|主格|屬|斜格|所有格|主詞)")
ROLE = {"A", "U", "S"}


def norm(f):
    return (f or "").strip().strip("=-").lower()


def uncased(g):
    return is_person(g) and not CASEPAT.search(g or "") and not (set(comps(g)) & ROLE)


def caselab(g):
    for k, p in [("AGT", "AGT"), ("GEN", r"GEN|屬格|^屬$"), ("NOM", r"NOM|主格|主詞"), ("OBL", "OBL|斜格"), ("POSS", "POSS|所有格")]:
        if any(re.search(p, c) for c in comps(g)):
            return k
    return None


# ---------------------------------------------------------------------------------------------------------------------
# Reading the XML
# ---------------------------------------------------------------------------------------------------------------------
def _std(el, tag, lang=None):
    for c in el.findall(tag):
        if c.get("kindOf") == "standard" and (lang is None or c.get(XL) == lang):
            return (c.text or "").strip()
    return None


def _gloss(el):
    """Standard English gloss; the standard Chinese one where there is no English (zho-glossed corpora)."""
    e = _std(el, "TRANSL", "eng")
    return e if e is not None else _std(el, "TRANSL", "zho")


def lang_key(root):
    lang = root.get(XL)
    if lang == "trv":   # trv is Seediq or Truku; the dialect decides
        return "Truku" if root.get("dialect") == "Truku" else "Seediq"
    return lang


def read_file(path, rel, keep_unglossed=False):
    """Sentences of one XML file: dict(corpus, lang, file, sid, words=[dict(id, form, gloss, morphs, _v)])."""
    root = ET.parse(path).getroot()
    lang = lang_key(root)
    corpus = rel.split("/")[1] if rel.startswith("Corpora/") else rel.split("/")[0]
    out = []
    for s in root.iter("S"):
        ws = [dict(id=w.get("id"), form=_std(w, "FORM"), gloss=_gloss(w),
                   morphs=[(_std(m, "FORM"), _gloss(m)) for m in w.findall("M")], _v=None, lang=lang,
                   tiers=[(_std(m, "TRANSL", "eng") or "", _std(m, "TRANSL", "zho") or "") for m in w.findall("M")]
                   or [(_std(w, "TRANSL", "eng") or "", _std(w, "TRANSL", "zho") or "")]) for w in s.findall("W")]
        if ws and (keep_unglossed or any(w["gloss"] or any(g for _, g in w["morphs"]) for w in ws)):
            out.append(dict(corpus=corpus, lang=lang, file=rel, sid=s.get("id"), words=ws))
    return out


def load_corpora(root):
    """Every published XML file with a word tier and a standard tier (the training data)."""
    sents = []
    for f in sorted((root / "Corpora").glob("**/*.xml")):
        rel = f.relative_to(root).as_posix()
        if not is_published_xml(rel):
            continue
        head = f.read_text(encoding="utf8", errors="replace")
        if "<W" not in head or 'kindOf="standard"' not in head:
            continue
        try:
            sents += read_file(f, rel)
        except ET.ParseError:
            continue
    return sents


# ---------------------------------------------------------------------------------------------------------------------
# Preparing the glosses (the same for training and for detection)
# ---------------------------------------------------------------------------------------------------------------------
def _map_glosses(w, fn):
    w["gloss"] = fn(w["form"], w["gloss"])
    w["morphs"] = [(f, fn(f, g)) for f, g in w["morphs"]]


def strip_hps_ku(sents):
    """HundredPaiwanStories labels ku 'I' 1SG.GEN only where the next word is a non-AV verb (PR #444), which would make
    "genitive before the verb => non-AV" true by construction; read those as bare 1SG, as before PR #444."""
    n = 0

    def fn(f, g):
        nonlocal n
        if norm(f) == "ku" and g == "1SG.GEN":
            n += 1
            return "1SG"
        return g
    for s in sents:
        if s["corpus"] == "HundredPaiwanStories":
            for w in s["words"]:
                _map_glosses(w, fn)
    return n


def add_gen(sents, forms):
    """Uncased person pronouns whose form is listed for the language get .GEN."""
    n = 0
    for s in sents:
        fs = forms.get(s["lang"])
        if not fs:
            continue
        for w in s["words"]:
            def fix(f, g):
                nonlocal n
                if g and uncased(g) and norm(f) in fs:
                    n += 1
                    return g + ".GEN"
                return g
            if w["morphs"]:
                w["morphs"] = [(f, fix(f, g)) for f, g in w["morphs"]]
            else:
                w["gloss"] = fix(w["form"], w["gloss"])
    return n


_SPLIT_KEEP = re.compile(r"([-=.:+\s/\\()\[\]、,;<>⟨⟩~＋]+)")


def bunun_obl_as_gen(sents):
    """Maintainer 2026-12-12, card bnn_label: "Score Bunun with every OBL read as GEN (form, not label)". NTU's Bunun
    glossers chose GEN vs OBL for mas / =s / =cia from the verb's voice, so reading their GEN label would score the
    glossers' voice decision against itself (his note: the documentation must say this avoids circularity)."""
    def fix(_f, g):
        return "".join("GEN" if p == "OBL" else p for p in _SPLIT_KEEP.split(g)) if g else g
    for s in sents:
        if s["lang"] == "bnn":
            for w in s["words"]:
                _map_glosses(w, fix)


def prepare(sents, forms, strip_ku=True):
    """In place: undo the voice-derived HPS ku genitives (training only), add .GEN to the listed pronoun forms,
    Bunun OBL -> GEN."""
    if strip_ku:
        strip_hps_ku(sents)
    add_gen(sents, forms)
    bunun_obl_as_gen(sents)


def genitive_survey(sents):
    """The 90% rule: for each genitive-only form, the share of its case-labelled glosses that are GEN (same language)."""
    cased = collections.defaultdict(collections.Counter)
    for s in sents:
        L = s["lang"]
        if L not in GEN_ONLY or (s["sid"] or "").endswith("-opt"):
            continue
        for w in s["words"]:
            for f, g in units(w):
                if is_person(g) and not uncased(g):
                    c = caselab(g)
                    if c:
                        cased[(L, norm(f))][c] += 1
    rows, forms = [], {}
    for L in GEN_ONLY:
        for n in sorted(GEN_ONLY[L]):
            c = cased.get((L, n), collections.Counter())
            tot = sum(c.values())
            share = c["GEN"] / tot if tot else None
            ok = share is not None and share >= 0.9
            rows.append(dict(lang=L, form=n, case_labelled=tot, gen=c["GEN"], share=share, qualifies=ok))
            if ok:
                forms.setdefault(L, set()).add(n)
    forms["pwn"] = set(PAIWAN_GEN)
    return rows, {L: sorted(v) for L, v in forms.items()}


# ---------------------------------------------------------------------------------------------------------------------
# Possessor masks
# ---------------------------------------------------------------------------------------------------------------------
# Rule (a), maintainer 2026-12-12: "2. Adopt rule (a)." A genitive inside a word other than the verb, with no voice label,
# after the word's content morpheme, is a possessor (laqi=na [child 3SG.GEN]); no test reads it. Languages whose grammar
# puts the possessor after the possessed noun.
POSS_LANGS = {"ckv", "ami", "szy", "tao", "Seediq", "pwn", "tsu", "xnb"}
FUNC_EN = set("""that this these those there here what who whom which where when how why something anything someone nothing
our your my his her their its you we they me him them it i us
and then so but because if or although since while before after until than therefore hence thus also too
in to at from of on for toward towards up down out with about via into onto by as the a an
already still only just again even very really real true indeed like be being.like be.like be.like.this be.thus so.called
maybe perhaps probably surely definitely completely together first now today yet later_on more more.than about exact
self all many any other some each every well yes no not oh okay ok ah eh hey
will must can should would may might
one two three four five six seven eight nine ten num past
compl excl hort invol qal red stat perf inc exc""".split())
FUNC_ZH = set("""那 這 那裡 這裡 那個 這個 那樣 這樣 和 在 什麼 哪裡 多少 因為 還 誰 但是 當 真的 據說 全部 或 很 如何 現在 何時 從
以前 不 所以 到 比較 也 為什麼 又 沒 沒有 一 二 三 四 五 明天 昨天 今天 我的 你的 他的 我們的 非人 重疊 屬於 如果 就 都 再 先 一起
立刻 剛剛 久 慢慢 很久 一下 當時 往下 突然 優先 原本""".split())
GRAM_ZH = re.compile("格|焦|標記|詞|助|態|貌|時態|否定|主題|連|代名|語氣|疑問|複數|單數|人稱|表未來|未來式|表地方|狀態改變")


def content_atom(c):
    if re.search(r"[a-z]", c):
        lc = c.lower()
        if re.fullmatch(r"[a-z]{1,2}", lc):
            return False
        return lc not in FUNC_EN and not re.fullmatch(r"[A-Z0-9.]*", c)
    if re.search(r"[一-鿿]", c):
        return c not in FUNC_ZH and not GRAM_ZH.search(c)
    return False


def content_word(w):
    return any(content_atom(c) for _, g in units(w) for c in comps(g))


def _masked(g):
    return re.sub(r"GEN", "POSSR", g)


def _copy_with(w, morphs):
    x = dict(w)
    x["morphs"] = morphs
    if not w["morphs"] or not [m for m in w["morphs"] if m[1]]:
        x["gloss"] = morphs[0][1] if morphs else w["gloss"]
    return x


def _mask_word_a(w, L):
    if is_verb(w, "any_voice") or not content_word(w):
        return w, 0
    seen, out, n = False, [], 0
    for f, g in units(w):
        cs = comps(g)
        if seen and is_gen(g, L):
            out.append((f, _masked(g)))
            n += 1
        elif not seen and is_gen(g, L) and any(content_atom(c) for c in cs) and \
                min(k for k, c in enumerate(cs) if content_atom(c)) < min(k for k, c in enumerate(cs) if c == "GEN" or c.endswith("GEN")):
            out.append((f, _masked(g)))   # one unit "head.3SG.GEN": content atom before GEN
            n += 1
        else:
            out.append((f, g))
        if any(content_atom(c) for c in cs):
            seen = True
    return (_copy_with(w, out), n) if n else (w, 0)


def mask_a(ws, i, L):
    if L not in POSS_LANGS:
        return ws
    out, changed = [], False
    for j, w in enumerate(ws):
        if j == i:
            out.append(w)
            continue
        x, n = _mask_word_a(w, L)
        changed |= bool(n)
        out.append(x)
    return out if changed else ws


def mask_nmlz(ws, i, L):
    """Maintainer 2026-12-22 (possessive-vs-genitive page, card r12-det-nmlz-gen, "Detector: ignore a genitive attached
    to a word glossed NMLZ, in every dialect"): chose "Yes, every dialect". A genitive piece on a word glossed NMLZ,
    and a genitive clitic written as a separate word right after it (Truku =mu), belongs to the nominalisation: no
    test reads it. The verb being tested (word i) is never touched."""
    out, changed = list(ws), False

    def hide(w):
        return _copy_with(w, [(f, re.sub(r"GEN|屬格|屬", "POSSR", g) if is_gen(g, L) else g) for f, g in units(w)])
    for j, w in enumerate(ws):
        if j == i or not has_nmlz(w):
            continue
        if any(is_gen(g, L) for _, g in units(w)):
            out[j] = hide(w)
            changed = True
        k = j + 1
        if k < len(ws) and k != i and clitic_side(ws[k]) == "before" \
                and any(is_gen(g, L) for _, g in units(ws[k])):
            out[k] = hide(ws[k])
            changed = True
    return out if changed else ws


def _pieces(w):
    return [re.sub(r"[-=<>~]", "", f or "").lower() for f, _ in (w.get("morphs") or [])]


def genitive_is_no_evidence(w, L):
    """Word forms whose doer is genitive whatever the voice, so a genitive says nothing about non-AV: never flagged.

    Yami ka- forms. Maintainer 2026-12-22 (chat): "For Yami ka- forms, the non-AV test, the affix parser ... should
    ignore what is marked genitive." The ka- paradigm puts its doer in the genitive for every voice (Rau 2024
    pp. 16-17; 何德華、董瑪女 2018, table 16.2 p. 230).
    Amis and Sakizaya pi- forms with no non-actor voice of their own. Maintainer 2026-12-22 (chat): "Assuming this is
    reliably true for the pi- prefix in these languages, then the genitive argument for these should be taken by the
    non-AV test as evidence of AV, not UV. If it is not reliably true, then we should simply skip the genitive tests
    in the non-AV test for pi- forms in these languages." pi- alone is the non-finite form of actor-voice mi- (event
    nominals such as "ko pi-palo no miso", with a genitive doer), but pi- also stands inside non-actor forms where
    another affix carries the voice (sa-pi-, pi-...-an, pa-pi-...-en: 73 such words in the data), so the rule is
    limited to pi- words that carry no non-actor voice label; those with one are tested as before."""
    p = _pieces(w)
    if L == "tao":
        return len(p) > 1 and p[0] == "ka"
    if L in ("ami", "szy"):
        return len(p) > 1 and "pi" in p and voice(w) <= {"AV"}
    return False


def mask_b(ws, i, L):
    """Rule (b), used only inside test E' (card rule_b: "No, keep it only inside E′"): a genitive word right after a content
    word other than the verb loses its genitive reading; words next to the verb, and genitives carried by an auxiliary or
    negator, are exempt."""
    if L not in POSS_LANGS:
        return ws
    out, changed = list(ws), False
    for j in range(1, len(ws)):
        if j == i or j - 1 == i or j == i - 1:
            continue
        if any(c in ("AUX", "NEG") or c.startswith("AUX") or c.startswith("NEG") for _, g in units(ws[j]) for c in comps(g)):
            continue
        if content_word(ws[j - 1]) and any(is_gen(g, L) for _, g in units(ws[j])):
            out[j] = _copy_with(ws[j], [(f, _masked(g) if is_gen(g, L) else g) for f, g in units(ws[j])])
            changed = True
    return out if changed else ws


# ---------------------------------------------------------------------------------------------------------------------
# The tests. Each looks at the words around verb i; none looks at the verb's own voice label.
# ---------------------------------------------------------------------------------------------------------------------
LABEL = {"A": "genitive on the verb",
         "B": "genitive on the negator/auxiliary before the verb",
         "C": "genitive pronoun is the next word",
         "D": "genitive case marker is the next word",
         "F": "auxiliary before the verb glossed NAF (Tsou)",
         "E": "next word genitive, then a nominative before the next verb",
         "W1": "any genitive within 1 word (either side)",
         "W2": "any genitive within 2 words (either side)",
         "W1x": "within 1 word, no oblique/accusative within 3 words",
         "W2x": "within 2 words, no oblique/accusative within 3 words",
         "P1": "genitive on the word just before",
         "P2": "genitive within 2 words before",
         "PC": "genitive anywhere before, back to the previous verb",
         "PA": "genitive anywhere before the verb",
         "SP": "single-verb sentence, genitive anywhere",
         "SA": "genitive anywhere in the sentence",
         "Ep": "genitive between the verb and the next verb or nominative (one must follow), rule (b) applied",
         "NB": "patient (nominative) between the verb and a genitive (Paiwan, Kavalan, Atayal, Bunun)",
         "OB": "oblique between the verb and a genitive (Sakizaya, Tsou)",
         "FW": "genitive pronoun on the sentence's first word, verb is the first verb after it",
         "KE": "third-person =ke / =kee on the verb, or ke / kee as the next word (Kanakanavu)"}
NAMES = list(LABEL)
NB_LANGS = {"pwn", "ckv", "tay", "bnn"}
OB_LANGS = {"szy", "tsu"}
# Maintainer 2026-12-20, on Kanakanavu third-person =ke: "we can add it to our non-AV test, if it isn't already in it.
# (Specifically, add it as a test to be considered and rerun the training; it should end up added)". The form is read by
# its spelling, glossed or not. Licensed by Zeitoun 2024 (Handbook ch. 48) p.23: "=ke '3.gen.nsa', which only attaches
# to uv-marked verbs". In the comprehensive verb list it stands on, or right after, 141 verbs: 131 PV, 7 AV, 2 OV, 1 LV.
# Maintainer 2026-12-20: "Add the fused pronouns misu, saku, maku to the detector" / "Add the three fused forms to the
# non-AV detector and report current precision and recall." Seediq and Truku have three pronouns that fuse a genitive
# actor with a nominative undergoer (賽德克語語法概論 table 5.1 p.62; 太魯閣語語法概論 table 5.2 p.74; Lee 2024 p.21: they
# occur only in non-actor-voice clauses). On the verb, or as the word right after it, they count for test A like a
# genitive pronoun on the verb, whatever case the gloss gives, provided the gloss is a pronoun's (a person code).
FUSED_GEN = {"Seediq": {"misu", "saku", "maku"}, "Truku": {"misu", "saku", "maku"}}
KE_LANGS = {"xnb"}
KE_FORMS = {"ke", "kee"}
PROCLITIC = {"pwn"}       # pronoun page card pwn_proclitic: "Yes, read a genitive pronoun word directly before the verb (Paiwan only)"
D_ATTACHED = {"ami", "pwn"}   # card d_att: "For your Amis and Paiwan examples, it seems obvious we should add these to D."
B_VOICED_SKIP = {"tsu"}   # card tsu_B: "Read voiced auxiliaries and step over up to 2 particles (278 / 11)"
SKIP_MA = {"szy"}         # card szy_ma: "Skip ma- verbs in the Sakizaya tests"
O_FILTER = {"Truku"}      # "Truku test O needs to be used as a filter: *don't* mark something as non-AV if test O marks it AV."
TRUKU_OBL_FORMS = {"kenan", "knan", "sunan", "snan", "hiyaan", "tenan", "tnan", "menan", "mnan", "munan", "dhiyaan"}  # 表5.1 PDF 99
OBL = re.compile(r"^(OBL|ACC|斜格|受格|賓格)")
OBLP = re.compile(r"^(OBL|ACC|LOC|[123][A-Z]*OBL|[123][A-Z]*ACC)$")
INTRO = {"CONJ", "DM", "FIL", "FS", "TOP", "PART", "and", "then", "so", "but", "because", "when", "if"}


def counts_hit(r, hits, L):
    if not hits:
        return False
    if r == "D":
        return True
    return not all(h.strip("=").lower() in SAMEFORM.get(L, set()) for h in hits)


def gens(w, L):
    return [((f or "").strip("=").lower(), is_person(g)) for f, g in units(w) if is_gen(g, L)]


def ok(h, L):
    return any(not (p and f in SAMEFORM.get(L, set())) for f, p in h)


def window(ws, i, L, k):
    return [((f or "").strip("=").lower(), is_person(g)) for j in range(max(0, i - k), min(len(ws), i + k + 1))
            for f, g in units(ws[j]) if is_gen(g, L)]


def has_obl(ws, i, k):
    return any(OBL.match(c) for w in ws[max(0, i - k):i + k + 1] for _, g in units(w) for c in comps(g))


def pron_units(w, L):
    return [(f, g) for f, g in units(w) if gen_pron(g, L)]


def is_func_host(w, L):
    if is_verb(w, "label"):
        return False
    rest = [g for f, g in units(w) if not is_person(g)]
    if not rest:
        return False
    cs = [c for g in rest for c in comps(g)]
    return bool(cs) and all(c in FUNC for c in cs)


def standalone_pron(w, L):
    u = units(w)
    return len(u) == 1 and is_person(u[0][1]) and not is_verb(w, "label")


# Maintainer 2026-12-26: "for clitics, we treat them as attached to their headword even if they are spelled as distinct.
# The `=` in either the FORM or the gloss should tell us that it is a clitic and what it is attached to (which side the
# = is on tells us attachment direction)." Same day, on the card listing the places that count clitic words as words
# (among them "The non-AV detector's word windows"), he chose "Apply the same rule in all of them, with tests", with the
# note: "In all these cases, adjust for the fact that the clitic may be in the same W as the headword or may be in an
# adjacent W." A word whose form or gloss both begins and ends with `=`: "that's just an error that should be
# addressed", so it is read as an ordinary word, not as a clitic.
def clitic_side(w):
    """'before' if the word is a clitic of the word before it (its form or its gloss begins with '='), 'after' if of
    the word after it (ends with '='), None if it is not a clitic word. Not a clitic: '=' at both ends of the form or
    of the gloss, and a form and a gloss that point in opposite directions (the direction cannot be read)."""
    f, g = (w.get("form") or "").strip(), (w.get("gloss") or "").strip()
    begins, ends = [x.startswith("=") for x in (f, g)], [x.endswith("=") for x in (f, g)]
    if any(begins) == any(ends):   # no '=' at either end, or '=' at both ends
        return None
    return "before" if any(begins) else "after"


def clitic_tail(ws, i):
    """Enclitics written as their own words (clitic_side 'before') right after word i."""
    out, j = [], i + 1
    while j < len(ws) and clitic_side(ws[j]) == "before":
        out.append(ws[j])
        j += 1
    return out


def _own_units(w):
    """A word's morphemes as (form, gloss); the word itself when it has none, or none of them is glossed."""
    return list(w["morphs"]) if any(g for _, g in w["morphs"]) else [(w["form"], w["gloss"])]


def attach_clitics(ws, i):
    """(words, index of word i) with every clitic word folded into its host as extra morphemes, in the order written,
    so that every test reads a clitic written as its own W exactly as it reads one inside the host's W: the clitic
    takes no place in a word window and is never "the next word" or "the word before". The host is the nearest word
    that is not a clitic word, across clitic words pointing the same way; a clitic word with no such host (first or
    last in the sentence, or facing a clitic word that points the other way) stays a word. Word i, the word being
    tested, is never folded into another word. The same list is returned when the sentence has no clitic word."""
    side = [clitic_side(w) for w in ws]
    side[i] = None
    host = {}
    for j, s in enumerate(side):
        if s:
            step = -1 if s == "before" else 1
            k = j + step
            while 0 <= k < len(ws) and side[k] == s:
                k += step
            if 0 <= k < len(ws) and side[k] is None:
                host[j] = k
    if not host:
        return ws, i
    out, new_i = [], i
    for j, w in enumerate(ws):
        if j in host:
            continue
        mine = sorted(k for k, h in host.items() if h == j)
        if mine:
            x = dict(w)
            x["morphs"] = ([m for k in mine if k < j for m in _own_units(ws[k])] + _own_units(w)
                           + [m for k in mine if k > j for m in _own_units(ws[k])])
            w = x
        if j == i:
            new_i = len(out)
        out.append(w)
    return out, new_i


def rule_A(ws, i, L):
    u = units(ws[i]) + [x for w in clitic_tail(ws, i) for x in units(w)]
    h = [f for f, g in u if gen_pron(g, L)]
    if L in FUSED_GEN:
        fz = FUSED_GEN[L]
        # maintainer 2026-12-20: "remove the fused pronoun tokens from the detector unless they are actually glossed as
        # pronouns" (Seediq maku after asi is glossed "therefore" or not at all: it is not the pronoun there)
        own = [(f, g) for f, g in ws[i]["morphs"][1:]] + [x for w in clitic_tail(ws, i) for x in units(w)]
        if i + 1 < len(ws):
            own += units(ws[i + 1])
        h = h + [f for f, g in own if (f or "").strip("=").lower() in fz and g and is_person(g) and f not in h]
    if L in PROCLITIC and i > 0:
        u = units(ws[i - 1])
        if len(u) == 1 and gen_pron(u[0][1], L) and not is_verb(ws[i - 1], "label"):
            h = h + [u[0][0]]
    return h


def _rule_B_plain(ws, i, L):
    hits, j, k = [], i - 1, 0
    while j >= 0 and k < 2 and standalone_pron(ws[j], L):
        hits += [f for f, g in pron_units(ws[j], L)]
        j -= 1
        k += 1
    if j >= 0 and is_func_host(ws[j], L):
        return hits + [f for f, g in pron_units(ws[j], L)]
    return []


def _host_ok_voiced(w, L):
    if is_func_host(w, L):
        return True
    if not has(w, "AUX"):
        return False
    rest = [c for f, g in units(w) if not is_person(g) for c in comps(g)]
    return bool(rest) and all(c in FUNC or c in VOICE_NONAV or c == "AV" for c in rest)


def _skippable(w):
    cs = [c for f, g in units(w) for c in comps(g)]
    return bool(cs) and all(c in FUNC or c == "FIL" for c in cs) and not is_verb(w, "label")


def _rule_B_voiced_skip(ws, i, L, skip=2):
    j, k, hits, s = i - 1, 0, [], 0
    while j >= 0:
        if k < 2 and standalone_pron(ws[j], L):
            hits += [f for f, g in pron_units(ws[j], L)]
            j -= 1
            k += 1
            continue
        if _host_ok_voiced(ws[j], L):
            p = [f for f, g in pron_units(ws[j], L)]
            if p or hits or not (s < skip and _skippable(ws[j])):
                return hits + p
        if s < skip and _skippable(ws[j]):
            j -= 1
            s += 1
            continue
        return []
    return []


def rule_B(ws, i, L):
    return _rule_B_voiced_skip(ws, i, L) if L in B_VOICED_SKIP else _rule_B_plain(ws, i, L)


def rule_C(ws, i, L):
    if i + 1 < len(ws):
        u = units(ws[i + 1])
        if len(u) == 1 and gen_pron(u[0][1], L) and not is_verb(ws[i + 1], "label"):
            return [u[0][0]]
    return []


def rule_D(ws, i, L):
    if i + 1 < len(ws):
        u = units(ws[i + 1])
        if len(u) == 1 and is_gen(u[0][1], L) and not is_person(u[0][1]) and not is_verb(ws[i + 1], "label"):
            return [u[0][0]]
        if L in D_ATTACHED and len(u) >= 2 and not is_verb(ws[i + 1], "label") and not any(is_person(g) for _, g in u):
            gm = [f for f, g in u if is_gen(g, L)]
            if gm:
                return gm
    return []


def rule_F(ws, i, L):
    """Tsou (card tsu_F): the nearest auxiliary before the verb (up to 3 words back, stopping at a verb) is glossed NAF."""
    if L != "tsu":
        return []
    for j in range(i - 1, max(-1, i - 4), -1):
        if has(ws[j], "AUX"):
            return [ws[j]["form"] or "aux"] if "NAF" in voice(ws[j]) else []
        if is_verb(ws[j], "label_scored"):
            return []
    return []


def _obl_pron(w):
    us = units(w)
    if len(us) == 1 and is_person(us[0][1]) and ("OBL" in comps(us[0][1]) or "斜" in (us[0][1] or "")):
        return True
    return (w["form"] or "").lower().strip(".,?!") in TRUKU_OBL_FORMS   # card Truku_form = "form"


def rule_O(ws, i, L):
    """Truku: an oblique pronoun within 3 words after the verb (stopping at a verb) says AV."""
    if L != "Truku":
        return []
    for j in range(i + 1, min(len(ws), i + 4)):
        if is_verb(ws[j], "any_voice"):
            break
        if _obl_pron(ws[j]):
            return [ws[j]["form"]]
    return []


def _voice_form(w):
    for f, g in units(w):
        if set(comps(g)) & (VOICE_NONAV | {"AV"}):
            return (f or "").strip("-=<>").lower()


def clause_end(ws, i):
    for j in range(i + 1, len(ws)):
        if is_verb(ws[j], "any_voice"):
            return j
    return len(ws)


def test_E(ws, i, L):
    e = clause_end(ws, i)
    if i + 1 < e and any(is_gen(g, L) for f, g in units(ws[i + 1])):
        return any(any(is_nom(g) for f, g in units(ws[k])) for k in range(i + 2, e))
    return False


def test_Ep(ws, i, L):
    """Maintainer 2026-12-12: "a genitive appears between the verb and the next verb or nominative"; the end word must exist."""
    j = i + 1
    while j < len(ws) and not is_verb(ws[j], "any_voice") and not any(is_nom(g) for f, g in units(ws[j])):
        j += 1
    if j >= len(ws):
        return False
    return ok([x for k in range(i + 1, j) for x in gens(ws[k], L)], L)


def test_FW(ws, i, L):
    j = 0
    while j < len(ws) and units(ws[j]) and all(c in INTRO for f, g in units(ws[j]) for c in comps(g)):
        j += 1
    gp = [f for f, g in units(ws[j]) if gen_pron(g, L) and (f or "").strip("=").lower() not in SAMEFORM.get(L, set())] if j < len(ws) else []
    return j < i and not is_verb(ws[j], "scored") and bool(gp) and not any(is_verb(x, "scored") for x in ws[j + 1:i])


def test_between(ws, i, L, kind):
    """NB: a nominative (Atayal: or a bare content word) right after the verb, then a genitive within the next 3 words, with
    no verb and (card pwn_nb's 14/0 version) no oblique before it. OB: an oblique right after the verb, then a genitive."""
    if i + 1 >= len(ws) or is_verb(ws[i + 1], "any_voice") or ok(gens(ws[i + 1], L), L):
        return False
    w = ws[i + 1]
    cs = [c for f, g in units(w) for c in comps(g)]
    if kind == "NB":
        first = any(is_nom(g) for f, g in units(w)) or (L == "tay" and bool(cs) and all(content_atom(c) for c in cs))
    else:
        first = any(OBLP.match(c) for c in cs)
    if not first:
        return False
    for k in range(i + 2, min(len(ws), i + 5)):
        if is_verb(ws[k], "any_voice"):
            return False
        if gens(ws[k], L):
            return ok(gens(ws[k], L), L)
        if kind == "NB" and any(OBLP.match(c) for f, g in units(ws[k]) for c in comps(g)):
            return False
    return False


def test_KE(ws, i, L):
    """Kanakanavu =ke / =kee as a clitic of word i (after the word's first morpheme, or written with '='), or the word
    ke / kee right after it."""
    def k(f):
        return (f or "").strip("=").lower() in KE_FORMS
    parts = [p for p in re.split(r"[=]", ws[i]["form"] or "")[1:]]
    if any(k(p) for p in parts) or any(k(f) for f, _ in ws[i]["morphs"][1:]) or any(k(w["form"]) for w in clitic_tail(ws, i)):
        return True
    return i + 1 < len(ws) and k(ws[i + 1]["form"])


def fire(ws0, i, L):
    """The set of tests that flag word i of sentence ws0 (already prepared) as non-AV."""
    if genitive_is_no_evidence(ws0[i], L):
        return set()
    if L in SKIP_MA and _voice_form(ws0[i]) == "ma":
        return set()
    # Clitic words are part of their host from here on (maintainer 2026-12-26, quoted at clitic_side). The two checks
    # above are about the verb's own affixes and read the word as written.
    ws0, i = attach_clitics(ws0, i)
    ws0 = mask_nmlz(ws0, i, L)
    if L in O_FILTER and rule_O(mask_a(ws0, i, L), i, L):
        return set()
    nv = sum(is_verb(w, "voice_not_aux") for w in ws0)
    ws = mask_a(ws0, i, L)
    wsb = mask_b(ws, i, L)
    f = set()
    for r, fn in (("A", rule_A), ("B", rule_B), ("C", rule_C), ("D", rule_D), ("F", rule_F)):
        if counts_hit(r, [x or "" for x in fn(ws, i, L)], L):
            f.add(r)
    w1, w2, ob = ok(window(ws, i, L, 1), L), ok(window(ws, i, L, 2), L), has_obl(ws, i, 3)
    if w1:
        f.add("W1")
    if w2:
        f.add("W2")
    if w1 and not ob:
        f.add("W1x")
    if w2 and not ob:
        f.add("W2x")
    if i > 0 and ok(gens(ws[i - 1], L), L):
        f.add("P1")
    if ok([x for j in range(max(0, i - 2), i) for x in gens(ws[j], L)], L):
        f.add("P2")
    k = i - 1
    while k >= 0 and not is_verb(ws[k], "voice_not_aux"):
        k -= 1
    if ok([x for j in range(k + 1, i) for x in gens(ws[j], L)], L):
        f.add("PC")
    if ok([x for j in range(i) for x in gens(ws[j], L)], L):
        f.add("PA")
    allg = ok([x for w in ws for x in gens(w, L)], L)
    if allg:
        f.add("SA")
    if allg and nv == 1:
        f.add("SP")
    if test_E(ws, i, L):
        f.add("E")
    if test_FW(ws, i, L):
        f.add("FW")
    if L in NB_LANGS and test_between(ws, i, L, "NB"):
        f.add("NB")
    if L in OB_LANGS and test_between(ws, i, L, "OB"):
        f.add("OB")
    if test_Ep(wsb, i, L):
        f.add("Ep")
    if L in KE_LANGS and test_KE(ws, i, L):
        f.add("KE")
    return f


# ---------------------------------------------------------------------------------------------------------------------
# Choosing the tests (--retrain). Maintainer 2026-12-12: "Let's start with the test that has the highest precision. Then we
# calculate precision on the remaining items not flagged by that test and take the highest precision one of those. And so
# on. The "hard" test suite is the suite we have when there are no more tests with >95% precision on remaining items to be
# added. The "soft" test suite is the suite when we have no more tests with >80% precision on remaining items to be added."
# Pool: "rules should only be considered for a language if (prior to adopting any other rules) it correctly flags at least
# 5% of cases (this restriction does not apply to grammar-licensed rules). In the one-at-a-time version, it must flag at
# least 5 true positives to be adopted."
# ---------------------------------------------------------------------------------------------------------------------
def score_corpus(sents):
    """[(gold, fired)] per language for every training verb: AV-only or non-AV-only, not an auxiliary, not '-opt'."""
    rows = collections.defaultdict(list)
    for s in sents:
        L = s["lang"]
        if L not in LIC or (s["sid"] or "").endswith("-opt"):
            continue
        ws = s["words"]
        for i, w in enumerate(ws):
            if w.get("_v") is False or not scored(w):
                continue
            rows[L].append((gold(w), frozenset(fire(ws, i, L))))
    return rows


def _tally(R, pred):
    return [sum(1 for g, f in R if pred(f) and g == "nonAV"), sum(1 for g, f in R if pred(f) and g == "AV")]


def choose(rows):
    out = {}
    for L in LIC:
        R = rows.get(L, [])
        nn = sum(g == "nonAV" for g, _ in R)
        single = {r: _tally(R, lambda f, r=r: r in f) for r in NAMES}
        licensed = set(LIC[L]) | ({"NB"} if L in NB_LICENSED else set())
        pool = [r for r in NAMES if r in licensed or single[r][0] >= 0.05 * nn]
        chosen, steps, rem = [], [], list(R)
        while True:
            cand = []
            for r in pool:
                if r in chosen:
                    continue
                t, a = _tally(rem, lambda f, r=r: r in f)
                if t >= 5:
                    cand.append((t / (t + a), t, r, a))
            if not cand:
                break
            cand.sort(key=lambda x: (-x[0], -x[1], x[2]))
            p, t, r, a = cand[0]
            if p <= 0.80:
                steps.append(dict(stop=True, best=r, tp=t, fp=a, prec=p))
                break
            chosen.append(r)
            rem = [x for x in rem if r not in x[1]]
            steps.append(dict(test=r, tp=t, fp=a, prec=p, union=_tally(R, lambda f: bool(f & set(chosen))),
                              tier="hard" if p > 0.95 and all(s.get("tier") == "hard" for s in steps) else "soft",
                              runners=[[c[2], c[1], c[3]] for c in cand[1:4]]))
        hard = [s["test"] for s in steps if s.get("tier") == "hard"]
        soft = [s["test"] for s in steps if "test" in s]
        out[L] = dict(N=[len(R) - nn, nn], single=single, pool=pool, steps=steps, hard=hard, soft=soft,
                      hard_union=_tally(R, lambda f: bool(f & set(hard))) if hard else None,
                      soft_union=_tally(R, lambda f: bool(f & set(soft))) if soft else None)
    return out


# ---------------------------------------------------------------------------------------------------------------------
# Verb lists
# ---------------------------------------------------------------------------------------------------------------------
def read_verb_csv(path):
    with open(path, newline="", encoding="utf-8") as f:
        rd = csv.DictReader(f)
        cols = rd.fieldnames or []
        rows = list(rd)
    problems = []
    for need in ("path", "w_id"):
        if need not in cols:
            problems.append(f"missing required column {need!r} (columns: {cols})")
    clash = [c for c in cols if c in RESERVED]
    if clash:
        problems.append(f"column name(s) reserved for the output: {clash}")
    if problems:
        sys.exit(f"{path}: " + "; ".join(problems))
    for r in rows:
        r["path"] = (r["path"] or "").strip().removeprefix("./")
        r["w_id"] = (r["w_id"] or "").strip()
    seen, dup = set(), []
    for k, r in enumerate(rows, start=2):
        key = (r["path"], r["w_id"])
        if key in seen:
            dup.append(f"line {k}: {r['path']} {r['w_id']}")
        seen.add(key)
    if dup:
        sys.exit(f"{path}: {len(dup)} duplicate (path, w_id) row(s):\n  " + "\n  ".join(dup))
    return cols, rows


def mark_verbs(sents, rows):
    """Set each word's _v from the list; return {(path, w_id): (sentence, index)}. Stops if a listed word is missing."""
    want = {(r["path"], r["w_id"]) for r in rows}
    found = {}
    for s in sents:   # every word gets an answer: a word in a file the list never names is not a verb
        for i, w in enumerate(s["words"]):
            key = (s["file"], w["id"])
            w["_v"] = key in want
            if key in want:
                found[key] = (s, i)
    missing = sorted(want - set(found))
    if missing:
        sys.exit(f"{len(missing)} listed word(s) not found:\n  " + "\n  ".join(f"{p} {i}" for p, i in missing))
    return found


def load_listed_files(root, rows):
    sents, bad = [], []
    for p in sorted({r["path"] for r in rows}):
        f = root / p
        if not f.is_file():
            bad.append(p)
            continue
        sents += read_file(f, p, keep_unglossed=True)
    if bad:
        sys.exit(f"{len(bad)} listed file(s) not found under {root}:\n  " + "\n  ".join(bad))
    return sents


# ---------------------------------------------------------------------------------------------------------------------
# Detection
# ---------------------------------------------------------------------------------------------------------------------
def language_names():
    names = load_language_codes()
    names.update(Seediq="Seediq", Truku="Truku")
    return names


def glossed_voice(w):
    v = voice(w)
    if not v:
        return "none"
    if len(v) > 1 and w.get("lang") in FINAL_SUFFIX_LANGS and not tiers_disagree(w) and final_suffix_voice(w):
        v = {final_suffix_voice(w)}
    if v == {"AV"}:
        return "AV"
    return "non-AV" if "AV" not in v else "both"


def detect(rows, root, model):
    sents = load_listed_files(root, rows)
    forms = {L: set(v) for L, v in model["genitive_forms"].items()}
    # Maintainer 2026-12-14: "When actually classifying for real, shouldn't we use what we know? THat is, if it is
    # (after our standardization) glossed as GEN, it really ought to be considered GEN!" The HPS ku fix is for training.
    prepare(sents, forms, strip_ku=False)
    found = mark_verbs(sents, rows)
    names = language_names()
    out = []
    for r in rows:
        s, i = found[(r["path"], r["w_id"])]
        L = s["lang"]
        m = model["languages"].get(L)
        hard_t, soft_t = (m["hard"], m["soft"]) if m else ([], [])
        skip = untested(s["words"][i])   # nominalised: not classified (maintainer 2026-11-27, 2026-12-22)
        f = fire(s["words"], i, L) if soft_t and not skip else set()
        hard = int(bool(f & set(hard_t))) if hard_t and not skip else "NA"
        soft = int(bool(f & set(soft_t))) if soft_t and not skip else "NA"
        reason = ("language not covered" if not m else "nominalised word" if skip
                  else "no test for this language" if not soft_t
                  else "no hard test for this language" if not hard_t else "")
        out.append(dict(r, language=names.get(L, L), glossed_voice=glossed_voice(s["words"][i]), hard=hard, soft=soft,
                        na_reason=reason, tests_fired="+".join(t for t in soft_t if t in f)))
    return out


def summarize(results, col):
    """Per level of `col`, per language: rows, and flagged / tested for hard and soft (NA rows are not 'tested')."""
    agg = collections.OrderedDict()
    for r in results:
        for key in ((r[col], r["language"]), (r[col], "all languages")):
            a = agg.setdefault(key, [0, 0, 0, 0, 0])
            a[0] += 1
            if r["hard"] != "NA":
                a[1] += 1
                a[2] += r["hard"]
            if r["soft"] != "NA":
                a[3] += 1
                a[4] += r["soft"]
    keys = sorted(agg, key=lambda k: (str(k[0]), k[1] == "all languages", k[1]))

    def frac(x, n):
        return f"{x} / {n} ({100 * x / n:.1f}%)" if n else "NA"
    return [{col: k[0], "language": k[1], "rows": agg[k][0], "hard flagged / tested": frac(agg[k][2], agg[k][1]),
             "soft flagged / tested": frac(agg[k][4], agg[k][3])} for k in keys]


def print_table(rows, fh=sys.stdout):
    if not rows:
        return
    cols = list(rows[0])
    w = {c: max(len(c), *(len(str(r[c])) for r in rows)) for c in cols}
    print("  ".join(c.ljust(w[c]) for c in cols), file=fh)
    for r in rows:
        print("  ".join(str(r[c]).ljust(w[c]) for c in cols), file=fh)


# ---------------------------------------------------------------------------------------------------------------------
# Retraining
# ---------------------------------------------------------------------------------------------------------------------
def skip_untrained(sents, verb_rows, root):
    """Training reads only sentences with a standard-tier gloss in the files load_corpora reads. A listed word that is in
    its file but outside that data cannot be a training word: drop it and say how many, per file. A word that is not in
    its file at all (or a file that does not exist) still stops the run, so a wrong row is caught."""
    have = {(s["file"], w["id"]) for s in sents for w in s["words"]}
    rest = [r for r in verb_rows if (r["path"], r["w_id"]) not in have]
    if not rest:
        return verb_rows
    inside = {(s["file"], w["id"]) for s in load_listed_files(root, rest) for w in s["words"]}
    missing = sorted({(r["path"], r["w_id"]) for r in rest} - inside)
    if missing:
        sys.exit(f"{len(missing)} listed word(s) not found:\n  " + "\n  ".join(f"{p} {i}" for p, i in missing))
    trained_files = {s["file"] for s in sents}
    per = collections.Counter(r["path"] for r in rest)
    lines = [f"    {p}  {n}  ({'in sentences with no standard-tier gloss' if p in trained_files else 'no sentence of this file is training data: none has a standard-tier gloss, or the file is not a published XML'})"
             for p, n in sorted(per.items())]
    print(f"--retrain: {len(rest)} listed word(s) skipped, not in the training data:\n" + "\n".join(lines), file=sys.stderr)
    return [r for r in verb_rows if (r["path"], r["w_id"]) in have]


def train(root, verb_rows=None):
    sents = load_corpora(root)
    strip_hps_ku(sents)
    survey, forms = genitive_survey(sents)
    add_gen(sents, {L: set(v) for L, v in forms.items()})
    bunun_obl_as_gen(sents)
    if verb_rows is not None:
        verb_rows = skip_untrained(sents, verb_rows, root)
        mark_verbs(sents, verb_rows)
    rows = score_corpus(sents)
    langs = choose(rows)
    corpora = collections.defaultdict(collections.Counter)
    for s in sents:
        L = s["lang"]
        if L in LIC and not (s["sid"] or "").endswith("-opt") and any(w.get("_v") is not False and scored(w) for w in s["words"]):
            corpora[L][s["corpus"]] += 1
    names = language_names()
    for L, v in langs.items():
        v["name"] = names.get(L, L)
        v["corpora"] = dict(corpora[L].most_common())
    try:
        commit = subprocess.run(["git", "-C", str(root), "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    except OSError:
        commit = ""
    return dict(trained_on=dict(formosanbank_commit=commit or "unknown", date=datetime.date.today().isoformat(),
                                verbs="every word with a voice label (default)" if verb_rows is None else "verb list"),
                genitive_forms=forms, genitive_survey=survey, languages=langs)


def _pr(u, nn):
    if not u or not sum(u):
        return "—", "—"
    return f"{100 * u[0] / sum(u):.1f}%", (f"{100 * u[0] / nn:.1f}%" if nn else "—")


def compare(old, new):
    lines = []
    for L, n in new["languages"].items():
        o = (old or {}).get("languages", {}).get(L)
        def desc(v):
            return (f"hard {'+'.join(v['hard']) or 'none'} {v['hard_union']}  soft {'+'.join(v['soft']) or 'none'} "
                    f"{v['soft_union']}  words AV {v['N'][0]} non-AV {v['N'][1]}")
        same = o is not None and all(o[k] == n[k] for k in ("hard", "soft", "hard_union", "soft_union", "N"))
        lines.append(f"{n['name']:11} {'unchanged' if same else 'CHANGED'}")
        if not same:
            lines.append(f"   old: {desc(o) if o else '(none)'}")
        lines.append(f"   new: {desc(n)}")
    of = (old or {}).get("genitive_forms", {})
    for L in sorted(set(of) | set(new["genitive_forms"])):
        if of.get(L) != new["genitive_forms"].get(L):
            lines.append(f"genitive forms {L}: {of.get(L)} -> {new['genitive_forms'].get(L)}")
    return "\n".join(lines)


def doc_tables(model):
    langs = model["languages"]
    t1 = ["| Language | Voice-marked words | Hard tests | Hard precision | Hard recall | Soft tests | Soft precision | Soft recall |",
          "|---|---|---|---|---|---|---|---|"]
    for L, v in langs.items():
        av, nn = v["N"]
        hp, hr = _pr(v["hard_union"], nn)
        sp, sr = _pr(v["soft_union"], nn)
        t1.append(f"| {v['name']} | {av + nn:,} ({av:,} AV, {nn:,} non-AV) | {' + '.join(v['hard']) or 'none'} | {hp} | {hr} | "
                  f"{' + '.join(v['soft']) or 'none'} | {sp} | {sr} |")
    t2 = ["| Language | Corpora (sentences with at least one training word) |", "|---|---|"]
    for L, v in langs.items():
        t2.append(f"| {v['name']} | " + ", ".join(f"{c} {n:,}" for c, n in v["corpora"].items()) + " |")
    t3 = ["| Language | Forms read as genitive |", "|---|---|"]
    names = {L: v["name"] for L, v in langs.items()}
    for L, fs in sorted(model["genitive_forms"].items(), key=lambda x: names.get(x[0], x[0])):
        t3.append(f"| {names.get(L, L)} | {', '.join(fs)} |")
    meta = (f"Trained on FormosanBank {model['trained_on']['formosanbank_commit']} ({model['trained_on']['date']}); "
            f"verbs: {model['trained_on']['verbs']}.")
    return {"table": "\n".join(t1), "training": "\n".join(t2), "forms": "\n".join(t3), "meta": meta}


def write_doc_tables(model, path=DOC_PATH):
    text = path.read_text(encoding="utf-8")
    for name, body in doc_tables(model).items():
        a, b = f"<!-- nonav:{name}:start -->", f"<!-- nonav:{name}:end -->"
        if a not in text or b not in text:
            sys.exit(f"{path}: markers {a} / {b} not found")
        pre, rest = text.split(a, 1)
        _, post = rest.split(b, 1)
        text = pre + a + "\n" + body + "\n" + b + post
    path.write_text(text, encoding="utf-8")


# ---------------------------------------------------------------------------------------------------------------------
def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0], formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--verbs", type=Path, help="CSV of verbs: columns path (relative to the FormosanBank folder) and w_id; "
                    "other columns are copied to the output")
    ap.add_argument("--out", default="-", help="output CSV (default: standard output)")
    ap.add_argument("--summary-by", help="input column to summarise by: per value and language, flagged / tested")
    ap.add_argument("--summary-out", type=Path, help="also write the summary as CSV")
    ap.add_argument("--retrain", action="store_true", help="choose the tests again on all glossed data; prints old vs new")
    ap.add_argument("--write", action="store_true", help="with --retrain: save the model and the documentation tables")
    ap.add_argument("--root", type=Path, default=_REPO_ROOT, help="FormosanBank folder (default: this checkout)")
    ap.add_argument("--model", type=Path, default=MODEL_PATH)
    a = ap.parse_args(argv)
    old = json.loads(a.model.read_text(encoding="utf-8")) if a.model.exists() else None
    if a.retrain:
        verb_rows = read_verb_csv(a.verbs)[1] if a.verbs else None
        new = train(a.root, verb_rows)
        print(compare(old, new))
        if a.write:
            a.model.write_text(json.dumps(new, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
            write_doc_tables(new)
            print(f"wrote {a.model} and the tables in {DOC_PATH}")
        else:
            print("(nothing saved; add --write to save the model and the documentation tables)")
        return 0
    if not a.verbs:
        ap.error("--verbs is required (or use --retrain)")
    if old is None:
        sys.exit(f"no model at {a.model}; run --retrain --write first")
    cols, rows = read_verb_csv(a.verbs)
    if a.summary_by and a.summary_by not in cols:
        sys.exit(f"--summary-by {a.summary_by!r}: no such column in {a.verbs}")
    results = detect(rows, a.root, old)
    fh = sys.stdout if a.out == "-" else open(a.out, "w", newline="", encoding="utf-8")
    wr = csv.DictWriter(fh, fieldnames=cols + RESERVED)
    wr.writeheader()
    wr.writerows(results)
    if fh is not sys.stdout:
        fh.close()
    if a.summary_by:
        summ = summarize(results, a.summary_by)
        print_table(summ, sys.stderr if a.out == "-" else sys.stdout)   # never mixed into a CSV on standard output
        if a.summary_out:
            with open(a.summary_out, "w", newline="", encoding="utf-8") as f:
                w = csv.DictWriter(f, fieldnames=list(summ[0]))
                w.writeheader()
                w.writerows(summ)
    return 0


if __name__ == "__main__":
    sys.exit(main())
