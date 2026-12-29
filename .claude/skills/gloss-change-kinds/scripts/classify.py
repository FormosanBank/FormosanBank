"""Classify every change between a source gloss and the published standard gloss into kinds.

Kinds and their order were settled by the maintainer in 2026-12 (results page rounds 1-4; decision log in the
skill's README). Input: <variants>/<corpus>.json.gz from build_variants.py. A rewrite = one gloss piece changed
by one step, on one unit gloss (an M gloss, or the W gloss of a word with no M), in one gloss language.
Steps: 0 original-tier repairs (from --original-tier TSVs); 1 conversion table + format rules (original -> mech);
2 judgment rules (mech -> full); 3 post-tool corrections (full -> published). A correction that undoes a rule
(published == mech, full differs) cancels both and is not counted.

First match wins:
 typo            C1 slip rows; C2a/C2b rare-for-the-item tests; C3 code left out; C4 recorded corrections/rulings;
                 C5 original-tier repairs in born-digital corpora that change the gloss (moves/re-cuts excluded)
 reanalysis      ruled list (NTU Bunun 狀態->DUR; Kanakanavu REC/重現/再現->MULT; Kavalan LF/處焦/處所焦點->PV)
 elaboration     a piece added (not POSS on a my / our word: card 4, 2026-12-13, "One standardization")
 standardization pronoun translation words; F->V (AF->AV, PF->PV ...); a Chinese label -> a Latin code unless
                 the Chinese labels themselves collapse (next line); self-gloss -> code; whole-gloss; format
 collapsing      OV rule (2+ categories -> OV); morpheme test < 50% (>=5 occurrences); the converted label is
                 no longer used and the source writes the code itself 5+ times; HPS of/by -> GEN.
                 Chinese labels: only the OV rule and the morpheme test among Chinese labels.
 splitting       a context rule replacing a label the source uses for the item
 unplaced        a context rule on a label rare for the item that fails the typo tests
K4 / ZH environment variables select the comparison readings shown to the maintainer (A-D, lit); the defaults
(E, test) are the ruled ones. Do not change the defaults without a ruling.
"""
import os, sys, re, gzip, json, csv, glob, os, collections, difflib, pathlib

import argparse
_ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
_ap.add_argument('--fb', type=pathlib.Path, required=True, help='FormosanBank checkout the variants were built from')
_ap.add_argument('--variants', type=pathlib.Path, required=True, help='folder of <corpus>.json.gz from build_variants.py')
_ap.add_argument('--out', type=pathlib.Path, required=True, help='output folder (rewrites.tsv, notes.json, orig_skipped.json)')
_ap.add_argument('--original-tier', type=pathlib.Path, default=None, help='folder of <Corpus>.tsv original-tier repair lists')
_a = _ap.parse_args()
RUN = _a.variants; OUT = _a.out; ORIG = _a.original_tier
K4 = os.environ.get("K4", "E")
ZH = os.environ.get("ZH", "test")  # maintainer 2026-12-13 (round 4): "Same tests as English"; lit = any 2+ Chinese labels -> one code
# E = the maintainer's ruling on results-page round 2, card 1 (2026-12-12): "D, with the following changes
# 1. Anything that would meet the criteria for a typo is a typo, 1. Replacing an "F" with a "V" is always
# standardization. 2. Replacing Chinese with a latin gloss code is standardization UNLESS it meets the criteria
# for being a typo". Typo tests already run first. Ruled reanalysis (round 1 card 7, reaffirmed on card k1) is
# applied before these, as a specific ruling.
CJK = re.compile(r'[\u3400-\u9fff\uf900-\ufaff]')
def f_to_v(s, t): return len(s) >= 2 and s.endswith('F') and t == s[:-1] + 'V'
def zh_to_latin(s, t): return bool(CJK.search(s)) and bool(t) and not CJK.search(t)
FB = _a.fb.resolve()
SPLIT = re.compile(r"[.\-=<>\s()/（）~]+")
MECHS = ['context', 'add_voice', 'twin_voice', 'whole_gloss']
pl = lambda s: [a for a in SPLIT.split(s or '') if a]
ps = lambda s: set(pl(s))

SLIP_ROWS = {"CaU", "NMLLZ", "NMA", "NMLZㄇㄩ", "名物話", "FUF", "FU", "RLZ", "ORR", "IRRS", "STAV",
             "煮格", "謝格", "SGyg格", "數格", "主性格", "F主格", "SG主格", "格"}
