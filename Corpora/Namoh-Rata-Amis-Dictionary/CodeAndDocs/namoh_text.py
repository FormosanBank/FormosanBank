"""Text rules for Namoh Rata definitions and example sentences (rulings of the 2026-12-15 decision
page, round 4). Imported by generate_xml.py; pure functions, tested in tests/test_namoh_text.py.

Definitions
  kind_of(d)        which kind of definition with Latin letters this is (the classes the round-4 page
                    counted): B Bible verse, E "=" list, L loanword origin, A Amis phrase after the
                    Chinese, O other, None no Latin letters.
  cut_amis(d)       A: (definition, amis, translation or None), or None when the cut is not clean.
                    Ruling def-amis: "A. Cut all 373" + "But move to example sentences doc!"
  cut_bible(d)      B: (definition, [(amis, zh, reference)], dropped trailing text), or None.
                    Ruling def-bible: "A. Cut the 83 clean ones" + "These tend to have some additional
                    junk after the final example translation. DRop that, then cut out the example
                    sentences into example sentence entries."
  is_formula(d)     a grammar formula ("+動詞詞根+ en(G) = aka +動詞詞根+"). Note on def-eq: "Drop the
                    grammar formulas unless they were otherwise handled."
  drop_appendix(d)  removes the book's "see Appendix" pointers (（參閱附錄…）, "，參閱附錄…"). Note on def-eq: "this
                    phrase is dictionary navigation and can be dropped everywhere."
  parens_to_note(d, every=False)
                    (definition, [notes]): each （第…人稱…） group moves out of the definition into a note
                    (round 6, def-labels "B" = "Only parentheses of the form （第…人稱…）" + note "Everything in
                    parentheses for these four should go to a note."); every=True moves every （…） group
                    (the four entries the note names, listed in tables/definition_notes.tsv).
Headword lines the site split (round 7: hw-lines "A", hw-eqdef "A", hw-code "A")
  code_fragment(a)  an example that starts with the tail of a code the site cut at "(" ("N)= kecec",
                    "F)。Ma'icang …"): ([codes], text after it), or None.
  eq_words(a)       the words of an "=" line: [(word, [codes])]; a line without "=" is one word.
  eq_definition(d)  a definition "= word 中文": (word, 中文), or None.
Example sentences ("=" kinds, ruling ex-eq "C. Split W and S, codes become subdialect" + "For the Ps,
drop everything in the parentheses, then handle the remainder as normal. Drop the Ms.")
  eq_kind(a)        P / W / S / M, or None when the sentence has no "=".
  drop_eq_parens(a) a P sentence without its "(= …)" groups.
  split_sides(a)    W or S: [(side as printed, side without its code, [codes])], the codes being a
                    trailing "(X)" or "(X Y)" on the side.
"""
import re

CJK = "㐀-鿿"
REF = r"（[^（）]*\d+\s*[：:]\s*\d+[^（）]*）"
_CODE = re.compile(r"\s*\(\s*([A-Za-z][A-Za-z\-]*\.?(?:[\s,]+[A-Za-z][A-Za-z\-]*\.?)*)\s*\)\s*$")


def kind_of(d):
    d = d or ""
    if not re.search(r"[A-Za-z]{2,}", d):
        return None
    if re.search(REF, d) and re.search(r'[“”"]', d):
        return "B"
    if "=" in d:
        return "E"
    if re.search(r"(英|日|德|荷|拉丁|台|閩|華)[^。]{0,8}(借詞|音|文|語)", d) and len(re.findall(r"[A-Za-z]+", d)) <= 4:
        return "L"
    if re.search(r"[。；，]\s*[A-Z][a-z']+( [a-z'^:]+)+", d) or re.search(r"^[^A-Za-z]+[A-Za-z'^]+( [A-Za-z'^:]+){2,}", d):
        return "A"
    return "O"


_A = re.compile(r"^(?P<d>[^A-Za-z]*?[。！？；])\s*(?P<a>[A-Za-z'^][A-Za-z'^:!?,.\- ]*[A-Za-z'^.!?])\s*"
                r"(?P<t>(?:[" + CJK + r"]|[，、；。！？（）「」…]).*)?$")


def cut_amis(d):
    m = _A.match(d or "")
    if not m:
        return None
    t = (m["t"] or "").strip() or None
    return m["d"].strip(), m["a"].strip(), t


_VERSE = re.compile(r'[“"]\s*(?P<a>[^“”"]+?)\s*(?:[”"]|’’|’)\s*\.?\s*「(?P<t>[^」]+)」\s*(?P<r>' + REF + ")")


