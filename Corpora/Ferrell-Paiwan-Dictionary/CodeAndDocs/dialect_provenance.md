# Where Ferrell's Paiwan data come from, and why the files carry the dialect labels they do

Research notes. These notes explain the `dialect` attribute on each XML file (set in `corpus_config.json`) and record the evidence behind it.

How each source was read:
- **[read]**: text extracted and read directly.
- **[helper]**: a helper agent fetched the page and quoted it; not opened directly.
- **[inference]**: reasoning, not stated by any source.

## Summary

| File(s) | Ferrell's mark | Variety | Label | Why |
|---|---|---|---|---|
| `Ferrell_Dictionary_Central.xml`, `Ferrell_Dictionary_Phrases_Central.xml`, `Ferrell_Sketch_Sentences.xml` | unmarked | Kulalao (古樓, Kuljaljau) | `Central` | 古樓村 is in Laiyi Township (來義鄉), which the official scheme assigns to 中排灣 |
| `Ferrell_Dictionary_Eastern.xml` | T | the original dialect of Tjuabar (土坂村, Daren Township) | `Eastern` | Daren Township is officially 東排灣. Ferrell says this dialect is close to Tjavuaɫi (太麻里/大王村, also 東排灣) |
| `Ferrell_Dictionary_Southern.xml`, `Ferrell_Dictionary_Phrases_Southern.xml` | Q | southern forms, esp. Tjuaqatsiɫay, via Ogawa | `Southern` | 牡丹鄉 is 南排灣 in every source |
| `Ferrell_Dictionary_Northern.xml` | W, where the definition names Tjimul | Tjimul (三地) | `Northern` | 三地門鄉 is 北排灣 in every source; four entries (`source/dialect_overrides.tsv`) |
| `Ferrell_Dictionary_Unknown.xml`, `Ferrell_Dictionary_Phrases_Unknown.xml` | W, OD | western forms (Whitehorn); other dialects | `unknown` | no single place; see "Why W and OD are unknown" below |

There is one file per dialect label, not one per mark. In the two `unknown` files every FORM and TRANSL names Ferrell's mark in its `subdialect` attribute (`W`, `OD`). A line printed with the marks of two dialects (for example T/Q) is one record in each file.

**Why W and OD are unknown.**
- **W** is Whitehorn's "western Paiwan forms" (p.x). "Western" is not one of the four official dialects and names no village, so the forms cannot be mapped to a township. This is the same reasoning as the maintainer's ruling on the Whitehorn Collection, 2026-09-07: "Northwestern should be unknown because that's not an actual dialect."
- **OD** is "forms from dialects other than Kulalao" (p.x): several dialects under one mark, none named.

Ferrell marks every entry by source (Plan and Abbreviations, p.x): "All unmarked entries in the Paiwan-English dictionary were elicited and checked by myself in the Kulalao [kulalau] dialect". W, OD, Q and T mark the rest. So the labels do not depend on where any one informant lived.

## The places

