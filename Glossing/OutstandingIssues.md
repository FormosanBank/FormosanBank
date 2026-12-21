# Outstanding issues

Open questions with no approved mapping. Each entry names the thing, the
reason it is open, and where the evidence lives. Resolved entries move to
the bottom with their ruling.

## Open

- **NTU Sakizaya 地點 "place, location" ×12: left undecided** (2026-12-20, label decisions page QtLJCaWnNaYTyvHGe6xU6k, round 3, card "Sakizaya: 地點": chose "Leave as written"; note: "Leave it as undecided and on the todo list."). All 12 Sakizaya morphemes glossed 地點 are in files with no English gloss on that morpheme, so there is no English twin to go by. The only other 地點 in any glossed corpus is one Kanakanavu morpheme in NTU, whose English twin is LOC.
- **NTU Kavalan and Atayal 非主焦 / NAF "non-actor focus": return to it** (2026-12-14, uncoded function glosses page 3jik3GFvB5YVdyPJzDv1LX, round 2, card k_naf: "Convert Kavalan and Atayal to NAF"; note: "But is "non-actor focus" legit for Kavalan and Atayal? Is this a special mood or something where the normal non-AV voices aren't clear? If we keep this conversion, add to the todos to return to it."). Converted: Kavalan suffix *-a* (32 morphemes) and Atayal *kasau*, *agan*, *san* (3). NAF was registered for Tsou's auxiliaries only. The Kavalan chapter of the 2024 Brill handbook (ch.49, PDF p.9) lists "the irrealis uv marker -a, the irrealis uv imperative -i" (*pukun-a-ka* 'beat-UV.IRR-1SG.GEN'): an irrealis form in which the non-actor voices are not told apart. Atayal: not checked (the Wenshui reference grammar is image-only).
- **NTU 致使 "causative": Bunun RES vs CAUS, to be reconsidered** (2026-12-14, uncoded function glosses page 3jik3GFvB5YVdyPJzDv1LX, card c6). Converted as the English twin has it: Bunun *sin-* → RES (twin RES 39 of 42), Kanakanavu (2) and Rukai (1) → CAUS. The Chinese label means causative while the Bunun English says resultative. Maintainer: "Add to glossing todos that this should be reconsidered."
- **NTU and RauDong glosses whose English–Chinese twins disagree** (2026-12-14, same page, card c10: "Leave all as they are"; note: "These get added to the todo doc. Lots of evidence of disagreements in the glosses."). In these 13 glosses, the other language's gloss of the same morpheme is a code in some uses and a word in others: 人 (945 uses; twin "person" 348, "people" 214, HUM 176), 可能 (301; "maybe" 167, POSS 36), 好 / good (453 / 445; each other 278, AV 98: Saisiyat and Seediq piece-order mix-ups), past (288; 以前 126, PST 116), finish (185; PFV 100, 結束 63), 一定 (155; NEC 70, "must" 56), look (244; 看 38, AV 25), 所有 (90; "all" 52, POSS 33), 地方 (48; "place" 22, LOC 14, PLACE 12), 屬於 (94; POSS 24), n (84, Seediq; PFV 42, n 28), 的 (25; DE 21). Language-level cases where the twin is that one code in 90% or more: Bunun past → PST 41/41 (*habas*, *mai*), Kanakanavu 屬於 → POSS 24/25 (*tamna*), Rukai 一定 → NEC 70/75 (*tara*), Rukai 的 → DE 21/22 (*de*). Per-language counts: claudeplans/uncoded-gloss-twins/.
- **NTU Seediq English P** (found 2026-12-14). NTU's English `P` is kept as Leipzig P ("patient"). For Rukai it means plural and now converts to PL (card c13: "Change to PL"). The Seediq uses (prefix *p-*, Chinese also `P`, e.g. `P-RED-come`, 8 morphemes) are not plural and are still published as `P`; what NTU means by them is not documented.
- **"become" affixes not attested in their own dialect's grammar** (2026-12-13). Maintainer: "Affixes, circumfixes, and infixes that are glossed as "become" can be standardized to COS. But we should avoid turning headwords into COS." and, on the become/min page TT1xCycUVVNyb7RRJy9mAg: "Are any of these attested as COS morphemes in the grammars? If so, convert those, not the others." Converted: Kanakanavu ara-, Sakizaya mala- (撒奇萊雅語語法概論 表3.1 mala- 變得), Truku k- (Brill handbook ch.56 ex. 14d, k(e)- 'to become; to be'), Bunun min (COS.AV), and Coastal Amis mala- (2026-12-14, card 3: "Convert Coastal mala-", on the Northern and Xiuguluan Amis grammars). Left as the source glosses them, no grammar of their dialect found that lists them as 'become': Amis (Coastal) malu- 5, Rukai (Wutai) a-/aru-/au-/u-/haw- 23, Kanakanavu ala-/ari-/araa/pita/a-/tu- 22 (tu- only in the 語法概論's example glosses), Sakizaya malu-/la- 5, Atayal (Wenshui) maga-/taga 3 (Huang 2000 Mayrinax grammar is image-only, not searched), Kavalan qaRu-/sa- 3, Seediq mugu- 1.
- **Case before person in two corpora** (found 2026-12-12 while switching One Hundred Paiwan Texts to person-number
  first). Most standard tiers write person-number before case (`1SG.GEN` and similar: about 29,900 genitive, 19,400
  nominative, 1,700 possessive). Two corpora keep their source's case-first order: Wild-Lehmann-Kanakanavu, 116 standard
  glosses (`POSS.3` 47, `POSS.1SG` 14, `mother-POSS.3` 10, `spouse-POSS.3` 9, `child-POSS.3` 6, `POSS.1:SG` 4, …), and
  NTUFormosanCorpus, 16 (`OBL.3PL` 8, `GEN.3SG` 8). Not ruled: whether to flip them too.
- **Rulings that depend on the other language's gloss go through per-gloss fixes** (maintainer 2026-12-21: "if we end
  up needing to look at the other language's gloss a lot, we should revisit adding that functionality to the
  standardizer"). `apply_gloss_standard.py` converts each gloss language on its own, so a ruling of the form
  "English X beside Chinese Y → Z" cannot be a rule. On 2026-12-20 the possessive-vs-genitive page (FVjo46TJp7rnCsJWpwkxYd)
  produced 9 such words in NTU (21 rows of `Corpora/NTUFormosanCorpus/CodeAndDocs/gloss_fixes.tsv`: Tsou *'o* ×2, *to*,
  *i-he*, *mi-mu*, *mo-su*, Kanakanavu *=in* ×2, and the typing slip `1SG.GEN.`). Its cards flag 141 gloss types in which
  the two languages' standard glosses disagree, so more are likely. Revisit when the count grows.