def cut_bible(d):
    ms = list(_VERSE.finditer(d or ""))
    if not ms:
        return None
    head = d[:ms[0].start()].strip()
    verses = [(m["a"].strip(), m["t"].strip(), m["r"][1:-1].strip()) for m in ms]
    junk = d[ms[-1].end():].strip(" 。.")
    return head, verses, junk


def is_formula(d):
    return bool(re.search(r"詞根\s*\+|\+\s*動詞詞根", d or ""))


def drop_appendix(d):
    """Remove 參閱附錄 pointers: a whole （參閱附錄…） group (anything after its first comma is kept, in
    its own parentheses), a group the site cut off at the end ("…（參閱附錄"), and a "，參閱附錄…" clause
    inside another group."""
    if "參閱附錄" not in (d or ""):
        return d

    def whole(m):
        rest = m.group(1).split("，", 1)
        return f"（{rest[1]}）" if len(rest) > 1 and rest[1].strip() else ""
    d = re.sub(r"（\s*參閱附錄([^（）]*)）", whole, d)
    d = re.sub(r"[，,]\s*參閱附錄[^（）。]*", "", d)
    d = re.sub(r"（\s*參閱附錄[^（）]*$", "", d)
    d = re.sub(r"([。.])\s*。", r"\1", d)
    return d.strip()


def parens_to_note(d, every=False):
    pat = r"（([^（）]*)）" if every else r"（(第[^（）]*人稱[^（）]*)）"
    notes = [m.strip() for m in re.findall(pat, d or "")]
    if not notes:
        return d, []
    d = re.sub(pat, "", d)
    d = re.sub(r"^[\s；;，,、]+", "", d)          # a group that opened the definition leaves its separator
    d = re.sub(r"([。.])\s*。", r"\1", d)
    return d.strip(), notes


_TAIL = re.compile(r"\s*((?:Sn|S|N|T|F|E|G|K|Kn|Mk|Mw|Tr|Pr|Fn|Fw|Z|J|En|C|A|R[\w\-]*)"
                   r"(?:[\s.,]+(?:Sn|S|N|T|F|E|G|K|Kn|Mk|Mw|Tr|Pr|Fn|Fw|Z|J|En|C|A|R[\w\-]*))*)\s*\)(.*)$", re.S)


def code_fragment(a):
    m = _TAIL.match(a or "")
    if not m:
        return None
    return re.split(r"[\s.,]+", m.group(1).strip()), m.group(2).strip()


def eq_words(a):
    a = (a or "").strip()
    if "=" not in a:
        m = _CODE.search(a)
        return [(a[:m.start()].strip(), re.split(r"[\s,]+", m.group(1).strip()))] if m else ([(a, [])] if a else [])
    return [(text, codes) for _, text, codes in split_sides(a) if text]


def eq_definition(d):
    m = re.match(r"\s*=\s*([^㐀-鿿（(]+?)\s*(?=[㐀-鿿（(])", d or "")
    if not m:
        return None
    return m.group(1).strip(), d[m.end():].strip()


def eq_kind(a):
    t = (a or "").strip()
    if "=" not in t:
        return None
    if re.search(r"\(\s*=", t):
        return "P"
    # words are counted without a side's trailing variety code: "'adawang (Sn)" is one word
    parts = [_CODE.sub("", p).strip() for p in t.split("=")]
    if all(len(p.split()) <= 1 for p in parts):
        return "W"
    if all(len(p.split()) >= 3 for p in parts):
        return "S"
    return "M"


def drop_eq_parens(a):
    """A P sentence without its "(= …)" groups (one level of nested parentheses inside is allowed). A
    group the source never closes is left as printed: where it ends is not known."""
    t = re.sub(r"\s*\(\s*=(?:[^()]|\([^()]*\))*\)", "", a)
    return re.sub(r"\s{2,}", " ", t).strip()


def split_sides(a):
    """[(side as printed, side without its trailing code, [codes])]; "dofot(T F)" -> codes ["T", "F"]."""
    out = []
    for p in a.split("="):
        p = p.strip()
        if not p:
            continue
        m = _CODE.search(p)
        if m:
            out.append((p, p[:m.start()].strip(), re.split(r"[\s,]+", m.group(1).strip())))
        else:
            out.append((p, p, []))
    return out