REANALYSIS = {('bnn', '狀態', 'DUR'), ('xnb', 'REC', 'MULT'), ('xnb', '重現', 'MULT'), ('xnb', '再現', 'MULT'),
              ('ckv', 'LF', 'PV'), ('ckv', '處焦', 'PV'), ('ckv', '處所焦點', 'PV')}
POSS_WORDS = {'my', 'our'}  # card 4 (2026-12-13): my / our -> ...POSS counts once, as standardization
PRONOUN_STD = [{'he', 'she'}, {'他', '她'}, {'I', 'me', 'i'}, {'they', 'them'}, {'we', 'us'}]
OV_CAT = {}
for cat, labs in {'instrument': 'IF IV IS 工焦 工具焦 工具焦點 公教', 'beneficiary': 'BF BV 予焦 與焦 受惠焦 受惠焦點',
                  'referential': 'RF 指焦 參焦 參考焦 參考焦點', 'cause': '原因焦點'}.items():
    for l in labs.split(): OV_CAT[l] = cat
TYPO_CARDS = {'ge-typos', 'ge-typo-0'}


def lev(a, b):
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def ops(a, b):
    """Piece-level rewrites from text a to text b: list of (from, to, pos_in_a).
    Multiset diff: same pieces (any order) = one format rewrite; otherwise removed and added pieces
    are paired in order of appearance, leftovers are insertions (from '') or deletions (to '')."""
    pa, pb = pl(a), pl(b)
    if collections.Counter(pa) == collections.Counter(pb):
        return [('[format]', '[format]', None)] if (a or '') != (b or '') else []
    tmp = collections.Counter(pb); rem = []
    for i, p in enumerate(pa):
        if tmp[p] > 0: tmp[p] -= 1
        else: rem.append((p, i))
    tmp = collections.Counter(pa); add = []
    for p in pb:
        if tmp[p] > 0: tmp[p] -= 1
        else: add.append(p)
    out = []
    for k in range(max(len(rem), len(add))):
        s, i = rem[k] if k < len(rem) else ('', None)
        out.append((s, add[k] if k < len(add) else '', i))
    return out


def load_convs(corpus):
    """(source pieces, target pieces) from the table rows, language overrides and ATOMS rules."""
    out = set(); d = FB / 'Glossing/ConversionTables'
    if (d / f'{corpus}.tsv').exists():
        for r in csv.DictReader(open(d / f'{corpus}.tsv', encoding='utf-8'), delimiter='\t'):
            src = tuple(pl(r['source_code']))
            if r['standard']: out.add((src, tuple(pl(r['standard']))))
            for m in re.finditer(r'\S+→([^\s"]+)', r.get('language_overrides') or ''):
                out.add((src, tuple(pl(m.group(1)))))
    if (d / f'{corpus}.rules.tsv').exists():
        for line in open(d / f'{corpus}.rules.tsv', encoding='utf-8'):
            c = line.rstrip('\n').split('\t')
            if len(c) > 1 and c[1].startswith('ATOMS→'):
                out.add((tuple(pl(c[0])), tuple(pl(c[1].split('→', 1)[1]))))
    return sorted((x for x in out if x[0]), key=lambda x: (-len(x[0]), -len(x[1])))


def ops_grouped(a, b, convs):
    """Like ops(), but a table row or ATOMS rule whose source pieces were all removed and whose standard
    pieces were all added counts as one rewrite (source -> standard)."""
    base = ops(a, b)
    if not base or base[0][0] == '[format]': return base
    rem = [(s, i) for s, t, i in base if s]; add = collections.Counter(t for s, t, i in base if t)
    out = []
    for src, tgt in convs:
        while True:
            names = [x for x, _ in rem]
            if not all(names.count(p) >= list(src).count(p) for p in src): break
            if not all(add[p] >= list(tgt).count(p) for p in tgt): break
            idx = None
            for p in src:
                k = names.index(p); idx = rem[k][1] if idx is None else idx; rem.pop(k); names.pop(k)
            for p in tgt: add[p] -= 1
            out.append(('.'.join(src), '.'.join(tgt), idx))
    rest = [t for t in add.elements()]
    for k in range(max(len(rem), len(rest))):
        s_, i = rem[k] if k < len(rem) else ('', None)
        out.append((s_, rest[k] if k < len(rest) else '', i))
    return out


# post-tool correction records
fixes = {}
for r in csv.DictReader(open(FB / 'Corpora/NTUFormosanCorpus/CodeAndDocs/gloss_fixes.tsv'), delimiter='\t'):
    mm = re.search(r'card ([\w-]+)', r['basis'])
    fixes[('NTUFormosanCorpus', r['file'], r['element'], r['language'])] = mm.group(1) if mm else r['basis'][:40]
