# Orthography profiles

`QC/utilities/add_phonology.py` reads one source profile from
`Orthographies/<profile>/<Language>.tsv`. Each TSV uses the same shape as the
official tables: `letter` contains the source grapheme and the language
or dialect columns contain its phonological value. The utility matches the
longest source grapheme first and maps each input grapheme once. Unknown
characters become `*` so incomplete profiles remain visible during QC.

Profiles can include an ordered `<Language>.rules.tsv` sidecar with these
columns:

| Column | Meaning |
|---|---|
| `pattern` | Python regular expression applied to the mapped phonology |
| `replacement` | Literal replacement text |
| `description` | Short explanation of the source rule |
| `dialect` | Optional. Dialect(s) the rule applies to (see below) |

Rules run after the unconditional TSV mappings. They are for documented,
deterministic context rules only. Lexical, stress, and morphological rules
that cannot be inferred from the written form stay in the development
repository for expert review.

The optional `dialect` column scopes a rule to particular dialects, matched
against the raw `dialect` attribute of the `<TEXT>` element (the same value the
mapping columns resolve against). Its semantics mirror the mapping columns'
dialect/default fallback:

- a blank cell — or omitting the column entirely — makes the rule **universal**
  (applies to every dialect);
- one or more comma-separated dialect names — the rule applies only to those
  dialects;
- the literal token `default` — the rule is the **fallback**, applied only to
  dialects that no rule names explicitly, so a named dialect (e.g. Truku, which
  has its own Seediq phonotactics) takes its own rules instead of the fallback.

The reviewed source profiles below centralize mappings that were previously
implemented in individual corpus repositories. Their Basecamp comment IDs
record the review evidence used to build them.