- **YeddaPalemeqBlog: standard glosses only for genitive and possessive words** (maintainer 2026-12-21: "Yedda's blog
  is probably going to require it's own standardization mechanism, not the shared one"; "Now it should have them so we
  can have gen & poss! These will be W-level. M-level glosses only for the gen/poss"). Done by the corpus's own step
  `CodeAndDocs/scripts/add_standard_glosses.py` from `CodeAndDocs/standard_glosses.tsv` (150 gloss wordings; 301 words,
  261 morphemes). Every other gloss of the blog is prose with no standard gloss. Left without one: *u-cevung-i* (the
  author is not sure the u- is ku), *tjasevalitan* (unsplit compound), and the one *ni* glossed "a case marker for the
  possessive …" (card ydd-ni: "others untouched").
- **A rule cannot say "the host is an auxiliary"** (2026-12-21, possessive-vs-genitive page, round 6, card
  tsu-same-other-r3). The Tsou rule "*-si* / *-he* / *-mza* / *-mu* GEN → POSS except on an auxiliary or a voice-coded
  word" is written with the 11 auxiliary forms listed (o, i, la, te, nto, cu, nte, ta, tena, mi, n), each keeping GEN,
  before a `+bound&+novoice` rule. A new auxiliary form in later NTU data would be read as a noun host;
  `tests/corpora/test_possessive_genitive_rulings.py` would then fail on the count. Open cards waiting on a
  "host is voice-coded" condition: ckv-bound-chang-voice, xnb-psr-voice.
- **An `ATOMS→` rule cannot be limited to one language** (2026-12-21, same page, card mod-form). The Rukai modal rules
  (`NEC.MOD` → `MOD(NECESSARY)` …) are therefore corpus-wide, and `tests/glossing/test_gloss_dictionaries.py` requires
  their three codes in all ten NTU language dictionaries, where `MOD` already was; the entries say "NTU Rukai". An exact
  `WHOLE-GLOSS→` rule was tried instead: it converts the morpheme glosses but not the word-level ones
  (`NEC.MOD-RED-hunt`), so it was not used.
- **Wild & Lehmann left over after the A / U ruling** (same page, card wl-pron): `CLIT:3:AV` on *-ini* (1; the card
  had "3.NOM ?"), `CLIT:2.SG:UV` on *maku* (1; the form is first person), *kia* `1SG.A.CONTR` / `1SG.A.COTR` (5, not on
  the card), and the table rows `U` (UNDECIDED) and `A` (KEEP) for what is left of them.
- **NTU Tsou *-ta*: English 3SG.NOM, Chinese 3SG.屬格** (2026-12-20, possessive-vs-genitive page FVjo46TJp7rnCsJWpwkxYd,
  round 3, card tsu-3vis-r3: "Nothing to change"; note: "Fixing the 3SG.GEN/3SG.NOM goes into the todo list for glossing
  standardization"). One token of the bound pronoun *-ta* on a word with no auxiliary or voice code has the standard
  glosses `3SG.NOM` (English) and `3SG.GEN` (Chinese). Both Tsou grammars give *-ta* as nominative or genitive (third
  person singular, visible); which one this token is has not been decided.
- **ILRDF Thao 工具** (2026-12-11, ILRDF open questions page 7PFkJYDWr2CoepSkPeWmA2, card "Thao: is there an
  “other voice” (OV)?"). One entry of the ILRDF Thao dictionary, *flhuflhuqan* 洗…的地方／工具, carries the source labels
  處所 + 工具. 工具 converts to OV in the other ILRDF languages; for Thao it is left as the source writes it. Unclear
  because Thao has no OV (Blust's dictionary labels only AF, PF and LF), and the word already has an LV gloss.
  Maintainer: "工具 for this repo goes in todos. Say unclear because no OV for Thao, and that word already has an LV
  gloss."
- **Leftover Chinese 格 codes, still open** (2026-11-29, leftover 格 codes page ALVq6XwwvoVVG26vseAuug, round 3). Of the
  98 found on main 16a50abeb, 17 are not converted. Left verbatim by the maintainer's choice, to be resolved later: Truku
  Nowbucyang *-an* 受格 ×2 (card ge-truku-an-2, "Follow the Seediq ruling: leave verbatim, on the todo list"; the thesis
  glosses *-an* LF 32 times), Sakizaya-Affixes *tu* 受格 ×1 (ge-sakizaya-tu-2, "Leave as is (copied verbatim, on the todo
  list)"; the corpus glosses *tu* 斜格 76 of 99 times), Rukai 附著式主格 ×3 / 附著斜格 ×1 (ge-rukai-bound-2, "Leave as is",
  note "Goes on todo list."; NTU Rukai keeps its Chinese person words), Seediq 受格 ×3 (ruling 2026-11-12) and Tsou 予格 ×1
  (ruling 2026-11-18), and Rukai =aku 第一人稱單數主格.附著屬格 ×1 (round 3 card ge-rukai-aku-3, "Leave as is", note
  "the issue is that it claims to be nominative and genetive simultaneously": its English is 1S.BN, bound nominative).
  Kanakanavu (Song) 主格 ×5 sit inside full-width parentheses (the parentheses item).
- **NTU morphemes with an English gloss but no Chinese gloss**: 145 (51 codes, 94 English words); in 72 the word's
  Chinese gloss does not line up with its morphemes. Maintainer 2026-11-29 (round 3 card ge-zho-missing-3, "Only the two
  Bunun =sia (done); the rest on the todo list"): "let's raise a github issue with evidence that the the english and
  chiense glosses are sometimes out of sync, that this should be investigated systematically." Issue text drafted
  2026-11-29, opened by the maintainer.
- **Pronouns left as words** (2026-11-27, pronoun glosses page NSfDfqWnj1j6R3vhD2ei3x; the conversion to person-number
  labels is in Resolved). Kept as the source wrote them, undecided:
  - bare *you*, number not stated (HPS, Wakelin 41, NTU, …): "you (number not stated) -> undecided, goes on todo";
  - possessive pronouns (*my, your(s), his, our(INCL), their*; 我的, 你的, 他的 …): "These all go on undecided list, keep
    their original forms."; except One Hundred Paiwan Texts' *my, your(s), your(p), our(inc), our(exc)*, now
    `1SG.POSS` etc. (2026-12-12, see Resolved);
  - Wakelin *her* (30): object or possessive, not decidable without reading each;
  - Wakelin *you(pl)*: Wakelin's rules record "( ) in data, probable discrepancy" for parentheses, so "(pl)" may not be
    a number marker;
  - English pronoun words in NTU, ILCAA-Kanakanavu, Sakizaya-Affixes, Song-Kanakanavu-Grammar and Nowbucyang: mostly
    not pronouns. `I` / `i` gloss a morpheme *i* (NTU 120 `I` + 8 `i` of form *i*, 3 of form *'i*; ILCAA 95; Sakizaya 3; Song 3;
    Nowbucyang 1), and NTU's `HE` / `ME` / `US` are Tsou *-he*, Kanakanavu *me-* and *padaka* 美國. NTU's other `I` forms are
    still to check: *smani* 14, *zaka* 8, *aka* 5, *wo* 2, *'ecikia* 2, …;
  - 21 glosses that hold a pronoun but are copied whole because of an unhandled parenthesis (NTU and Song
    `=一下(客氣)=你.主格`, Song `=我.主格（`, Wakelin `(spend.the.night)-we`, `we-incl(EA)`, …; see "Parentheses
    other than Rule 7").
- **NTU Kanakanavu *=kita* labelled exclusive 4 times** (2026-11-27): the same form is inclusive 5 times in NTU and
  inclusive throughout ILCAA (*=kita* 49) and Wild-Lehmann (*kita* 9). Converted as written (`1PL.EXCL`); to ask the NTU
  maintainer.

- **NTU Bunun misspelled linker labels, deferred** (maintainer 2026-11-24, linker-or-conjunction page, card bunun_typos:
  "Defer with the other low-frequency anomalies"): 8 Bunun *tu* words with eng LNK whose zho gloss is 連擊詞 ×5 (row
  UNDECIDED), 聯繫詞 ×1, 連繫詞詞 ×1, 繫詞 ×1 (no rows) — copied verbatim on the zho standard tier.
- **Bare forms glossed with and without voice, not given voice** (2026-11-15). The same stem is
  voice-glossed in some sentences and left unglossed in others; only stems meeting the maintainer's criterion
  ("Only when the stem is voice-glossed at least 3 times AND at least twice as often as it is not
  voice-glossed.") got voice (CONTEXT-ADD rules). The other 240 stems (1,612 words) are in
  `ScopingReview/bare_forms_not_given_voice.tsv` with the reason (voice-glossed < 3 times; < 2x as often as
  unmarked; several voices). Largest: Kanakanavu misa (voice-glossed 18, unmarked 150), Bunun sadu (15/84).
  The NTU maintainer is being asked about NTU's 458 such forms (list in austronesian-voice
  results/lemma/unvoiced/ntu_forms.csv). Evidence: austronesian-voice src/lemma/unvoiced_audit.py.
- **Parentheses other than Rule 7** (2026-11-15; updated 2026-11-16): ePark `（人名）`, NTU `(Mandarin)`, HPS
  `(name)-(name)` ×1 and `go<perf>-(place)-nom` ×1 (the only `(name)`/`(place)` not covering the whole gloss),
  Yedda `ligture (LIG)` ×1 (typo) and `ligature?` ×1… stay flagged; how to handle them is a GitHub issue
  ("Glossing: parentheses in glosses: allow Leipzig Rule 7 stem(CODE), handle all other parentheses"). HPS
  `(inc)`/`(exc)`, whole-gloss `(name)`/`(place)`, Yedda `ligature (LIG)` and NTU Rukai `1P(IN)`/`1P(EX)` are now
  converted (see Resolved).
- **NTU Kanakanavu `IN` = the suffix -in/=en, meaning undefined** (2026-11-16): 44 English + 52 Chinese glosses
  (ride-where-IN, respond=IN; one twin pair reads CAU-do-how.many-PV vs 使役-做-多少-IN). Glossed `#IN` (as
  itself) per the maintainer; to ask the NTU maintainer what it stands for.
- **NTU Rukai =nay/nayane glossed (IN) ×3** (2026-11-16): the same forms are (EX) 排除 ×56; all 3 are in
  20200530-FW-Ludwig S1–S3, both tiers agreeing. Converted as written (INCL); to ask the NTU maintainer.
- **NTU full-form voice labels without rows** (from PR #351): 參考焦點 ×66, 受惠焦點 ×34; labels fused to a
  lexical gloss with no separator (主事焦點吃 etc., ~25); 受事/處所焦點 with a half-width slash ×2.

- **Wild-Lehmann Kanakanavu `RP` ×352 (the particle *sua* ×350, *cu* ×2): no case mapping** (2026-11-24).
  RP = "referencial phrase" (as printed) per Wild's own abbreviations, *A Grammar of Kanakanavu*
  pp. XIV–XV (scanned index: dev repo `CodeAndDocs/glossIndex.png`); her abbreviation list contains
  no case labels at all, so the corpus has zero `NOM` atoms by labeling convention. The same
  particle *sua* is glossed nominative by every other source: ILCAA `NOM` ×559 (`OBL` ×16),
  NTU `NOM` ×823 (`OBL` ×4), Song `NOM` ×149, and 卡那卡那富語語法概論 interlinears 主格.
  Maintainer 2026-11-24: "I want to confirm its occasional glossing as OBL is noise, not signal."
  Standardization is NOT the source of the OBL tokens: all 20 carry OBL in the original tier
  (ILCAA writes `OBL` itself; NTU writes 斜格 with `OBL` as its English twin — e.g. ILCAA
  Shooting-the-Sun S0044 *kaisisiaikani sua cau sua taniare sumuavung* 'People worshiped the sun…',
  NTU 3_S_373-opt *Nimiapacai sua cau sua tutui* 那人殺了那豬). In those sentences the OBL-glossed
  *sua* sits on the non-subject NP per the translations. Found via the NOM-expectation audit
  (voice repo `src/lemma/nom_expectation.py`), where Wild-Lehmann contributed 0 expected
  nominatives; until ruled, exclude Wild-Lehmann from NOM-based analyses or treat RP separately.
- **Amis locative `i` (NTU 處格/LOC, ×192/×191).** No approved mapping
  (maintainer, 2026-11-11). Reason: disagreement between NTU and the
  reference grammar — NTU glosses `i` as a locative case (處格/LOC), while
  阿美語語法概論 has no locative case in its 表5.1 (three cases only) and
  glosses `i` as 介系詞 "preposition" (ex. 5-3, i kakarayan). The same
  question exists for Paiwan `i` (排灣語語法概論 §3.4.3.4: 介詞) and is
  testable by the co-occurrence test (can an i-marked noun also take a
  case marker?).
- **Kavalan `tu`: ACC or OBL.** Two sources write oblique (NTU 斜格/OBL
  ×606, Lin OBL ×3; 噶瑪蘭語語法概論 writes 斜格) but Chang 2000 — the
  largest non-NTU source — writes 受格 ×125. Under the 2026-11-11 ruling
  ("all sources say OBL → OBL") Kavalan is the one mixed case; the pick is
  the maintainer's.
- **Bunun NTU `cia`/`saicia` glossing.** The grammar's case markers are
  a / mas(=s) / is·itu / tu(分格) / sia; `=cia` is its bound 3rd-person
  斜格/屬格 pronoun (表5.3), `(ma)saicia` the free one, and `=tia`
  (surface *cia*) the non-nominative determiner (限定詞.非主格 — NTU's
  "DIST" glosses). NTU glosses these as case; no conflict in conversion
  (labels map regardless), but the marker-vs-case-bearing distinction
  should be kept in mind when reading counts (cia ≫ mas because pronouns
  and determiners are frequent).
- **Kavalan 非主焦/NAF ×32 (suffix -a with genitive agent)** — RULED to
  stay undecided (maintainer, 2026-11-12). What we know: every token is
  V-a + a 屬格 clitic (kita 1IPL ×24, ka 1SG ×7, one 未來-marked);
  -a clauses are nearly case-marker-free (tu ×7/ya ×4/na ×3 in 30
  sentences) vs the -an→PV clauses' full marking (na ×138/tu ×124/ya ×84
  in 514); translations run hortative ('let's …'). Neither grammar
  documents a suffix -a: the 語法概論's imperatives are -ka/-ika and its
  hortatives use =pa + sentence-final ka; Chang 2000 has no such form.
- **Kavalan-Chang IF ti-/te- ×3** (ti-kiras ×2, te-kiras ×1) — converts
  →OV on Chang's own label only: no other source has the morpheme (NTU's
  ti = PFV clitic / personal marker) and the 語法概論 documents no
  instrumental ti-/te-. Park the 3 tokens instead if preferred.
- **Seediq: Tsukida's OBL (suffix -an ×7) and NTU's 受格 (×3)** — RULED
  unmapped (maintainer, 2026-11-12: "Tsukida's OBL should be left
  unmapped for now. It goes on our list of todos, with an explanation of
  the issue. Same with NTU's 受格."). The issue: Tsukida case-glosses the
  -an suffix (rebiq-an) that every other source treats as locative
  voice/derivation (NTU glosses it LF); NTU's three 受格 tokens are
  slips. At apply time, per-language unmapping = a language override
  mapping the label to itself (copied verbatim).
- **Truku: Nowbucyang 受格 ×2** (lqi-an, ktu-an — 受格 glossed on
  -an-suffixed nouns) — the same -an categorial puzzle as Tsukida's OBL;
  proposed to follow the Seediq ruling (unmapped), pending the
  maintainer's word.
- **Tsou: zho 處格 ×3 and 受格 ×6 are mostly voice slips** — 處格's eng
  twins are LF (see.LF ×2, can.LF: 處格 typed for 處焦) and 受格's are
  say.PF ×4 / look.for.PF ×1 (the known say.PF family) plus one pronoun
  whose eng tier reads 3PL.GEN. The case-page 處格→LOC (n=3) row
  therefore rests on slips; proposed (drop), pending the maintainer.
- **Saisiyat -an: focus vs nominalizer** — maintainer-confirmed todo
  (2026-11-12, with Saisiyat voice approved on this condition). The
  facts: NTU Saisiyat uses the locative-voice family exactly ONCE in the
  whole corpus (one 處焦, and it sits on ray — the locative marker, so a
  slip), and the -an morpheme (×99) is reliably glossed as the
  nominalizer: 名物化/NMZ ×93, lexical 處所 'location' ×3, 受焦 ×1,
  unglossed ×2. The grammar's 處所焦點 -an and NTU's NMZ -an are the
  same morpheme under two analyses; a Notes & Caveats line is due at
  publication.
- **ILCAA Kanakanavu CV ×114** (si; absent from B602's own abbreviation
  list) — suggestion on the voice audit page: → OV, matching NTU's si-.
- **Amis-Pa-Verbs UV ×41** — en ×13 matches NTU PV -en; Ma ×7 ambiguous
  (NTU glosses ma- both 主焦 ×280 and 受焦 ×69).
- **Rukai POSS-as-possibility-modal** (POSS.MOD ↔ 可能.情態 ×72) —
  composite flagged in the NTU row review, undecided.
- **Sakizaya `misu`** POSS ×8 vs GEN ×5 border (case audit page).
- **YeddaPalemeqBlog UV: UNMAPPED, deferred here** (maintainer,
  2026-11-12: "We should not map Yedda's UV, and instead defer to our
  todo list. Why? Because it sometimes maps to PV in HPS and sometimes
  to perfective! And most of the time it's actually telling us about a
  different word, not the one it is the gloss for. So this requires more
  effort to handle."). This supersedes the earlier r2 affix-split: the
  UV row is UNDECIDED again and the UV context rules are removed from
  the rules file. Evidence on file: HPS glosses Yedda's -en words pf but
  its ⟨in⟩ words perfective (aspect), and most UV mentions sit in prose
  describing a neighboring word.
  - **Left out of the Yedda verb-voice table, to be figured out** (maintainer,
    2026-11-26: "Note that our gloss standardization todos should mention all
    the ones we are currently leaving out as something to be figured out.").
    Several are also on the running list of questions for an expert.
    - left out by the maintainer's round-1 answers (11): `pinavelian`, `pinaquzip`, `tja-kuda-in`, `s<in>i-pu-aljak-an`, `kinsa`, `tja-si-ka-ma-nguaq`, `pa-cu-cun-an`, `kuda-kuda-in`, `kiljivak-an`, `kuda-kuda-in`, `veric-an`
    - she calls them nominalizations (11): `si-qa-qivu-an`, `si-vecik-an`, `ka-calisi-yan`, `s<in>kez-an`, `q<in>um-an`, `pu-alju-an`, `p<en>a-calivat-an`, `v<in>arung-an`, `lja-k<in>a-luljay-an`, `p<in>a-cun-an`, `p<in>u-aljak-an`
    - left out by the maintainer's round-3 answers (7): `u-cevung-i`, `icaquanan`, `siniljaui`, `sinatjezan`, `qavai-n`, `d<em><in>udu`, `su-qeljev-i`
    - left out by the maintainer's round-4 answers (2): `ma-alim`, `u-qaca-nga`
    - also left out by rule: repeat tokens with no gloss at all, and voices known only from HundredPaiwanStories
- **RauDong NF ×658 "nominal affix"** (and VF) — surfaced by the
  gloss-dictionary gate 2026-11-11; not Leipzig, needs a decision.
- **NTU 1S/2S/3S-style person codes and the small NTU composites**
  (完成主焦, 參焦 ×68, 主焦重疊, K主焦A, T主焦A, 工焦完成貌) — UNDECIDED
  rows in their tables.

- **NTU 沒有 ×52 — left UNDECIDED (maintainer card M10, 2026-11-15: `leave` + "And put
  in our todo list in the glossing folder!").** The zho gloss 沒有 covers seven
  different language-specific negators: plain negators (Saisiyat 'oka'/'okay §10.1.1,
  Rukai kai — not covered by the Mantauran-dialect 語法概論, Tsou o'te §10.1.2.1,
  Kavalan mai, Atayal meyo, Bunun nii) and negative existentials (Kanakanavu 'akia
  否定存在動詞 PDF 69, Tsou uk'a PDF 89, Bunun uka). A single conversion would merge
  the two kinds; within Tsou even per-language overrides can't split them. One Rukai
  token's form is literally `meiyou` — possible Mandarin echo, worth inspection.
- **QUAL / INVOL (HPS qal ×161, invol ×181) — registered and converted 2026-11-15
  (card U1), to be REVISITED** (maintainer: "add to our todo list in glossing to
  revisit this, particularly when we get more glossed Paiwan data."). The Paiwan
  語法概論 does not treat the underlying prefixes (li-/sa-/⟨ar⟩; se-); the codes rest
  on Early & Whitehorn's Ch.1 definitions alone, and Yedda has no analogues yet.

- **NTU Saisiyat -an: stays NMZ per the corpus creator (Li-May Sung, email to the
  maintainer, 2026-11-15/16):** "Glossing -an as NMZ (nominalizer) doesn't
  necessarily conflict with glossing it as LV voice in many Formosan languages. I
  took a quick look at our Saisiyat stories, lots of the -an derived words mean
  nominal entities such as bicylce, animal or bottle etc. At this moment, I would
  like to have the NTU Saisiyat glossings stay as they are." Our standard tier
  already conforms: NTU Saisiyat voices are AF/PF/RF → AV/PV/OV (no LV anywhere),
  and -an NMZ ×97 (form an ×93) converts only in spelling (NMZ → Leipzig NMLZ),
  never to a voice. Related open -an items: Tsukida Seediq OBL, Nowbucyang Truku
  受格 (above). The ANALYSIS-side counting rule "-an nominalizations count as
  locative voice" (maintainer, 2026-09-28, austronesian-voice repo) is a separate
  decision that this email bears on for Saisiyat.

- **CFACT (counterfactual) — registered 2026-11-15 (card M9: "Register CFACT and map
  to that. Put in our todos that we anticipate this showing up in future for Rukai
  `ni-` and possibly Truku, Atayal, and Thao.").** Currently only NTU Tsou nte/n
  (HYP/假設) maps to it. The grammars' other counterfactual markers are barely in
  our corpora and never glossed as counterfactual: Rukai ni- (Mantauran grammar PDF
  105; NTU Rukai ni ×12 = NI/名物化/完成貌/mixed — different dialect), Truku naa
  「本來會」 (no corpus hits; nasi in Seediq data = 'pear' ×23 + 條件詞/如果 ×11),
  Atayal aki (×1, glossed 在), Saisiyat naw (×7: 條件詞/只/好像), Thao (no affix —
  conditional constructions). Revisit when such tokens appear.
- **Kanakanavu ara- homophony (sep20, 2026-11-15: "The 'take' and 'go' entries go
  into the todos in glossing folder.").** ara 'become' ×82 → COS (done); the same
  form is glossed take ×61 and go ×12 — lexical homophones left as-is; check when
  standardizing Kanakanavu lexical glosses.
- **HPS 'have' (pu-) ×220 — separator yes (sep25) + "this needs to go on todo list
  for standardization."** All 'have' tokens are the one morpheme pu-/p-u (verified);
  code proposal (PROPR?) on the page's U2 table.

- **HPS 'pair' (mare-/pare- ×118) — left unmapped (u2_pair, 2026-11-15: "Leave as
  undecided, put in todo.").** The dominant form mare- matches the Paiwan 語法概論's
  reciprocal-context mare'a examples; if an expert confirms reciprocal, RECP is the
  natural target. Revisit with expert input.
- **Reversive candidates bank-wide (u2_remove question, 2026-11-15).** HPS remove
  (su-) ×79 is separator-yes but unmapped; similar lexical glosses elsewhere:
  NTU remove ×12 / take.off ×6 / 脫 ×2 / un ×1, RauDong 'un' atoms ×16, Nowbucyang
  un ×4, ILCAA take.off ×2 + remove ×2, Wild take.off ×1, Song 脫 ×1. No code
  anywhere; REV registration would cover them if wanted later.

- **HPS 'make' (sane-) — left unmapped (q_make, 2026-11-16: "Leave as undecided and
  put on todo list, with this information.").** The information: of 112 M-level
  `make` tokens, the true denominal-prefix pattern (make-NOUN: dumpling, wing,
  child, +2 imp) is ≈5 tokens; the rest are sane-as-root (non-initial or
  voice-inflected ×81, e.g. ki-sane 'do-make', s⟨em⟩ane 'make<af>'), standalone
  verb sane ×14, and the root alang in nominalizations ×11 (si-alang-an). An
  atom-level make→CAUS would mislabel ~106 verb/root tokens to catch ~5. `make` IS
  a separator via its lexical atom (sep28). UPDATE 2026-11-17: opt-in positional
  context patterns (`^X` initial / `X$` non-initial) now exist (added for the Bunun
  處格 fix), so a `make&^sane → CAUS` rule is now technically possible — but the
  ~5-token payoff still needs the maintainer to re-open this; not implemented.

- **Bunun iskus-a=s — 1 token keeps zho 處格 on a verbal suffix (2026-11-17).** The
  Bunun 處格-on-verbal-an fix (`處格@Bunun&an$ → LV`, maintainer's "fix the zho side"
  ruling) covers the 13 suffixal -an tokens but not this one, whose suffix is the
  -a allomorph ('lead.along-LF=...', Bunun.xml). A `-a` context pattern over-fires
  on any word containing a morpheme a; no pattern isolates this single token.
  Candidate future fix: a per-token manual edit, if ever worth it.
- **Rule 7 for non-voice codes the source bracketed: keep the brackets, or periods everywhere?** (2026-11-17,
  maintainer: "send to outstanding issues"). The rulings on Rule 7 cover voice only: unv_notation_r4 "Rule 7
  (see(AV)), with an exception to the 2026-11-11 parentheses ruling …", unv_scope_r5 "All 12,001 with a lexical
  gloss; the 3,684 on affixes/auxiliaries stay as they are", card P1 (Wild-Lehmann voice tags) "these should remain
  Rule 7", and for the Chang grammars "RUle 7, consistent with the rest of bank." RULE7-PARENS, however, keeps any
  code-only parentheses the source wrote (codes = anything in the corpus table), so 2,718 standard glosses carry a
  non-voice code in Rule 7 brackets, e.g. HPS f.we(inc) -> f.we(INCL) (x1,364, approved from before/after tables),
  NTU Rukai 1P(IN) -> 1P(INCL). The same category therefore appears in two notations depending on the source: NTU
  Kanakanavu 我們.包含 -> 我們.INCL (period) vs NTU Rukai 1P(INCL) and HPS we(INCL) (brackets). Leipzig Rule 7 is for
  "Inherent, non-overt categories such as gender" (PDF p. 6); clusivity or case shown by a pronoun's form is overt
  (Rule 4, periods). For case in the Chang grammars the maintainer ruled period notation ("We will need our
  standardization to convert to use period notation (他.GEN) during standardization"). Open: keep the source's
  brackets for non-voice codes, or write them with periods everywhere (we.INCL, 1P.INCL)?
  For pronoun clusivity this is settled (2026-11-27, pronoun glosses page round 2, "Periods: 1PL.INCL / 1PL.EXCL"):
  HPS we(INCL) is now 1PL.INCL; HPS our(INCL) is now 1PL.INCL.POSS (2026-12-12); the other non-voice codes remain open.
- **Affixes glossed as themselves in words with no voice code** (2026-11-17, maintainer on the unvoiced-verbs
  audit, round 10: "Leave as glossed; list them (with the tables) in OutstandingIssues for the source
  maintainers"). 994 words carry no voice code anywhere but contain a morpheme glossed as itself (e.g. Sakizaya
  sa "SA", Seediq <n>) whose form some glosser of the same language glosses with a voice code at least 3 times.
  Full list, one row per word with each form's language-wide gloss counts:
  `ScopingReview/self_glossed_voice_affixes.tsv`. By corpus: NTU Sakizaya 368, Amis 238, Seediq 75, Kanakanavu 64,
  Kavalan 51, Bunun 48, Saisiyat 6, Atayal 4, Tsou 1; Sakizaya-Affixes 78; ILCAA 30; Nowbucyang (Truku) 20; Song
  6; Lin (Amis) 3; Amis-Pa-Verbs 2. Largest forms (language-wide: voice / itself / other code / lexical): Amis sa
  198 words (24/223/5/38), Sakizaya ka 161 (46/227/6/61), Sakizaya sa 135 (55/143/418/256, mostly DM), Sakizaya ni
  125 (12/173/41/78), Sakizaya pi 65, Seediq n 53 (59/139/166/15, mostly PFV), Kavalan an 49 (698/50/603/51),
  Kanakanavu a 48. Most look like deliberate self-glosses (the same forms are often glossed DM, LOC, NMLZ, GEN,
  PFV), and many words are nouns or numerals by their own word glosses. 115 words are on forms voice-glossed at
  least 3 times and twice as often as not (column meets_threshold); 182 were already found by the unvoiced-verbs
  audit (column in_unvoiced_audit; 22 of them on bare_forms_not_given_voice.tsv, the other 160 never voice-glossed
  as a stem). No change made; for the corpus maintainers.
- **Chinese-tier Rule 7 glosses whose English twin is codes only** (2026-11-17): after RauDong's labels
  虛/使/祈/疊/動綴 became codes, a few zho glosses still read as Rule 7 because their Chinese piece may itself be a
  label, not a lexical gloss: RauDong 要(AV) (eng AV.CAUS), 參與(AV) and 能(AV) (eng AV); NTU 期使(PV) (eng PV.IMP;
  期使 is probably a typo of 祈使), 大(AV) (eng PROG), 花(AV) (eng AV.SII), 擁抱(AV), 抓(AV) (eng AV). One each;
  to put to the maintainer.

- **HPS standalone `a` (`c` "construct marker") not before a voice-marked word — 2,092 copied as `c`
  (2026-11-24, Paiwan a page round 2 r5: "UNDECIDED"; r1: "All other cases should revert to 'c' and remain
  UNDECIDED.").** Only the 527 before a word whose source gloss has af/pf/lf/if became LNK. Paiwan *a* is both
  the non-personal nominative marker and the linker (排灣語語法概論 PDF p.56 「有一個連繫詞a，出現在動詞之間、動詞和否定詞之間或
  名詞之間」, p.73 「非人名的主格標記a」); Early & Whitehorn gloss both `c` and use `f` "focus" (now NOM) only for ti and the
  nominative pronouns; Ferrell 1982 p.53: "a (equational construction marker for noun phrase)". Nothing we hold
  marks part of speech (Ferrell has no category field), so nouns and modifiers after *a* cannot be told apart
  mechanically. The 2,092 by the next word's source gloss: bare English word 836, other multi-part 429,
  reduplicated 228, another function code 188, stat 148, possessive 119, num 77, ti / nominative pronoun 33,
  voice code + nom (nominalized) 29 (left as c by the maintainer: "Leave them as c (527 → LNK)"), name 5.
  YeddaPalemeqBlog splits its *a* LIG 729 / nominative 769 / unglossed 278. Evidence page:
  https://claude.ai/artifact/Agn19a9QEMKWCpGtLC6MUx
- **HPS `a-zua` 'c-that' ×409 (+ a-za~zua ×9, a-zua~zua ×1) — copied as `c` (2026-11-24, round 2 r2: "leave as
  UNDECIDED and put this specific issue in our todos for gloss standardization.").** Sources disagree: YeddaPalemeqBlog's
  glossers call this *a-* the subject case marker ("that. a 'subject case marker'; the root is zua 'that, those'.", 10
  tokens) and *azua* "that, nominative demonstrative pronoun" (2); 排灣語語法概論 PDF p.72 (5-3a) writes *a zua vavayan*
  as two words glossed 主格 那 女人; Ferrell 1982 p.362 has *a-zua* 'that, those' and *nu-a-zua a tsautsau* 'of those
  people', where *a-zua* follows the genitive *nu-*. In HPS the stem also takes i- loc ×172, ta-/tua- obl ×42,
  nua- by/of ×19.
- **HPS `a-ravats` 'c-true' ×112 — copied as `c` (2026-11-24, round 2 r3: "and leave c and UNDECIDED and in our
  todos.").** No source calls this *a-* nominative: Ferrell 1982 p.243 "ravats true / a ravats genuine(ly), truly;
  very / ui a ravats yes, that's true!"; 排灣語語法概論 PDF p.144 writes *aravac* as one word glossed 很 'very', between
  two linkers (*gemaljusun a aravac a 'eman* 慢<主焦>=你.主格 連繫詞 很 連繫詞 吃<主焦>); YeddaPalemeqBlog *aravac*
  'very, quite' ×110. Typical HPS use: *masalu aravats azua vavayan* 'The girl was very pleased.'
- **HPS `a-i-tsu` 'c-loc-this' ×13 and `a-nema-aya` 'c-what-say' ×1 — copied as `c` (2026-11-24, round 2 r4: "and
  leave c and UNDECIDED and in our todos.").** Not yet researched; 排灣語語法概論 PDF p.60 writes *[a icu a vurati]* 主題
  'this sweet potato (topic)' with *a icu* as two words, unglossed.

## Resolved

- **Round 4 of the possessive-vs-genitive page** (maintainer 2026-12-21, page FVjo46TJp7rnCsJWpwkxYd; each note is quoted
  in the rule's or fix row's basis; every change made by the corpus's own generate_xml.sh). Kanakanavu *tamna* → `POSS`
  in NTU (130 words in Chinese, 1 in English), Song (59) and ILCAA (11): "all -> POSS", after checking that none of its
  224 tokens carries voice or tense-aspect. Bunun possessive pronouns *inak, inaak, isaicia, inaicia, isu* glossed GEN →
  POSS (11 words: "Replace GEN with POSS everywhere"). Wild-Lehmann free words: `POSS:3` → `3.POSS` (1), `CLIT:3:AV` →
  `3.AV` (2). Sixteen per-gloss fixes in NTU (Bunun 4, Kavalan 4, Kanakanavu 8). Not applied, waiting on the maintainer:
  the Yedda rules, Tsou POSS on non-auxiliary hosts, Chang's Kavalan 我 / 你 on voice-marked words, the Kanakanavu
  `1PL.GEN.EXCL` order, NTU *my.father* (two answers disagree).
- **NTU's build stopped at the per-gloss fix step** (found and fixed 2026-12-21; maintainer: "OK, do the NTU fix").
  Since ad8d81d75 (Sakizaya 受惠焦點 → OV) the word *sa-pa-kan* has a voice code, the rule that wrote `CAUS.AV` on its
  *pa-* no longer fires, and the tool writes `CAUS` itself; the four `gloss_fixes.tsv` rows that turned `CAUS.AV` into
  `CAUS` (05_S_34_W5, 08_S_4_W2, word and morpheme) no longer matched and stopped the build. They are deleted; the two
  rows for *sa-pa-cakay* (參考焦點, still unconverted for Sakizaya) stay. The full build then ran (65 fixes in 18
  files). Besides the possessive-page rulings it brought in three earlier table rulings that had never reached glosses
  holding an `<UNCLEAR/>` child or the Seediq grammar: Sakizaya `KA` → `#KA` (1 word), Bunun `Ca重疊` / `Ca` → `CaRED`
  (1 word), Seediq 參考焦點 → `OV` with `PFV.PV` → `PFV` (2 words).

- **Possessives that standardization had turned into GEN** (maintainer 2026-12-20, chat, on the possessive-vs-genitive
  audit page FVjo46TJp7rnCsJWpwkxYd: "fix those; they should be POSS not GEN"). One Hundred Paiwan Texts: the source's
  "of" on *nua, ni, nu, na* → `POSS` (383 morphemes; was `GEN` by the 2026-11-17 ruling; "by" stays `GEN`, 264).
  Kavalan-Chang-Reference-Grammar: 他的 / 她的 on the bound pronoun *na* → `3.POSS` (16 morphemes; was `3.GEN` by the
  ruling of the same morning; plain 他 on *na* stays `3.GEN`). Two of the 16 are on patient-voice verbs, where the source
  itself writes 他的 (打-PF-他的, 想要-PF-他的).
- **Possessive glosses with 的, and Tsou -su** (maintainer 2026-12-20, possessive-vs-genitive page
  FVjo46TJp7rnCsJWpwkxYd, 的 card and Tsou cards; each choice is quoted in the rule's basis). Chose "→ POSS" row by row:
  Kavalan-Chang 我的 on *-ku* and *zaku* → `1SG.POSS`, 你的 on *-su* → `2SG.POSS`, 我們的 on *-niq* → `1PL.EXCL.POSS`;
  Seediq-Chang 我的 on *-mu* and *naku* → `1SG.POSS`, 他的 / 它的 on *-na* → `3SG.POSS`, 他們的 / 它們的 on *-daha* →
  `3PL.POSS`; Song and NTU Kanakanavu 我的 on *=maku* → `1SG.POSS`; NTU Kanakanavu *=in* 3SG.GEN / 他的 → `3SG.POSS` in both
  languages (2 words, gloss_fixes.tsv); NTU Rukai *ini* his / 他的 → `3SG.POSS`, *lini* their / 他們的 → `3PL.POSS`;
  Nowbucyang *niya* 他的 → `3SG.POSS`. Tsou (notes "su/2SG.GEN/2SG.屬格 -> 2SG.POSS", "su/2SG/2SG.主格 -> 2SG.NOM",
  "'o/斜格 -> NOM", "1SG.GEN. -> 1SG.GEN"): *-su* GEN → `2SG.POSS` (5 words), and four per-gloss fixes. 192 standard
  glosses changed (word and morpheme level). Chose "Leave alone": Mandarin 的 (*de*), Rukai *madu* 某人的, Sakizaya
  *pulung* 大家的, Seediq-Chang bare 的 on *na*, Yami *ko* 我的.屬格, and seven phrase glosses. Held: the five 誰的 /
  whose rows (who.POSS or 誰.POSS in the Chinese tier).
- **Round 2 of the possessive-vs-genitive page** (maintainer 2026-12-20, page FVjo46TJp7rnCsJWpwkxYd; each note is
  quoted in the rule's basis). One Hundred Paiwan Texts: *ku* "I" → `1SG.GEN` in every text ("ku I->1SG should be
  I->1SG.GEN", on all five dialect cards; 56 more words, 108 in all), which lifts for *ku* the 2026-12-12 limits that
  still hold for *tja* and *nia*. 誰的 / whose → `who.POSS` in English and `誰.POSS` in Chinese (Seediq and Sakizaya
  *nima*, Saisiyat *hiya'*, *nihia'*; NTU and Seediq-Chang). Tsou per-gloss fixes: *to* OBL / 屬格 → OBL, *i-he* 3PL.GEN /
  3SG.屬格 → 3PL.GEN, *mi-mu* 2PL.NOM / 2SG.主格 → 2PL.NOM. Wild-Lehmann, free words only (": -> . / 1.SG -> 1SG /
  maku/POSS -> POSS.1SG / POSS:1PI->POSS.1PL.INCL"): `POSS:2SG` → `POSS.2SG`, `POSS.1:SG` → `POSS.1SG`, `POSS:1PI` →
  `POSS.1PL.INCL`, bare `POSS` on *maku* → `POSS.1SG` (17 words). The colon stays in `POSS:3` (bound *-in*, 73 words,
  and 2 free words), which no answer covered. 180 standard gloss lines changed.

- **HPS bound pronouns: possessive, genitive and nominative labels** (maintainer 2026-12-12, HPS bound-pronoun page
  WCePgX2z1LgZfq84wZh9d6, rounds 1–3; his words are quoted in the rules file's basis column). Possessives *my, your(s),
  your(p), our(inc), our(exc)* → `1SG.POSS`, `2SG.POSS`, `2PL.POSS`, `1PL.INCL.POSS`, `1PL.EXCL.POSS` in every dialect
  (377 words); *ku* "I" → `1SG.GEN` (52) and *tja* / *nia* "we" → `1PL.INCL.GEN` / `1PL.EXCL.GEN` (77) only in
  Central and Northern texts and only before a word with a non-AV affix (pf, lf, if, perf) that is not nominalized; the
  737 nominative pronouns now person-number first (`NOM.1SG` → `1SG.NOM`); *ke* ×5 (text 079) and *tje* ×2 (092S52)
  → `1SG.NOM` / `1PL.INCL.NOM`, on Whitehorn's sketch (round 4: "Yes: label these 7 as 1SG.NOM / 1PL.INCL.NOM").
  Uses the new `+dialect=` rule condition of `apply_gloss_standard.py`.

- **Leftover Chinese 格 codes, round 1** (maintainer 2026-11-29, leftover 格 codes page ALVq6XwwvoVVG26vseAuug; his choice
  on each card is quoted in the row's basis). NTU: 呼格 → VOC (Kanakanavu, Saisiyat, Sakizaya), 工具格/工格 → INS (Atayal),
  處所格 → LOC (Atayal, Rukai), 主格/處所格 → NOM/LOC and 處所格/主格 → LOC/NOM (Kanakanavu), rules 受格@Bunun&un$ → PV (×7)
  and 受格@Bunun&tu → ACC (×1), and person/case blocks 3SG屬格 3SG主格 2SG主格 3PL主格 1PL主格 2SG,主格 1SG,主格 1PL屬格 遠距斜格
  1SG所有格; RauDong: 處_格 → LOC, 我屬格 → 1SG.GEN, 他們主格 → 3PL.NOM; each scoped by language_overrides. Hand-made
  standards in NTU manual_edits.xml: 這格 → 這個 ×3, 和/處所格 → 和/LOC, 這個屬格 → GEN.這個. 113 standard Chinese
  glosses changed (W and M level).
- **Leftover Chinese 格 codes, round 2** (maintainer 2026-11-29, same page, round 2; each choice quoted in the row's basis).
  NTU rows: 受格 Amis→OBL and Kavalan→OBL; 協格 → OBL (Amis, Tsou); 賓格 → OBL (Rukai); 中性格 and NEU → NOM (Kanakanavu,
  "Convert English to 1SG.NOM as well."); the slips 煮格 謝格 SGyg格 數格 主性格 F主格 SG主格 格 (one row each, one language
  each; 主性格 → NOM "For now, anyway, pending Li-May's response."); 第一人稱複數排除予格 → 1PL.EXCL.DAT (Saisiyat); English
  blocks 3SGGEN 3SGNOM 2SGGEN 1SGGEN with separators, and per his note 1IPLGEN → 1PL.INCL.GEN, 1IPLNOM → 1PL.INCL.NOM,
  1EPLNOM → 1PL.EXCL.NOM. Hand-made standards in NTU manual_edits.xml: 那格 → 那個 (Amis), Tsou *-he* → 3PL.GEN ×3, Bunun
  *mas=sia*/*tu=sia* → OBL/COMP + =sia LOC, Seediq 1IPL屬格 → 1IPL.GEN, Saisiyat English 1.EPL.DAT → 1PL.EXCL.DAT.
  62 standard glosses by conversion, 18 by hand (W and M level).
- **NTU person words and 1IPL/1EPL, round 3** (maintainer 2026-11-29, leftover 格 page, round 3). Card ge-person-3,
  "All six: 第一/第二/第三人稱 單數/複數 → 1SG 2SG 3SG 1PL 2PL 3PL (1,086)" (his note "Throughout NTU, though, 第一人稱單數
  -> 1SG"); card ge-ipl-3, "Convert all NTU 1IPL → 1PL.INCL and 1EPL → 1PL.EXCL". Rows CONVERT; Seediq 1IPL屬格 →
  1PL.INCL.GEN by a row. 6,725 standard glosses changed (W and M level). Still left: 第一人稱複數(INCL) etc. become
  1PL(INCL), the parentheses item; 9 odd person words (bare 第三人稱 ×2, 第一人稱 ×1, 第二人稱 ×1, 第一人稱包含式複數 ×1,
  and 3 fused with another label, one of them the =aku above) stay Chinese.
- **NTU's generate_xml.sh ran apply_gloss_standard only when manual_edits.xml existed** (2026-11-16): fixed the same
  day by 8ffc3b4c7 ("NTU generate_xml.sh: always write the standard gloss tier"); the open entry was stale until
  2026-11-29.
- **NTU hand-made standard glosses moved out of manual_edits.xml** (maintainer 2026-11-29: "Yes, do C; show me the table
  first."; and "capture_manual_edits.py was meant to be used in a very specific circumstance, where somebody had edited
  the XML by hand ... I don't see why this should ever be run as part of our artifact process!"). The 7 Tsou 主焦 → NOM
  are three rules (主焦@Tsou&'o/i'o/na&+free); the other 25 glosses are rows of
  Corpora/NTUFormosanCorpus/CodeAndDocs/gloss_fixes.tsv, applied after the standard tier by pipeline/apply_gloss_fixes.py;
  manual_edits.xml/.md deleted. Atayal kuing 1SG.主性格 → 1SG.NEU (round 4, card ge-kuing-4). A rebuild of NTU's
  standard tier from the published XML reproduces all 193 files byte for byte. The same check found 9 round-3 glosses
  containing an inline <UNCLEAR/> that had not been converted (Kavalan 1IPL/1EPL ×8, Rukai 第一人稱單數 ×1); fixed.

- **Glosses that are only the source's "?" had no standard twin** (maintainer 2026-11-27, Paiwan plan page
  4ianLHbinfCpaEQEsZG96b, card r7b: "Yes, fix it, tests first"). apply_gloss_standard skipped a gloss with no text of its
  own, so a gloss holding only `<UNCLEAR/>` got no standard TRANSL. It now gets one, holding the same `<UNCLEAR/>`:
  2,550 in 8 corpora (NTU 2,089, HPS 356, Wild-Lehmann 25, RauDong 22, Nowbucyang 21, Kavalan-Chang 19, Seediq-Chang 17,
  Sakizaya 1); the 61 of those whose original carried no kindOf are stamped kindOf="original", as the tool does for
  every gloss it standardizes.
- **HPS `red~stem` in word glosses** (maintainer 2026-11-27, HPS gloss abbreviations page JmCfWcQZsGwM2UE9KXM1dL,
  card b1: "Apply, tests first"): `~` is a separator in the HPS rules file (Leipzig Rule 10), so `red~being` → `RED~being`
  like the morpheme glosses. 1,188 word glosses; 4 also convert a ruled code behind the `~` (`red~remove` → `RED~REV`,
  `red~past.era` → `RED~PST.era` ×2, `red~af` → `RED~AV`).
- **Pronouns as person-number labels** (maintainer 2026-11-27, chat: "I prefer 2SG and 2PL to you.SG and you.PL. Same for
  1SG and 1PL and 3SG and 3PL. Can we apply anywhere we've standardized differently so far?"; pronoun glosses page
  NSfDfqWnj1j6R3vhD2ei3x: p1 short codes "Apply", p2 RauDong "Apply", p4 English words "Otherwise approved", p6 Chinese
  tiers "Apply", p7 and p8 "Agree", round 2 p3b "Periods: 1PL.INCL / 1PL.EXCL (Recommended)" and t1 "Yes, add it, tests
  first"). 20,051 standard glosses in 15 corpora: 1S/2S/3S/1P/2P/3P → 1SG/…/3PL (NTU, Amis-Pa-Verbs, Huteson-Rukai);
  RauDong 3.S → 3SG (ATOMS→, new rule); clusivity → 1PL.INCL / 1PL.EXCL (NTU 1P(IN)/1PI, ILCAA 1INCL, Wild-Lehmann
  1PI/1PE, Naomi-Tsukida 1PLIN/1PLEX, HPS we(inc)/we(exc), Chinese 含/除/包含式/排除); English pronoun words in HPS, Wakelin and
  Li-Conjunction-Thao (where they gloss pronoun forms); 我/你/他/她/我們/你們/他們/咱們 in 7 Chinese tiers; HPS 3rd.pers → 3.
  Pronouns inside a lexical gloss stay words (thank.you). Left as words: see Open, "Pronouns left as words".

- **Tsou NAF/非主焦 and NAV — the preverbal auxiliaries (i, o, os, oho)** (resolved 2026-11-12, entry moved
  2026-11-26). RULED (maintainer 2026-11-12): "Sounds like NAF->NAF. This is how grammar and our sources handle
  auxiliaries for Tsou. This should be explained in our dictionary." (registered in `supplementary_codes.tsv`).
  Until 2026-11-26 the Atayal-only rule `NAF&-i → OV` also matched the Tsou auxiliary morpheme *i*, turning 305 of
  these words into OV; it is now scoped to Atayal. On 2026-11-26 all 443 Tsou words whose NTU English label is NAF
  or NAV read NAF on the English standard tier: 415 labelled AUX by NTU, 5 i-si/i-he auxiliaries without the AUX
  label, and 23 words with adverbial meanings (na'na 'very' ×7, aka 'always' ×3, …), whose status is open on the
  2026-11-26 Tsou voice-gloss audit page.
- **HPS (inc)/(exc), (name)/(place); NTU IN/EX, 包含/排除; Yedda ligature** (resolved 2026-11-16, unvoiced-verbs
  audit round 8): HPS inc → INCL ("INCL (Leipzig; nothing to register)"), exc → EXCL ("Yes, exc → EXCL
  (Leipzig)"), whole-gloss (name)/(place) → PN ("A: standard tier → PN; original unchanged"); NTU IN → INCL for
  Rukai and #IN for Kanakanavu, EX → EXCL, 包含/包含式 → INCL, 排除/排除式 → EXCL ("Approved EXCEPT for the -in/=en
  suffix in Kanakanavu, which should be glossed as #IN."); Yedda ligature and whole-gloss ligature (LIG) → LNK
  ("LNK, as ruled on 2026-11-11 (no new code)").
- **2 NTU word glosses stayed Rule 4** (`-carry.PV` / `-帶.PV`, `<UNCLEAR/>` child; resolved 2026-11-16): the
  standard tier was rebuilt from scratch, which converts them (`-carry(PV)`).
- **356 NTU standard glosses still read 主事焦點/受事焦點** (Grammar/Kanakanavu 145, Grammar/Seediq 211; labels
  inside angle brackets, missed by PR #351; resolved 2026-11-16, maintainer: "Yes, fix them in the same PR").

- **V122 counted Rule 7 parentheses** (opened 2026-11-15, resolved 2026-11-16): the SOFT rule
  parens_slashes_anywhere flagged every `see(AV)` (NTU 4,687 → 50,969 findings). Ruling (maintainer,
  2026-11-16): "exempt any gloss registered gloss code (including Leipzig codes) found inside parentheses when
  there is also other content in the gloss". V122 now skips such parentheses in word and morpheme glosses
  (codes from `leipzig_codes.tsv` and RULED rows of `supplementary_codes.tsv`). The 12 Chang glosses
  `他(屬格)` / `你(屬格)` stay flagged until 屬格 (UNDECIDED, proposed → GEN) is ruled.

- **Tsou 予格 ×1 (teoteai-neni) — UNDECIDED, on the todo list (maintainer 2026-11-18:
  "The lone 予格 token should be UNDECIDED and go on our todo list.").** The zho label
  予格 sits on the benefactive voice suffix -neni; the eng twin BF converts to OV (4th-voice
  ruling), so the standard tiers currently disagree on this one morpheme (zho 予格 verbatim,
  eng OV). The 予格 row stays UNDECIDED with its Saisiyat→DAT override; nothing fires for Tsou.