BLUST_EL = set(re.findall(r'\("(blust-text-[\w-]+)"', (FB / 'Corpora/Blust-Thao-Dictionary/CodeAndDocs/correct_text_glosses.py').read_text()))

OUT.mkdir(parents=True, exist_ok=True)
rows = []; cancelled = collections.Counter(); notes = collections.Counter()
for path in sorted(RUN.glob('*.json.gz')):
    corpus = path.name[:-8]; start = len(rows)
    U = json.load(gzip.open(path, 'rt', encoding='utf-8'))
    unpub = sum(u['published'] is None for u in U)
    if unpub: notes[(corpus, 'units the build does not standardize (no published standard gloss)')] = unpub
    U = [u for u in U if u['published'] is not None]
    for u in U:
        if corpus == 'Blust-Thao-Dictionary' and 'examples' not in u['key'][0]:
            # build applies the tool to the examples file only; texts get correct_text_glosses.py alone
            for v in ['mech', 'full'] + [f'no_{m}' for m in MECHS]: u[v] = u['original']
        for v in ['mech', 'full', 'published'] + [f'no_{m}' for m in MECHS]:
            if u.get(v) is None: u[v] = u['original'] if v == 'mech' else u['mech'] if v == 'full' else u['full'] if v == 'published' else u['full']
    # indexes per item (corpus, lang, glang, core); ver variants left out of indexes
    raw_ix = collections.defaultdict(collections.Counter); mech_ix = collections.defaultdict(collections.Counter)
    n_ix = collections.Counter(); by_el = {}
    pair = collections.defaultdict(collections.Counter); lab_n = collections.defaultdict(collections.Counter)
    for u in U:
        f, el, gl, ver = u['key']; by_el[(f, el, gl, ver)] = u
        if ver: continue
        it = (u['lang'], gl, u['core'])
        n_ix[it] += 1
        for p in ps(u['original']): raw_ix[it][p] += 1
        for p in ps(u['mech']): mech_ix[it][p] += 1
    for u in U:                      # twin pairs: same element, other gloss language, same piece count
        f, el, gl, ver = u['key']
        if ver or gl != 'eng': continue
        tw = by_el.get((f, el, 'zho', ''))
        if not tw: continue
        a, b = pl(u['original']), pl(tw['original'])
        if len(a) != len(b): continue
        for x, y in zip(a, b):
            pair[u['lang']][(x, y)] += 1; lab_n[(u['lang'], 'eng')][x] += 1; lab_n[(u['lang'], 'zho')][y] += 1

    # step-1 relabel groups: (lang, glang, target) -> {source label: occurrences, set of item cores}
    convs = load_convs(corpus); step1 = {}
    for u in U: step1[tuple(u['key'])] = ops_grouped(u['original'], u['mech'], convs)
    grp = collections.defaultdict(lambda: collections.defaultdict(collections.Counter))
    for u in U:
        if u['key'][3]: continue
        for s, t, pos in step1[tuple(u['key'])]:
            if s and t and s != '[format]' and len(pl(s)) == 1:
                grp[(u['lang'], u['key'][2], t)][s][u['core']] += 1

    rawlab = collections.defaultdict(lambda: collections.defaultdict(collections.Counter))
    keptlab = collections.defaultdict(lambda: collections.defaultdict(collections.Counter))
    for u in U:
        if u['key'][3]: continue
        kept = ps(u['mech'])
        for p in ps(u['original']):
            rawlab[(u['lang'], u['key'][2])][p][u['core']] += 1
            if p in kept and p.lower() != u['core']: keptlab[(u['lang'], u['key'][2])][p][u['core']] += 1

    # published standard-tier pieces per (language, gloss language): is a source label still used after conversion?
    pubn = collections.defaultdict(collections.Counter)
    for u in U:
        if u['key'][3]: continue
        for p in ps(u['published']): pubn[(u['lang'], u['key'][2])][p] += 1

    def morpheme_test(lang, gl, s, t, with_target=True):
        """Labels merged into t: the converted source labels plus t itself if the source writes it.
        For the label s: share of its occurrences on morphemes the group's most frequent label also glosses
        (if s is the most frequent, the lowest such share among the others). None if <2 labels or <5 occurrences."""
        R = dict(rawlab[(lang, gl)])
        mem = {x for x in grp[(lang, gl, t)] if len(pl(x)) == 1}
        K = keptlab[(lang, gl)]
        if with_target and len(pl(t)) == 1 and K.get(t): mem.add(t); R[t] = K[t]   # target counted only where the source's own t stays t
        mem = [x for x in mem if sum(R[x].values()) > 0]
        if len(mem) < 2 or s not in mem: return None
        main = max(mem, key=lambda x: sum(R[x].values()))
        def share(o):
            tot = sum(R[o].values())
            return None if tot < 5 else sum(n for c, n in R[o].items() if c in R[main]) / tot
        if s != main: return share(s)
        r = [share(o) for o in mem if o != main]; r = [x for x in r if x is not None]
        return min(r) if r else None

    def ov_collapse(lang, gl):
        cats = {OV_CAT.get(s, s) for s in grp[(lang, gl, 'OV')]}
        return len(cats) >= 2

    def typo_tests(u, s_orig, s_cmp, t, step, ix_for_printed):
        """C2a/C2b for a substitution s->t on one occurrence. Returns a reason string with the numbers, or None.
        Item = (lang, gloss language, morpheme form); n = the item's other occurrences.
        printed rare: s on <=10% of n (n>=5); new: t on >30% of n (mech values).
        C2a (twin exists): s paired with the twin's label on <5% of the union of their occurrences, t in twin's published.
        C2b (no twin): s and t differ only in case, or Levenshtein <= max length - 2."""
        f, el, gl, ver = u['key']; it = (u['lang'], gl, u['core'])
        own = ps(u['original'] if ix_for_printed is raw_ix else u['mech'])
        n = n_ix[it] - (0 if ver else 1)
        if n < 5: return None
        k_pr = ix_for_printed[it][s_cmp] - (0 if ver else (1 if s_cmp in own else 0))
        if k_pr / n > 0.10: return None
        k_new = mech_ix[it][t] - (1 if t in ps(u['mech']) and not ver else 0)
        if k_new / n <= 0.30: return None
        nums = f'printed {k_pr}/{n}, new {k_new}/{n}'
        tw = by_el.get((f, el, 'zho' if gl == 'eng' else 'eng', ver))
        if tw is not None and tw['original']:
            a, b = pl(u['original']), pl(tw['original'])
            if s_orig in a and len(a) == len(b):
                tlab = b[a.index(s_orig)]
                x, y = (s_orig, tlab) if gl == 'eng' else (tlab, s_orig)
                inter = pair[u['lang']][(x, y)]
                union = lab_n[(u['lang'], 'eng')][x] + lab_n[(u['lang'], 'zho')][y] - inter
                if union and inter / union < 0.05 and t in ps(tw['published']):
                    return f'C2a {nums}, pair {s_orig}/{tlab} {inter}/{union}'
            return None
        if s_orig.lower() == t.lower() or lev(s_orig, t) <= max(len(s_orig), len(t)) - 2:
            return f'C2b {nums}'
        return None

    def left_out(u, t):
        it = (u['lang'], u['key'][2], u['core']); n = n_ix[it] - (0 if u['key'][3] else 1)
        if n < 5: return False
        return (mech_ix[it][t]) / n >= 0.90

    def emit(u, step, s, t, kind, reason, mech=''):
        f, el, gl, ver = u['key']
        rows.append(dict(corpus=corpus, lang=u['lang'], glang=gl, ver=ver, file=f, element=el, sentence=u['sid'],
                         form=u['form'], step=step, mechanism=mech, frm=s, to=t, kind=kind, reason=reason,
                         original=u['original'], published=u['published']))

    for u in U:
        f, el, gl, ver = u['key']; L = u['lang']
        # ---- step 1: table + format
        for s, t, pos in step1[tuple(u['key'])]:
            if s == '[format]':
                emit(u, 1, '', '', 'standardization', 'format only (separators, brackets, parentheses)'); continue
            if s and t and s in SLIP_ROWS and not (s == 'AF' and L != 'dru'):
                emit(u, 1, s, t, 'typo', 'C1 slip in writing a label (reviewed row)'); continue
            if s == 'AF' and t == 'ACT' and L == 'dru':
                emit(u, 1, s, t, 'typo', 'C1 slip (Rukai AF, table note "slips for ACT")'); continue
            if s and t and len(pl(s)) == 1 and len(pl(t)) == 1:
                c2 = typo_tests(u, s, s, t, 1, raw_ix)
                if c2: emit(u, 1, s, t, 'typo', c2); continue
            if corpus == 'NTUFormosanCorpus' and (L, s, t) in REANALYSIS:
                emit(u, 1, s, t, 'reanalysis', 'ruled reanalysis (round 1 card 7)'); continue
            if not s:
                emit(u, 1, s, t, 'elaboration', 'piece added by the table step'); continue
            if not t:
                emit(u, 1, s, t, 'standardization', 'piece removed or moved by a format rule'); continue
            if any({s} <= P for P in PRONOUN_STD):
                emit(u, 1, s, t, 'standardization', 'pronoun translation word (round 2 cards 7, 8)'); continue
            if K4 == 'E' and f_to_v(s, t):
                emit(u, 1, s, t, 'standardization', 'F replaced by V (ruling 2026-12-12)'); continue
            if K4 == 'E' and zh_to_latin(s, t):
                if ZH == 'test':
                    if t == 'OV' and s in OV_CAT and ov_collapse(L, gl):
                        emit(u, 1, s, t, 'collapsing', 'Chinese labels: OV rule, 2+ categories -> OV'); continue
                    mz = morpheme_test(L, gl, s, t, with_target=False) if len(pl(s)) == 1 else None
                    if mz is not None and mz < 0.5:
                        emit(u, 1, s, t, 'collapsing', f'Chinese labels: morpheme test {mz:.0%} on shared morphemes'); continue
                emit(u, 1, s, t, 'standardization', 'Chinese label replaced by a Latin code (ruling 2026-12-12)'); continue
            if t == 'OV' and s in OV_CAT:
                if ov_collapse(L, gl): emit(u, 1, s, t, 'collapsing', 'OV rule: 2+ categories -> OV in this language')
                else: emit(u, 1, s, t, 'standardization', 'OV rule: one category after merging spelling variants')
                continue
            mt = morpheme_test(L, gl, s, t) if len(pl(s)) == 1 else None
            # K4 = how card 4 is read: E (default) = his ruling; A-D = the readings shown on round-2 card 1
            gone = len(pl(s)) == 1 and pubn[(L, gl)][s] == 0; kt = sum(keptlab[(L, gl)][t].values()) if len(pl(t)) == 1 else 0
            if K4 == 'B' and mt is not None and mt < 0.5 and not gone:
                emit(u, 1, s, t, 'standardization', f'morpheme test {mt:.0%}, but {s} is still used after conversion'); continue
            if K4 in ('C', 'D', 'E') and gone and kt >= (1 if K4 == 'C' else 5) and not (mt is not None and mt < 0.5):
                emit(u, 1, s, t, 'collapsing', f'{s} no longer used; the source also writes {t} x{kt}'); continue
            if mt is not None and mt < 0.5:
                emit(u, 1, s, t, 'collapsing', f'morpheme test {mt:.0%} on shared morphemes'); continue
            if corpus == 'Kavalan-Chang-Reference-Grammar' and s == 'LF' and t == 'PV':
                emit(u, 1, s, t, 'standardization', 'your round-1 note: Kavalan-Chang LF->PV is "just standardization"'); continue
            emit(u, 1, s, t, 'standardization', 'batch relabel' + (f' (morpheme test {mt:.0%})' if mt is not None else ''))
        # ---- steps 2 and 3
        if u['published'] == u['mech'] and u['full'] != u['mech']:
            cancelled[corpus] += 1; continue
        mechs = [m for m in MECHS if u[f'no_{m}'] != u['full']]
        po = pl(u['original']); back = {t: s for s, t, _ in step1[tuple(u['key'])] if s and t and s != '[format]' and len(pl(t)) == 1}
        for s, t, pos in ops(u['mech'], u['full']):
            m = '+'.join(mechs) or 'unattributed'
            s_orig = s if s in po else back.get(s, s)
            if s == '[format]':
                emit(u, 2, '', '', 'standardization', 'format only', m); continue
            if corpus == 'NTUFormosanCorpus' and L == 'tsu' and s_orig == '主焦' and t == 'NOM' and u['core'] == "'o":
                emit(u, 2, s, t, 'typo', "C4 recorded: Tsou 'o rule (\"These are errors in NTU, almost certainly.\")", m); continue
            if corpus == 'NTUFormosanCorpus' and L == 'bnn' and t == 'OBL' and (s in ('ACC', '受格') or s_orig in ('ACC', '受格')):
                emit(u, 2, s, t, 'typo', 'C4 ruled: "Typo. We\'re assuming that ACC doesn\'t really exist in Bunun."', m); continue
            if not s and t == 'POSS' and POSS_WORDS & set(po):
                # maintainer 2026-12-13, open-questions page card 4, chose "One standardization" for
                # "my / our -> ...POSS": the word already says possessive, so POSS is not an added piece.
                # The my -> 1SG (our -> 1PL) row is the one standardization; no elaboration row.
                continue
            if not s:
                if left_out(u, t): emit(u, 2, s, t, 'typo', 'C3 left out (>=90% of the item\'s other occurrences carry it)', m)
                else: emit(u, 2, s, t, 'elaboration', 'code added', m)
                continue
            if not t:
                emit(u, 2, s, t, 'standardization', 'piece removed by a rule', m); continue
            if len(pl(s)) == 1 and len(pl(t)) == 1 and len(pl(s_orig)) == 1:
                c2 = typo_tests(u, s_orig, s, t, 2, mech_ix)
                if c2: emit(u, 2, s, t, 'typo', c2, m); continue
            if K4 == 'E' and f_to_v(s, t):
                emit(u, 2, s, t, 'standardization', 'F replaced by V (ruling 2026-12-12)', m); continue
            if K4 == 'E' and zh_to_latin(s, t):
                emit(u, 2, s, t, 'standardization', 'Chinese label replaced by a Latin code (ruling 2026-12-12)', m); continue
            core = u['core']
            if s.lower() == core or s.lower().strip('<>') == core or 'twin_voice' in mechs:
                emit(u, 2, s, t, 'standardization', 'self-gloss replaced by its code (round 3)', m); continue
            if 'whole_gloss' in mechs:
                emit(u, 2, s, t, 'standardization', 'whole-gloss rule', m); continue
            if corpus == 'HundredPaiwanStories' and s in ('of', 'by') and t == 'GEN':
                emit(u, 2, s, t, 'collapsing', 'HPS of/by -> GEN (round 2 card 6)', m); continue
            it = (L, gl, u['core']); n = n_ix[it] - (0 if ver else 1); k = mech_ix[it][s] - (0 if ver else 1)
            if n >= 5 and k / n <= 0.10:
                emit(u, 2, s, t, 'unplaced', f'context rule on a label rare for the item ({k}/{n}) that fails the typo tests', m); continue
            emit(u, 2, s, t, 'splitting', f'context rule on a label the source uses for the item ({k}/{n})', m)
        card = fixes.get((corpus, f, el, gl), '')
        st3 = ops(u['full'], u['published'])
        if corpus == 'Blust-Thao-Dictionary' and u['full'] != u['published']:
            st3 = [(u['full'], u['published'], None)]          # one recorded correction = one rewrite
        for s, t, pos in st3:
            if corpus == 'Blust-Thao-Dictionary':
                emit(u, 3, s, t, 'typo', 'C4 recorded: Blust correct_text_glosses.py', 'correction'); continue
            if card in TYPO_CARDS:
                emit(u, 3, s, t, 'typo', f'C4 recorded: gloss_fixes {card}', 'correction'); continue
            if card == 'ge-bunun-two-2':
                emit(u, 3, s, t, 'typo', 'C4 recorded: gloss_fixes ge-bunun-two-2 (source wrote two morphemes\' glosses in one cell)', 'correction'); continue
            if s == '[format]':
                emit(u, 3, '', '', 'standardization', f'correction, format only: gloss_fixes {card}', 'correction'); continue
            if s and t and len(pl(s)) == 1 and len(pl(t)) == 1:
                c2 = typo_tests(u, s if s in po else back.get(s, s), s, t, 3, mech_ix)
                if c2: emit(u, 3, s, t, 'typo', c2 + f' (gloss_fixes {card})', 'correction'); continue
            emit(u, 3, s, t, 'standardization', f'correction not recorded as an error: gloss_fixes {card or "?"}', 'correction')
    # ZH=lit: comparison reading only, NOT the ruled one. Round 3 card zhtwin chose "Chinese counts as collapsing when
    # two or more Chinese labels become one code"; round 4 card zhread then asked how to read that and the maintainer
    # chose "Same tests as English" (2026-12-13), which is ZH=test above. This block is kept to reproduce the
    # literal reading shown on the round-4 card.
    # Members = Chinese source labels with at least one non-typo step-1/2 rewrite to the code, per language and gloss
    # language; typo rows stay typo and a label whose rewrites are all typos is not a member.
    if K4 == 'E' and ZH == 'lit':
        ZR = 'Chinese label replaced by a Latin code (ruling 2026-12-12)'
        mem = collections.defaultdict(set)
        for r in rows[start:]:
            if r['step'] in (1, 2) and r['kind'] != 'typo' and CJK.search(r['frm'] or '') and r['to'] and not CJK.search(r['to']):
                mem[(r['lang'], r['glang'], r['to'])].add(r['frm'])
        for r in rows[start:]:
            if r['reason'] == ZR:
                m_ = mem[(r['lang'], r['glang'], r['to'])]
                if len(m_) >= 2:
                    r['kind'] = 'collapsing'
                    r['reason'] = f'{len(m_)} Chinese labels become {r["to"]}: ' + ', '.join(sorted(m_)[:6]) + (' …' if len(m_) > 6 else '') + ' (literal reading, not ruled)'
    # gloss_fixes rows on morphemes that had no gloss at all (not units)
    if corpus == 'NTUFormosanCorpus':
        have = {(k[0], k[1], k[2]) for k in by_el}
        for r in csv.DictReader(open(FB / 'Corpora/NTUFormosanCorpus/CodeAndDocs/gloss_fixes.tsv', encoding='utf-8'), delimiter='\t'):
            if re.search(r'M\d+$', r['element']) and (r['file'], r['element'], r['language']) not in have and not r['find']:
                cd = re.search(r'card ([\w-]+)', r['basis']); cd = cd.group(1) if cd else ''
                rows.append(dict(corpus=corpus, lang='bnn' if 'Bunun' in r['file'] else '', glang=r['language'], ver='', file=r['file'],
                                 element=r['element'], sentence='', form='', step=3, mechanism='correction', frm='', to=r['replace'],
                                 kind='typo', reason=f'C4 recorded: gloss_fixes {cd} (gloss moved from the neighbouring cell; morpheme had none)',
                                 original='', published=r['replace']))