| Profile | Language | Review evidence | Boundary |
|---|---|---|---|
| `StacyHuang` | Yami | 10126284987 | Proper-name capitalization is not reproduced in PHON. |
| `Pgagu` | Seediq | 10130865408 | Punctuation is not treated as an undocumented glottal stop. |
| `TaiwanNandao` | Amis | 10129926256 | Stress-conditioned schwa needs lexical stress data. |
| `TaiwanNandao` | Rukai | 10129032684 | The supplied OCR corpus was the wrong source, so this profile is table-reviewed only. |
| `TaiwanNandao` | Puyuma | 10141444256 | Penultimate schwa needs syllable and stress analysis. |
| `TaiwanNandao` | Paiwan | 10155208202 | Verb-class final `i` needs lexical information. |
| `TaiwanNandao` | Seediq | 10155470797 | Implements the reviewed source mappings without corpus-specific overrides. |
| `TaiwanNandao` | Kavalan | 10135905572 | Implements the reviewed uvular and glide context rules. Chang (2000), *Kavalan reference grammar*, in the same 台灣南島語言 series; it writes `r` for the flap [ɾ] and `l` for the lateral fricative, and `Kavalan_TaiwanNandao_113.tsv` converts them to Ortho113's `l` and `d`. |
| `Huang` | Bunun | 10131205489 | Implements the documented Glide source mappings and context rules. |
| `Li` | Rukai | 10136983267 | Preserves case-sensitive source distinctions such as `T` and `t`. |
| `Cauquelin` | Puyuma | 10145149843 | No source-to-Ortho113 conversion is asserted for unresolved vowel correspondences. |
| `Tsuchida` | Pazeh | 10150746084 | Produces original PHON; no Ortho113 Pazeh table currently exists. |
| `Ochiai` | Seediq | 10152216849 | Implements the reviewed source mappings and conversion table. |
| `Tsukida` | Seediq | Maintainer approval 2026-11-07, port-audit decision page (card t150-scheme: "Approve the Tsukida scheme (own PR) + the README sentence") | Tsukida (2014), *Correlative clauses in Seediq*: Ortho113's DeluValley letters, except that she writes `ŋ` for `ng` and an apostrophe read as ʔ. The conversion table maps `ŋ → ng` and deletes `'`, for which Ortho113 has no letter. The schwa `e` she writes where DeluValley teaching materials write none is not converted: which ones those materials drop is not a letter rule. |
| `Asai2026` | Kanakanavu | Madeline Boese review (c and s palatalize before i) | The original tier of Asai et al. (2026) *Kanakanavu texts*: IPA letters ʔ ŋ ə, with `l` and `r` distinct. Capital letters are lower-cased in PHON. |
| `Ferrell/<Village>` (8 profiles) | Paiwan | Ferrell (1982), *Paiwan dictionary*, pp. 4–5: the table of village pronunciations of Kulalau `q`, `k`, `l`, `r` and `ḍ`. Maintainer, 2026-12-01: "make new orthography tables in orthography/Ferrell that are specific to specific villages and use those to generate the original PHON for the corresponding stories" | Each is `Ferrell/Paiwan.tsv` with the village's values for those five letters; `[x\|y]` where Ferrell gives both sounds. Used only for the original PHON of the One Hundred Paiwan Texts told in that village (`Corpora/HundredPaiwanStories/CodeAndDocs/data/village_orthographies.tsv`). |

Tsuchida's Saisiyat source supplies bracketed phonology directly rather than
deriving it from FORM. Keep that source PHON with
`--preserve-existing-original`. `Saisiyat_Tsuchida_113.tsv` remains available
for standardizing its written form.

# Ortho113Liberal

## Amis

Identical to Ortho113 except that all dialects can use either `o` or `u` to refer to the same phoneme. This orthography is used by ePark. 

# Ferrell

Ferrell does not use `o` since it is the same phoneme as `u`. However, Ortho113 does. This cannot be straightforwardly standardized.

WARNING: The normal code will replace all question marks with glottal stops, even if it's actual punctuation. For 100 Paiwan Texts, I wrote a fix_ferrell.py script to try to mostly fix this.

ts	-> c

ḍ ->	dr

ɫ ->	lj

? -> '

Note about glottal stops, from the text: Phoneme q is manifested in
some dialects as a glottal stop, and in others as a backed-k [k] and in texts 095-098, where
some forms are found with the [?] glottal stop phoneme in the text, this symbol is replaced
in the glosses with k, because that is the phoneme that occurs in these same morphemes in
all other locations in the texts. An exception to this is the borrowed form ?aming, which
always occurs with the actual phonetic glottal stop, and so it is glossed as qaming. The
digraph ng represents the velar nasal [n], is a lateral affricate, r is a trilled approximate,
and d is a retroflexed alveolar plosive.

# Church

## Amis

Doesn't distinguish between dialects. 

Does not distinguish /f/, /b/, or /v/. All are written as `f`. This is currently not addressed.

## Rukai

In Wutai and Eastern, phonemes /z/ and /r/ and /ʈ/ are not written.

For Maolin, `d` is ambiguous between /ð/ and /d/. In conversion, we leave as /d/. Thus /ð/ never gets written. Similarly, `e` could be /e/ or /ə/. We leave it in conversion as `e`. Similarly, `y` could be /ɨ/ or /j/. We leave it as `y` in conversion.

For Dona, `z` is ambiguous between /z/ and /ð/. For now, we do the conversions assuming it is /ð/. 

Dona and Wanshan do not distinguish /u/ from /o/ in the orthography, whereas Ortho113 does. There is nothing to be done about this for now.

## Atayal

No specific way to write n_g, so this cannot be recovered easily.

## Seediq

"Literating Formosan" and Ortho113 both list `j` as being a 舌尖塞擦音(濁). However, the former gives the IPA as /ɖʐ/ and the latter as /ɟ/ (not /ɟ/, which is something else entirely).

# Folk

Some orthographies are listed in 李台元. (2016). 台灣原住民族語言的書面化歷程. 政大出版社 as being "folk". This is probably explained somewhere, but the book is entirely in Chinese, so no one on the team has read it thoroughly yet

## Puyuma

Only Zhiben dialect is included.

### Conversion

The folk orthography has `d`->/d/, `z`->/ð/. Ortho94 lists `d`->/d/, `z`->/z/. Ortho113 notes that the pronunciation of `d` varies and that after discussion, they decided on `d`->/ð/. They do not mention how they arrived at `z`->/z/. 

For the time being, we decided to do `z`->`z`, `d`->`d`. This means nothing gets converted to `z`. We'll see how that goes...

## Tsou
### Conversion

There are some small phonetic differences. But in terms of orthography, the main difference is there is no corresponding letter for `r`. So in conversion, there's no way of getting these letters. 

# MinEd

The Ministry of Education released standards for some languages and dialects some years before Ortho94. 

## Amis

Doesn't distinguish between dialects. 

Not clear if it reliably distinguishes between /f/, /b/, or /v/. It appears that `f`, `b`, and `v` are all used, but not clear if they are interchangeable.

## Puyuma

### Conversion

Many of the same issues come up as did for Folk. Specifically, nothing ever gets converted to `z`.


## Bunun

#### Conversion

The Ministry of Education orthography did not mark glottal slops or /q/, so these won't get translated into the standard.

## Tsou

### Conversion

There are some small phonetic differences. As with Folk, there is no corresponding letter for `r`, probably because the phoneme is not used in some regions. Conversely, there is a letter `w` for /w/, which does not correspond to anything in Ortho113. For the time being, we are translating it into `y`, which is the only other glide, but that is just a guess.

## Kanakanavu

### Conversion

MinEd distinguishes `r` and `l`, which are combined into `r` in Ortho113.

MinEd does not distinguish `o` from `u`, which are distinguished in Ortho113. There is no straightforward way of doing that conversion, though, so for the time being, we do not.

## Rukai

The /z/ phoneme is only written in Dona.

In Wutai phoneme /ʈ/ are not written.

For Maolin, `e` could be /e/ or /ə/. We leave it in conversion as `e`.

For Dona, `z` is ambiguous between /z/ and /ð/. For now, we do the conversions assuming it is /ð/. 

Dona and Wanshan do not distinguish /u/ from /o/ in the orthography, whereas Ortho113 does. There is nothing to be done about this for now.

# Ortho94

The orthography released in ROC year 94

## Amis

The letter `f` can be pronounced as /b/, /v/, or /f/, depending on dialect. Not much information is provided, beyond that /b/ is more common in the north and /f/ is more common in the south. We set Nanshi Amis to use /b/ and all others to use /f/.

The letter `d` similarly has three pronunciations (which use non-standard characters that were hard to copy into this document). Not much information is provided, beyond that /d/ is more common in the north and /ɬ/ is more common in the south. We set Nanshi Amis to use /d/ and all others to use /ɬ/.

## Atayal

Does not use `_` as a vowel, which was added in Ortho113. This cannot be easily recovered.

## Paiwan

No notes

## Bunun

They note that `-` is often used as a syllable separator. This is removed when converting to IPA. Later in Ortho113, it is noted that `-` was sometimes used instead of ''' for glottal stops. Which we can't do much about easily.  

There are nine diphthongs in the five Bunun dialects: ai, au, ia, iu, ua, ui, aa, uu, ii. However, the orthography doesn't say what phonemes are involved, so we treat them (for now) as if they are not dipthongs. 

## Puyuma

The /ts/ sound represented by the letter 'c' appears only in Jianhu; in other dialects, the letter 'c' is only used in loanwords, for example, in the word ciwcika ‘cross’. As a result, for simplicity, we do not list `c` as available for the other dialects.

### Conversion

Conversion is straightforward. Ortho113 changed some pronunciations and which dialects have which characters, but that will not cause problems.

However, Ortho113 added `ll`. There's no obvious way to add that in retroactively. 

## Rukai

Maolin uses `_` to distinguish consonant clusters like /dr/. This should be handled in the table.

## Saisiyat

The voiceless dental fricative /s/ and the voiced dental fricative /z/ in the Da'ai and Donghe dialects represent two different phonetic values. Because these are not officially recognized dialects, we abuse the ~ notation.

### Conversion

No issues.

## Tsou

Ortho94 included two additional dialects (Kanakanafu, Shaalua) which were deleted in Ortho113. We don't record them in the table for the time being.

In Tsou writing, the central high labial vowel [ɨ] is primarily written as 'ʉ', except in cases where the letter cannot be typed, in which case it is replaced by 'x'.

## Yami

No notes.

### Conversion

No issues

## Kavalan

No notes.

### Conversion

No issues

## Sakizaya

The notes say: "The letter 'f' represents three pronunciations depending on the region: [b, v, f]. Generally speaking, the closer to a northern dialect, the more likely 'f' is to represent the [b] sound; the closer to a southern dialect, the more likely it is to represent the [f] sound." However, it looks like this was later standardized to /b/, so for simplicity, we use that phoneme only.

The notes say: "The letter 'd' represents three pronunciations depending on the region: [d, ð, ɬ]. Generally speaking, the closer to a northern dialect, the more likely 'd' is to represent the [d] sound; the closer to a southern dialect, the more likely it is to represent the [ɬ] sound." Again, this appears to have then been standardized to /d/, so we use that.

# Ortho113

Revision to Ortho94, released in ROC year 113

## Amis

THe notes from Ortho94 still apply.

### Nanshi

There is now a separate orthography for Nanshi Amis, since they were unable to agree with the others.

## Atayal

Similar to Ortho94, though some phonemes have been refined. 

Notes that `n_g` is used to distinguish `n`+`g` from `ng`. This is handled by adding an orthographic form `n_g` in the chart.

By itself, `_` can be used for /ə/. The phonology utility's longest-grapheme matching handles `n_g` before the shorter `_` automatically.

The mid-vowels [e] and [o] vary within different Atayal language sub-species. For example, most tribes of the Saikaolik Atayal language use the written characters "e" and "o", but in some areas, such as Taoshan Village in Wufeng Township, Hsinchu County, the Saikaolik Atayal native vocabulary does not use the written characters "e" and "o".

## Paiwan

Notes that in Majia Township and some tribes in Taiwu Township, there is a phenomenon of replacing [s] with [h], for example, [tisun].

Also notes that `o` continues to be used in spelling some loanwords and function words, though no such phoneme exists distinct from /u/.

## Bunun

Similar to the Ortho94, but with more special spelling rules involving `c` and `s`.

The documentation states that `-` used to represent a glottal stop, but I haven't seen any such orthographies yet. Now it is used to specify syllable boundaries.

## Puyuma

No additional notes beyond what is in Ortho94.

## Rukai

In Wanshan Rukai, if a word contains the ancient alveolar trill [r] which has been transformed into the voiceless glottal fricative [h] through phonetic variation, it is not mandatory for contemporary users to pronounce this sound. In formal teaching materials, it can be presented side-by-side or as an annotation; in formal situations concerning rights, both methods are correct.

A major change from Ortho94 is that many cases where a letter was marked as not used in a particular dialect, it is now marked as used for loan words. In cases where every dialect uses the letter as either part of the native orthography or for loan words, we include it in the table.

## Saisiyat

`:` has complex uses and should be left in place. This renders the IPA nonstandard.

## Tsou

In Tsou writing, the central high labial vowel [ɨ] is primarily written as 'ʉ', except in cases where the letter cannot be typed, in which case it is replaced by 'x'.

## Yami

The `'` was dropped from the official orthography but still retained for use. So we leave it in the table.