**Kulalao.** Ferrell §1.1, p.2: before the Japanese dispersed it in the 1930s, it was "The largest Paiwan village … over 1600 inhabitants".
- **Old Kulalao** is 舊古樓 (Kuljaljau), the abandoned site on the south-east slope of Mount Wuwei, about 1,150 m, Laiyi Township, Pingtung. Its Japanese-era name was 坤林樓社. [read: archived trail-guide page, Wayback snapshot of 6 Mar 2026; helper: encyclopedia]
- **"New Kulalao" (Ku-lou Ts'un)** is 古樓村, Laiyi Township, Pingtung. The encyclopedia dates the last move from the old site to 1957 [helper: 臺灣原住民族事典, 古樓部落 entry]. Ng 2024 fn. 5 gives "(New) Kuljaljau in 1954 (Gulou village in Pingtung County)" [read].

**Tjuabar** (Ferrell lived there 1969–70) is 土坂村, Daren Township (達仁鄉), Taitung.
- The dictionary's own glosses equate it with T'u-pan/Tupan: *se-Tjuabar* "a person from T'u-pan".
- The name 土坂 was made from *tjuabar* in 1946. [helper: 土坂部落 entry]
- Lee 2011's map labels it "16. Tuban/ Tjuabar". [read]

**Tjariḍik**, Ferrell's other Tjuabar dialect (group B3), is 大谷 (tjarilik, 大里力社). Its people were moved to 森永村, Daren Township, in 1953, and some went to 土坂. [helper: 森永部落 entry; read: Lee 2011 p.3, "The villagers of Morinaga are mostly from the old village Tjari·ik"]

## How Kulalao speakers came to Tjuabar

- **Japanese era:** the government pushed Kuljaljau's people toward Taimali and Daren townships "in order to divide the tribe". [read: archived trail page]
- **1926 onward:** some Kuljaljau families moved to the upper Jinlun River. This is the origin of 新興村 in Jinfeng Township. [helper]
- **1935–1942:** Kuljaljau families under the Radan/Ladan house settled at Tjuabar (東高社). The sources give different years:
  - 1935: three groups brought by chief 包春琴
  - "1940 (昭和14年)": about 45 households and 260 people. Shōwa 14 is 1939, so the entry contradicts itself.
  - 1942: the arrival at 東高社

  [helper: 古樓部落 and 土坂部落 entries]
- **Ng 2024** (fn. 5) [read]: "Kuljaljau speakers who once lived in Old Kuljaljau were relocated to three places during different periods: Tjuabar in 1942–1943 (now the Tuban village in Taitung County), Takamimura from the 1950s until 1961 (part of the Nanhe village in Pingtung County), and (New) Kuljaljau in 1954 (Gulou village in Pingtung County)." Takamimura is 高見, the encyclopedia's fourth wave.
- **1953:** the 大谷 people (Tjariḍik) were moved to 森永 and some to 土坂.

So Ferrell's three dialects at Tjuabar match its arrivals: Kulalao (1935–42), Tjariḍik (1953), and the original Tjuabar residents. [inference]

## Ho 1978's "Tjuabar" is also Kulalao

Three sources say Ho's (1978) "Tjuabar" dialect is Kulalao speech. All three cite Ho's own p.566:
- Ng 2024, fn. 2 [read]: "'Tjuabar' actually refers to the Kuljaljau dialect spoken in Tjuabar (Ho 1978, p. 566, f.n. 5)".
- Lee 2011, p.7 [read]: "given that Ho's Tjuabar informant came from Ku·a·au (Ho 1978: 566), this probably explains the reason why Tjuabar is the most conservative." The extraction dropped the special lateral letters; "·" marks each gap.
- Chang 2006, *A Reference Grammar of Paiwan* (ANU thesis), printed p.7 [read]: "Although the tjuabar dialect that he investigated is spoken in Tajen Township of Taitung County, it was originally from kulalau village in Laiyi Township of Pingtung County, which is a Central Paiwan dialect."

Consequence: no published linguistic description of the original Tjuabar dialect has been found, apart from Ferrell's T entries (the `Eastern` file). Lee 2011 did not survey 土坂. Ng 2024 describes Kuljaljau as spoken in Tjuabar. [inference from the sources checked]

## Where Ferrell did the fieldwork, and with whom

Ng 2024 (acknowledgments) [read]: "Dr. Raleigh Ferrell (1933–2019), who did fieldwork in Tjuabar between 1968 and 1970 with his assistant Drungdrung a Tjakisuvung (Chen-kuei Chu)". This matches the preface's assistant "Ti Sa Ḍungḍung ('Utjung') i Tjakisuvung", from the house that "made me a member of his family". Ng's consultant for her own chapter is the same Drungdrung, from 2019 onward. Her main examples are Kuljaljau stories recorded in Tjuabar (Hu 2011).

So Ferrell's Kulalao data were gathered in Tjuabar (土坂), from the Kuljaljau group that moved there in 1942–43. The labels are unaffected: unmarked entries are still Kulalao speech. [read; the reading of "Ḍungḍung" as Drungdrung is an inference from the matching names and house]

## The official labels versus the linguistics

**The four labels.** Ng 2024 (p.2) [read]: the four-way split "has been officially adopted in the Indigenous Language Proficiency Examination since 2001" and "is based on the impression of native speakers (cf. Chu 2017, p. 21, f.n. 2) rather than linguistic evidence".

**No official township list has been found.** Two secondary sources assign whole townships, and they disagree about 泰武 and 春日:
- **The klokah lesson.** On 族語E樂園 (klokah.tw, run by the 財團法人原住民族語言研究發展基金會, ILRDF): lesson 03, "kai nua se paiwan 排灣族的語言", in the self-compiled teaching series "文化篇-北排灣語的自編教材". It is a Paiwan reading text with a Chinese translation, not a government document. https://web.klokah.tw/text/read.php?tid=25644. [read: Paiwan text; helper: Chinese translation] It names the villages behind each group:
  - *seviri* (north): Tjimur, Makazayazaya, Kulaljuc
  - *sekaledep* (central): Tjaljakavus, Kasuga
  - *senavalj* (south): Malipa, Sinvaudjan
  - *sekacedas* (east): Ansu, Kaqaluan, Taimali, Kanarung

  These are the township seats 三地門, 瑪家, 泰武 / 來義, 春日 / 獅子?, 牡丹 / 達仁, 金峰, 太麻里, 大武. [inference for the place matches]
- **A Ministry of Education site (本土語言資源網)**, seen only in a search-result summary (not opened), gives the same North list: 三地門, 瑪家, 泰武.
- **張秀絹 (Chang), 排灣語語法概論**, §1.1, PDF pp.25–26 [read]. It describes the administrative division as "台灣目前比較常見的方式" (the most common way in Taiwan today). Its list: "三地門鄉、瑪家鄉和泰武鄉是北排灣；來義鄉是中排灣；獅子鄉、春日鄉和牡丹鄉是南排灣；而臺東縣太麻里鄉、大武鄉、金峰鄉和達仁鄉是東排灣". Its footnote 2 adds: "有些人把泰武鄉也歸為中排灣" (some people also put 泰武 in Central).
- **臺灣原住民族事典** village entries [helper].

| Township | klokah lesson | Chang 語法概論 | Encyclopedia |
|---|---|---|---|
| 三地門, 瑪家 | North | North | North (every entry read) |
| 泰武 | **North** | **North** (fn.: some say Central) | **Central** (8 of 8 entries, e.g. 佳平, 萬安, 平和) |
| 來義 | Central | Central | Central |
| 春日 | **Central** | **South** | **South** (6 of 6 entries, e.g. 力里, 七佳, 士文) |
| 獅子, 牡丹 | South | South | South |
| 達仁, 金峰, 太麻里, 大武 | East | East | East |

None of the three splits a township. Chang also gives a counter-example to township labelling (same page): 平和 in 泰武 has the uvular /r/ of 石門 in 牡丹 (South), and 森永 in 達仁 differs from Taimali in its /l/. Hong 2018 sides with the klokah lesson on these two: his "A7.2 中排灣方言片" is 來義 plus northern 春日 (the 力力 river), and he puts 泰武 in "A7.1 北排灣方言片". [read] None of the Ferrell files depend on this disagreement. The Kulalao files are in 來義 and the T file is in 達仁, which both sources label the same way. The village entries follow their township even for villages founded by migrants from 古樓 (新興, 土坂). [helper]

**What linguists say:**
- **Lee 2011** (pp.1–2, 15, 18) [read]:
  - Calls the official "Eastern Paiwan" grouping "the most linguistically improper", because Taitung Paiwan came from the north, centre and south of the west.
  - Of the Taitung varieties, groups 新香蘭 with Ho's Tjuabar as the most conservative.
  - Suggests 新香蘭's speakers may be of Kulalao origin.
- **Hong 2018** (pp.57–59, 73–75) [read]:
  - Puts 古樓 in a "Southern Highland" dialect group, which he equates with Lee's "central" group.
  - Describes Daren Township as mainly Highland dialect.
  - Does not name 土坂.
- **Kadrangian 2024** [read]: says no basis was ever given for the four exam labels, and that there was traditionally no "Central Paiwan" region.

**A two-word check.** These are the official word lists in our ePark corpus (the word lists for the four Paiwan dialects), compared with this corpus's Kulalao files. [read]

| Gloss | Official East | Official Central | Ferrell Kulalao |
|---|---|---|---|
| sun | qadaw | qadav | qadaw (90 hits); -v- only before a suffix, e.g. kaɫa-qadav-an |
| fish | ciqaw | ciqav | ciqaw (8 hits; ciqav 0) |

On these two words Kulalao sides with the official East list. Two words are not evidence of anything general. We keep `Central` for Kulalao because the labels are official and follow township, not linguistic subgrouping.

## Ferrell's dialect table matched to today's places

Matches come from zh-Wikipedia footnotes [helper] unless marked. "Label" is the official label for the township.

| Ferrell | Group | Today | Township, county | Label |
|---|---|---|---|---|
| Kuɫaɫau | A1 | 古樓村 (old site 舊古樓) | 來義鄉, 屏東 | Central |
| Kapaiwanan (Su-Paiwan) | A1 | 筏灣, moved to 新排灣村 [read: Hong 2018] | 瑪家鄉, 屏東 | North |
| Tjuaqatsiɫay (Kachirai) | A1 | 石門村 | 牡丹鄉, 屏東 | South |
| Ɫarəkrək | A2 | 力里村 | 春日鄉, 屏東 | **South** (maintainer decision 2026-11-30; Chang, the encyclopedia, and the scholar's grouping below). The klokah lesson says Central |
| Patjavaɫ | A2 | 大鳥村 | 大武鄉, 臺東 | East |
| Tjukuvuɫ | B1 | 德文 | 三地門鄉, 屏東 | North |
| Kaviangan | B1 | 佳平村 | 泰武鄉, 屏東 | **Central** (maintainer decision 2026-12-01, "Both back to Central", following the scholar's grouping below and the encyclopedia). The klokah lesson and Chang say North |
| Tjaɫakavus | B2 | 來義村 | 來義鄉, 屏東 | Central |
| Makazayazaya | B2 | 瑪家 | 瑪家鄉, 屏東 | North |
| Tjariḍik | B3 | 森永村 (from 大谷) | 達仁鄉, 臺東 | East |
| Tjavuaɫi | B4 | 大王村 | 太麻里鄉, 臺東 | East |
| Tjakuvukuvuɫ | B4 | 舊內文社 | 獅子鄉, 屏東 | South |

**FormosanBank's township choices for Paiwan** (maintainer, 2026-11-30 and 2026-12-01): 泰武 = Central, 春日 = Southern. In HundredPaiwanStories this puts Kaviangan (texts 060–062) and Kazazaɫan (098), both 泰武鄉, in Central.

**A Paiwan scholar's grouping** (a native speaker and linguist; personal communication to the maintainer, 2026-12-01) of the villages in *One Hundred Paiwan Texts*:

| Label | Villages |
|---|---|
| Eastern | Tjauvaɫi (Tjavuaɫi), Patjavaɫ |
| Southern | Qatsiɫay, Tjakuvukuvuɫ, Ɫaleklek |
| Central | Kuɫaɫau, Tjaɫakavus, Kaviangan |
| Northern | Kapayuanan, Vaɫulu, Tjukuvuɫ |

It agrees with the encyclopedia on both disputed townships (Kaviangan in 泰武 is Central; Ɫaleklek in 春日 is Southern). Ɫaleklek is taken here to be Ferrell's Ɫarəkrək (力里村) [inference from the names]. [relayed by the maintainer]

## Open questions

- Where Ferrell's main informant lived is now mostly answered. Ng 2024 places Ferrell's fieldwork in Tjuabar, with Drungdrung a Tjakisuvung as his assistant. Ferrell's main informant, Ti Sa Tsudjuy "i Tjakisuvung", was of the same house. This does not affect the labels.
- Ho 1978 p.566 (fn. 5) has not been read directly; Lee, Chang and Ng all cite it.
- No official township-to-dialect list has been located. The klokah lesson, Chang's 語法概論 and the encyclopedia disagree on 泰武 and 春日. Decided for FormosanBank: 泰武 = Central, 春日 = Southern (see above).
- Ferrell 2009, "Notes on Paiwan subgroups and dialects" (manuscript, cited by Lee 2011), has not been located.

## Sources

- Lee, Amy Pei-jung 李佩容. 2011. 台東縣排灣族方言調查與比較研究 / *A Comparative Study on the Paiwan Dialects in Taitung Area*. NSC 99-2420-H-259-002-2R. Full text from GRB, https://www.grb.gov.tw/search/planDetail?id=1998707.
- Chang, Anna Hsiou-chuan. 2006. *A Reference Grammar of Paiwan*. PhD thesis, ANU.
- 洪惟仁 Hong Wei-jen. 2018. 論語言地理學的波傳模式與煙火模式. 臺灣語文研究 13.1. https://www.twlls.org.tw/Attachment/Journal/13.1-2.pdf
- 拉夫琅斯．卡拉雲漾. 2024. 透視排灣語支系方位分類之盲點. 原教界 118: 38–41. https://web.alcd.center/aew/150/chapter/3417
- 臺灣原住民族事典 village entries: 古樓部落, 土坂部落, 森永部落, 新興 Gadu and others. https://indigenapedia-alcd.nccu.edu.tw/
- Slate Houses of Old Gulou, archived. https://web.archive.org/web/20260306060210/https://trail.tacp.gov.tw/en/ExploringHistoricTrails/kunlunaohistorictrail/Attractions/388
- 族語E樂園 (ILRDF), 文化篇-北排灣語的自編教材, lesson 03 "kai nua se paiwan 排灣族的語言". https://web.klokah.tw/text/read.php?tid=25644
- 張秀絹. 排灣語語法概論 (台灣南島語言叢書).
- Ng, I-sin. 2024. Paiwan. Chapter 50 of a 2024 handbook of Formosan languages.
- Ho Dah-an 何大安. 1978. A Preliminary Comparative Study of Five Paiwan Dialects. BIHP 49.4: 565–681.
- A Paiwan scholar (native speaker and linguist). Personal communication to the maintainer, 2026-12-01: grouping of the *One Hundred Paiwan Texts* villages into the four labels.