# ---- step 0: original-tier changes (agent TSVs: <Corpus>.tsv and <Corpus>.placeholders.tsv)
NOTATION = [('X-placeholder', 'XX/xx/x written X'), ('unan marker deleted', 'unan marker removed'),
            ('(unctn) moved to notes', '(unctn) moved to a notes attribute'), ('[Leipzig dots]', 'dots for hyphens'),
            ('strip_uncertain', '? uncertainty mark moved to a notes attribute'),
            ('? attached to a word = uncertainty', '? uncertainty mark removed'),
            ('uncertain_glosses.tsv', '? uncertainty mark or note removed')]
# maintainer 2026-12-12: "The only edits to the original tier we should be counting, anyway, are ones that change the
# glosses. So for things born digital, we'll count ILCAA, Nowbucyang, Truku-Lowking, Naomi-Tsukida, Amis-Kavalan-Lin,
# Blust, NTU, RauDong, Wild-Lehmann, Yedda, HundredPaiwanStories, and Wakelin."
BORN_DIGITAL = {'ILCAA-Kanakanavu-Texts', 'Nowbucyang-Truku-Thesis', 'Truku-Lowking-Demonstratives',
                'Naomi-Tsukida-Correlative-Clauses-Seediq', 'Amis-Kavalan-Lin-Interrogative-Verbs', 'Blust-Thao-Dictionary',
                'NTUFormosanCorpus', 'RauDong', 'Wild-Lehmann-Kanakanavu', 'YeddaPalemeqBlog', 'HundredPaiwanStories', 'WakelinTexts'}