The letter v was originally a voiced labiodental fricative [v]. Younger generations have gradually replaced it with the voiceless labiodental fricative [f], hence its IPA symbol on the consonant table is [f]. However, the [v] sound is still heard in the Lang Island tribe.

For loanwords, `s` can be pronounced /s/.

## Thao

There are 9 dipthongs, but their pronunciation is not explained.

## Kavalan

The pronunciation of the letter z varies regionally. In Hualien, it is a voiced alveolar fricative [z], while in Taitung, it is primarily a trilled alveolar [r].

According to the *Kavalan Dictionary* co-authored by Li Rengui and Tu Tianzhi (2006:3), when *d* appears before a vowel, it is pronounced as either a voiced alveolar plosive [d] or a voiced interdental fricative [ð]. If it appears at the end of a word, it is pronounced as a voiced lateral alveolar fricative [ɮ].

When the high front vowel [i] is in the same syllable as either a voiced uvular fricative [ʁ] or a voiceless uvular plosive [q], it is consistently pronounced as the front mid vowel [e]. Since no minimal pair of [i] and [e] has been found, and the occurrence of [i] and [e] can be predicted according to phonological rules, [i] and [e] are considered appositives, and the letter *i* is used to represent both vowels.

When the high back vowel [u] is in the same syllable as the voiced uvular fricative [ʁ] or the voiceless uvular stop [q], it is always pronounced as the back mid vowel [o]. Since no minimal pair of [u] and [o] has been found, and the occurrence of [u] and [o] can be predicted according to phonological rules, [u] and [o] are considered appositives and uniformly represented by the letter u.