# Negation (maintainer, 2026-12-16: "if a gloss has 不 or 沒 and the other does not, they almost certainly do
# NOT match"; "we should include 別"; 別 counts only outside words like 別人, 特別, 告別, 區別; English "not" or
# "n't"; for the negation test only, 不/沒/別 inside brackets is ignored).
_NEG_ZH = re.compile(r"[不沒没別别]")
_BIE_WORDS = re.compile(r"別人|別的|別處|別名|別號|別稱|別家|別墅|別緻|特別|告別|道別|送別|惜別|永別|訣別|拜別|臨別|辭別|"
                        r"話別|餞別|離別|區別|差別|分別|個別|性別|識別|辨別|鑑別|判別|類別|級別|派別|"
                        r"别人|别的|别处|特别|告别|区别|差别|分别|个别|离别|性别")
_BRACKETS = re.compile(r"[(（][^()（）]*[)）]")
_NEG_EN = re.compile(r"\bnot\b|n't\b", re.I)


def negated(gloss):
    """True when a gloss is negated: 不, 沒 or 別 (別 not in a word where it means other, special, farewell
    or distinguish), or English "not" / "...n't"; text in brackets is not looked at ("去（不）")."""
    g = _BRACKETS.sub("", gloss or "")
    return bool(_NEG_ZH.search(_BIE_WORDS.sub("", g)) or _NEG_EN.search(g))


def negation_differs(a, b):
    """Two glosses differ in negation: one is negated and the other is not (used to flag a merge for a
    double-check, never to prevent one)."""
    return negated(a) != negated(b)


def _ham(a, b):
    return sum(x != y for x, y in zip(a, b))


def spelling_variant(head, word):
    """The maintainer's rule for when an equivalent is a spelling of the headword (2026-12-16 page round 15,
    pol028-spell note: "addition or subtractions of glottal stops ...; lengthening of a vowel (e.g.,
    a->aa); mutation of up to two letters but no more than 1/3 of letters; addition of one letter and
    mutation of at most 1 letter"). Compared in lower case without a final . ! ?; each clause on its
    own. Returns the clause that applies, or None."""
    a, b = (re.sub(r"[.!?。，,]+$", "", w.strip().lower()) for w in (head, word))
    if a == b:
        return None
    if a.replace("'", "") == b.replace("'", ""):
        return "glottal stop added or removed"
    collapse = lambda w: re.sub(r"([aeiou])\1+", r"\1", w)
    if collapse(a) == collapse(b):
        return "vowel lengthened"
    if len(a) == len(b):
        d = _ham(a, b)
        return f"{d} letter(s) changed" if d <= 2 and d <= len(a) / 3 else None
    lo, hi = sorted((a, b), key=len)
    if len(hi) - len(lo) == 1:
        cut = [hi[:k] + hi[k + 1:] for k in range(len(hi))]
        if lo in cut:
            return "one letter added"
        if any(_ham(c, lo) <= 1 for c in cut):
            return "one letter added, one changed"
    return None


_NEG_AT = re.compile(r"沒有|没有|[不沒没別别]")


def _neg_phrases(gloss):
    """The phrases a gloss negates: for each 不/沒(有)/別 (not 別 in 別人, 特別 ...), the first word of the
    Chinese after it ("不說話" -> 說話, "不好" -> 好); in English, the word after "not" / "n't"."""
    import jieba
    g = _BIE_WORDS.sub(lambda m: "＿" * len(m.group(0)), _BRACKETS.sub("", gloss or ""))
    out = set()
    for m in _NEG_AT.finditer(g):
        run = re.match(r"[\u3400-\u9fff]+", g[m.end():])
        if run:
            first = next(iter(jieba.cut(run.group(0))), "")
            if first and not _NEG_AT.match(first):
                out.add(first)
    out |= {w.lower() for w in re.findall(r"(?:\bnot|n't)\s+([A-Za-z]+)", g)}
    return out


def _has_plain(gloss, phrase):
    """phrase occurs in gloss, not right after 不/沒(有)/別 (Chinese) or "not"/"n't" (English)"""
    g = _BRACKETS.sub("", gloss or "")
    if re.fullmatch(r"[A-Za-z]+", phrase):
        return any(not re.search(r"(?:\bnot|n't)\s+$", g[:m.start()]) for m in re.finditer(rf"\b{phrase}\b", g, re.I))
    return any(not _NEG_AT.search(g[max(0, m.start() - 2):m.start()][-2:]) or _BIE_WORDS.search(g[max(0, m.start() - 2):m.start() + len(phrase)])
               for m in re.finditer(re.escape(phrase), g))