orig_skipped = collections.Counter()
ADDED = [('narration suffix glossed PAR', 'build glosses the narration suffix PAR'),
         ('INFERRED gloss', 'build infers a gloss for a blank source cell')]
FILLS = [('borrow_shift_blank_glosses.py automatic', 'blank source cell filled from other uses of the word'),
         ('same_english_rulings.tsv', 'blank source cell filled with the maintainer\'s chosen gloss')]
orig_rows = []
if ORIG and ORIG.exists():
    for p in sorted(x for x in ORIG.glob('*.tsv') if x.name.count('.') == 1 or x.name.endswith('.placeholders.tsv')):
        with open(p, encoding='utf-8') as h:
            head = h.readline().rstrip('\n').split('\t')
            recs = []
            for line in h:
                c = line.rstrip('\n').split('\t')
                if len(c) < len(head): c += [''] * (len(head) - len(c))
                recs.append(dict(zip(head, c)))
        # record-level before/after sets, for the per-row move test on NTU gloss_cell_decisions
        rk = lambda r: (r.get('corpus'), (re.match(r'(.*?#record\d+)', r.get('element_id', '')) or [None, None])[1], r.get('gloss_lang'))
        rb = collections.defaultdict(set); ra = collections.defaultdict(set)
        for r in recs:
            rb[rk(r)].add(r.get('before', '')); ra[rk(r)].add(r.get('after', ''))
        if True:
            for r in recs:
                if not r.get('corpus') or r['corpus'] not in {x.name[:-8] for x in RUN.glob('*.json.gz')} | {r['corpus']}: continue
                cat, ev, bf, af = r.get('category', ''), r.get('evidence', ''), r.get('before', ''), r.get('after', '')
                skip = None
                # maintainer 2026-12-12 (results page, card 2 note): "Moving a gloss doesn't count as a rewrite. That's an
                # alignment fix. We have to actually change the content of the gloss."
                is_move = (cat == 'resegmentation' or 'merged printings' in ev or 'gloss_shift_repairs.tsv' in ev
                           or 'p2_source_repairs.xml' in ev or '[gloss realignment' in ev
                           or ('gloss_cell_decisions.tsv' in ev and rk(r)[1] and
                               ((af and af in rb[rk(r)] and af != bf) or (not af and bf and bf in ra[rk(r)]))))
                # maintainer 2026-12-26: "Make sure the -/= rewrites are handled the way we normally handle typos and are
                # counted as such in our documentation on gloss standardization." A `-` / `=` corrected to the sign the
                # language's reference grammar writes (category `sign`) is a typo, one per gloss cell, although the
                # pieces of the gloss are the same.
                is_sign = cat == 'sign'   # 2026-12-26, card r9-typo-scanned: "Count the 3 glosses as typo corrections" (book corpora too)
                if is_sign:
                    pass
                elif is_move:
                    skip = 'alignment: a gloss moved to another cell or element, or words/morphemes re-cut'
                elif cat == 'placeholder':
                    skip = 'notation: ? or blank written <UNCLEAR/>'
                elif any(k in ev for k, _ in NOTATION):
                    skip = 'notation: ' + next(w for k, w in NOTATION if k in ev)
                elif bf and af and collections.Counter(pl(bf)) == collections.Counter(pl(af)):
                    skip = 'notation: same pieces, separators/brackets only'
                elif re.sub(r'\s', '', bf) == re.sub(r'\s', '', af):
                    skip = 'spacing only'
                elif r['corpus'] not in BORN_DIGITAL:
                    skip = 'changes the gloss, but the corpus is not on the born-digital list'
                if skip:
                    orig_skipped[(r['corpus'], skip)] += 1; continue
                if 'merged printings' in ev:
                    kind, why = 'unplaced', 'original tier: a dev build carried two printings of the example; published keeps one as printed'
                elif any(k in ev for k, _ in ADDED):
                    kind, why = 'elaboration', 'original tier: ' + next(w for k, w in ADDED if k in ev)
                elif cat == 'resegmentation':
                    kind, why = 'unplaced', 'original tier resegmentation (card 9 did not cover it)'
                elif is_sign:
                    kind, why = 'typo', 'C5 original tier: - or = corrected to the sign the reference grammar writes for the piece'
                elif any(k in ev for k, _ in FILLS):
                    kind, why = 'typo', 'C5 original tier: ' + next(w for k, w in FILLS if k in ev)
                else:
                    kind, why = 'typo', f'C5 original-tier {cat or "repair"}'
                orig_rows.append(r)
                rows.append(dict(corpus=r['corpus'], lang='', glang=r.get('gloss_lang', ''), ver='', file=r.get('file', ''),
                                 element=r.get('element_id', ''), sentence='', form='', step=0, mechanism=cat,
                                 frm=bf, to=af, kind=kind, reason=why, original=ev[:200], published=''))