## Truku

When the letter g appears at the end of a word, if it is preceded by the vowel i, it glides to [j]. If it is preceded by the vowel a or u, it glides to [w].

Currently, the function of glottal stops is expressed by repeatedly writing the central vowel ee; therefore, it has been decided not to add glottal stop letters, e.g., mkeekan (fight), beeba (sore).

High vowels [i] and [u] before and after the letters h and q cause the vowels to drop, becoming the central vowels [e] and [o] respectively. This is not included in the table.

## Seediq

Wasn't sure what was intended by this note, so it is not handled: "The final diphthong ay [aj] in Dudas and Delugh Seediq corresponds to the front mid-vowel e [e] in Degudaya Seediq, and the final diphthong aw [aw] in Dudas and Delugh Seediq corresponds to the back mid-vowel o [o] in Degudaya Seediq." Sounds like they are describing phonemic changes between the dialects, not spelling rules.

## Sakizaya

From the notes: In Sakihaya, the use of the letter 'z' sometimes corresponds to the letter 'd'. For example, zazan ("road"), izaw ("have/be there"), tayza ("go"), and mahiza ("like this") correspond to dadan ("road"), idaw ("have/be there"), tayda ("go"), and mahida ("like this"), respectively.

`f` has been replaced with `b`.

`r` is now `l`

## Saaroa

Main difference appears to be that `e` was dropped, along with the corresponding phoneme. Instead, there is `ʉ`, representing /ɨ/.

## Kanakanavu

The `r` now covers both /r/ and /ɾ/ (the `l` was dropped).

There is `ʉ`, representing /ɨ/.

The `e` now only has an /e/ sound (the /ə/ is no longer indicated).


# Bible

## Paiwan

According to the text of Ortho94, Paiwan bible scripts do not distinguish:

* `dr` from `r`
* `tj` from `t`
* `dj` from `d`
* `dl` from `l`