def negation_pair(a, b):
    """The round-15 test (2026-12-16 page round 15, negation note: "we are looking for pairs of "X" and
    "neg X". So 說話 VS 不說話. Basically, if a phrase appears in both glosses but is negated in one, that
    is what is flagged."): the phrase X negated in one gloss and present, not negated, in the other.
    Returns X, or None."""
    for x_, y_ in ((a, b), (b, a)):
        for ph in sorted(_neg_phrases(x_) - _neg_phrases(y_)):
            if _has_plain(y_, ph):
                return ph
    return None


_RUN = re.compile(r"[A-Za-z'^][A-Za-z'^:!?,.\-=＝ ()~0-9]*")


_OPENQ = "‘“「＂\""
_CLOSEQ = "’”」＂\""


def _balanced(x):
    return (x.count("＂") + x.count('"')) % 2 == 0 and x.count("‘") == x.count("’") \
        and x.count("“") == x.count("”") and x.count("「") == x.count("」")


def cut_definition(t):
    """A definition with Amis text inside, cut the way the 2026-12-16 page round 16 showed it (defs-* cards):
    the Chinese before the first Amis stretch stays the definition; each Amis stretch with the Chinese after
    it is one (amis, chinese) line. Round-16 defs-phrase note: "the 1930 is part of the Chinese translation.
    Notice the sentence punctuation!": numbers at the end of a stretch go with the Chinese after it, and the
    full-width ！ or ？ right after a stretch ends the Amis sentence. Returns (head, [(amis, chinese)]) or None."""
    t = t or ""
    runs = [m for m in _RUN.finditer(t) if re.search(r"[A-Za-z]{2,}", m.group())]
    if not runs:
        return None
    spans = []
    for m in runs:
        s, e = m.start(), m.end()
        while e > s and (t[e - 1].isdigit() or t[e - 1] == " "):
            e -= 1
        if e < len(t) and t[e] in "！？":
            e += 1
        # quotation marks go with the Amis they enclose (round 17: the round-16 cut left 「’’＂他一發令…」
        # and a line whose translation was 「＂」): an opening mark right before the stretch is part of it,
        # an unclosed stretch takes the closing mark after it, and a closed quotation followed only by
        # spaces and more Amis ("＂Panokayen ko sera niyam＂ sanay a longoc …") continues the stretch
        s0, e0 = s, e
        while s > 0 and t[s - 1] in _OPENQ:
            s -= 1
        if spans and spans[-1][2] and not t[spans[-1][1]:s].strip():
            s = spans.pop()[0]
        while e < len(t) and t[e] in _CLOSEQ and not _balanced(t[s:e]):
            e += 1
        if not _balanced(t[s:e]):           # a quotation the book never closes (ho): as before
            s, e = s0, e0
        spans.append((s, e, t[s] in _OPENQ and _balanced(t[s:e])))
    spans = [(s, e) for s, e, _ in spans]
    pairs = []
    for k, (s, e) in enumerate(spans):
        end = spans[k + 1][0] if k + 1 < len(spans) else len(t)
        pairs.append((_unquote(t[s:e].strip()), t[e:end].strip()))
    return t[:spans[0][0]].strip(), pairs


def _unquote(a):
    """quotation marks around a whole Amis sentence say nothing about it: "＂O sakinalefoh … mako.＂" ->
    "O sakinalefoh … mako." (a quotation inside it, "＂Panokayen ko sera niyam＂ sanay …", stays)"""
    for o, c in (("‘‘", "’’"), ("＂", "＂"), ("“", "”"), ("「", "」"), ('"', '"'), ("‘", "’")):
        if len(a) > 2 * len(o) and a.startswith(o) and a.endswith(c) and _balanced(a[len(o):-len(c)]) \
                and o not in a[len(o):-len(c)] and c not in a[len(o):-len(c)]:
            return a[len(o):-len(c)].strip()
    return a


_CIRCLED = re.compile(r"[㊀-㊉]")


def readings(zh):
    """'㊀正在起來。㊁站者，站起來的人。' -> ['正在起來。', '站者，站起來的人。'] (round 16, defs-phrase note: "Handle
    the ㊀s correctly!"): a Chinese text numbered ㊀ ㊁ … from its start is several readings; anything else is one."""
    zh = (zh or "").strip()
    if not zh.startswith("㊀"):
        return [zh]
    return [p.strip() for p in _CIRCLED.split(zh) if p.strip()]