fields = list(rows[0].keys())
with open(OUT / 'rewrites.tsv', 'w', newline='', encoding='utf-8') as h:
    w = csv.DictWriter(h, fieldnames=fields, delimiter='\t'); w.writeheader(); w.writerows(rows)
tab = collections.Counter((r['corpus'], r['kind']) for r in rows)
kinds = sorted({k for _, k in tab})
for k, v in sorted(notes.items()): print('NOTE', k, v)
for k, v in sorted(orig_skipped.items()): print('ORIG NOT COUNTED', k, v)
json.dump([[a, b, v] for (a, b), v in sorted(orig_skipped.items())], open(OUT / 'orig_skipped.json', 'w'), ensure_ascii=False)
json.dump({f'{a}|{b}': v for (a, b), v in notes.items()}, open(OUT / 'notes.json', 'w'), ensure_ascii=False)
print('rewrites', len(rows), 'cancelled rule+correction units', sum(cancelled.values()), dict(cancelled))
print('corpus'.ljust(40), *[k[:11].rjust(12) for k in kinds])
for c in sorted({c for c, _ in tab}):
    print(c.ljust(40), *[str(tab[(c, k)]).rjust(12) for k in kinds])
print('TOTAL'.ljust(40), *[str(sum(v for (c, kk), v in tab.items() if kk == k)).rjust(12) for k in kinds])
