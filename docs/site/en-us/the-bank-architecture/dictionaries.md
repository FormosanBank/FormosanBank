---
icon: book-open
---

# Dictionaries

Several FormosanBank corpora are dictionaries or word lists. They use the same [XML format](formosanbank-xml-format.md) as ordinary texts, with a few additions, and they come with caveats that ordinary texts do not have. This page explains how dictionary data is organized and what to keep in mind when using it. The attributes themselves are defined on the [XML format page](formosanbank-xml-format.md#dictionaries-and-word-lists).

A dictionary in FormosanBank is a faithful record of what a source says. It is not a new analysis of the language. Where a source is inconsistent, incomplete, or unclear, the data usually is too, and this page says where.

***

## What counts as a dictionary

A dictionary file is one whose records are entries: a headword or derived form, with its definition. Such a file is marked `dictionary="yes"`. A source's example sentences are published separately, in an ordinary file, so one source often gives two kinds of file.

The dictionary corpora are:

| Corpus | Languages | Definitions in |
| --- | --- | --- |
| [ILRDF Dictionaries](corpora/ilrdf-dictionaries.md) | 16 languages | Mandarin |
| [Blust (2003) Thao Dictionary](corpora/blust-thao-dictionary.md) | Thao | English |
| Ferrell Paiwan Dictionary | Paiwan | English |
| [Safolu Amis Dictionary](corpora/safolu-amis-dictionary.md) | Amis | Mandarin |
| [Virginia Fey's Amis Dictionary](corpora/virginia-feys-amis-dictionary.md) | Amis | English, Mandarin |
| [Cuerq & Pourrias (2002) Amis–Chinese Dictionary](corpora/cuerq-pourrias-poinsot-amis-dictionary.md) | Amis, Sakizaya | Mandarin |
| [Glosbe](corpora/Glosbe.md) | Amis, Atayal, Saisiyat, Truku | English |

Two things are true of every one of them:

* **A set phrase can be a headword.** An entry is not always a single word.
* **By default, affixes are not entries.** A prefix, suffix or infix that a source lists as a headword is usually left out. See [Bound forms and affixes](#bound-forms-and-affixes).

***

## What an entry looks like

Each entry is one `<S>`. Its headword is in `<FORM>` and its definitions are in `<TRANSL>`.

```xml
<S id="sample_S2" original_root="qaɫa" standard_root="qalja" root_id="sample_S1">
    <FORM kindOf="original">ma-qaɫa</FORM>
    <FORM kindOf="standard">ma-qalja</FORM>
    <TRANSL xml:lang="eng">be a stranger</TRANSL>
    <TRANSL xml:lang="eng" ver="alt">be shy</TRANSL>
</S>
```

* **Several definitions** on one entry are the senses the source gives for that headword. All but the first are marked `ver="alt"`.
* **Several spellings** of one word are extra `<FORM>` elements on the same entry, also marked `ver="alt"`.
* **An entry can have no definition.** This happens when a source names a word as a root but never defines it, and when the only "definition" a source gave was a placeholder or a pointer to another entry.
* **Notes are not definitions.** Cross-references and remarks are in the `notes` attribute of the `<FORM>`. See [Notes and cross-references](#notes-and-cross-references).

***

## Roots

Many dictionaries say which root a word is built on. Where a source says so, the entry records it in three attributes: `original_root` (the root as the source spells it), `standard_root` (the same in the standard orthography) and `root_id` (the id of the root's own entry).

**The root is the source's claim.** FormosanBank does not segment words to find roots. If a dictionary does not name roots, its entries have no root attributes at all; Glosbe and Virginia Fey's dictionary are like this.

Sources name roots in different ways:

| Corpus | How the source names a root |
| --- | --- |
| ILRDF Dictionaries | a root field on each entry |
| Safolu Amis Dictionary | a stem field on each entry |
| Cuerq & Pourrias | the word printed before a dash at the start of a line: `'aca - mi'aca：買` |
| Blust; Ferrell | the root entry that a derived form is printed under |

Some things to know when you use roots:

* **Every root has a record.** When a source names a root that has no entry of its own, FormosanBank adds a record with the form and no definition, so that `root_id` always points somewhere.
* **Some entries are their own root.** In a dictionary that names roots, a headword the source files under no other word is treated as a root itself: its root attributes repeat its own form and id.
* **Some entries have no root at all.** The root attributes are optional, and an entry has none when the source's root for it could not be pinned down: for example, when the root the source names is spelled like several different entries, or when the entry was printed under an affix. In a dictionary that names no roots, no entry has them.
* **An entry can have several roots.** They are separated by commas in all three attributes. Usually this means the source itself lists the word under more than one root.
* **Same-spelled entries are never each other's root.**

### Glottal stops in roots

In many of these dictionaries, glottal stops are written inconsistently. The same root may appear with a glottal stop in one place and without it in another: a derived word may name its root as `aca` while the root's own headword is spelled `'aca`.

We have done our best to line these up, and we have been conservative about it. A root is linked to a headword that differs only by a glottal stop when the meanings show that they are the same word. Where that was not clear, the two were kept apart, and the root has its own record. As a result, some words that a linguist would treat as sharing one root appear here with different roots.

**We have not changed any spelling to make roots match.** An entry may say that its root is `aca` and point, through `root_id`, to a headword spelled `'aca`. To find all the words built on a root, follow `root_id`; do not compare the spellings.

### Capital letters in roots

The same kind of mismatch happens with capital letters. In the ILRDF Truku dictionary, for example, some ordinary headwords are capitalized (`Brah`, `Idas`) while the entries built on them name the root in lower case. There, a root is linked to its headword regardless of capitals. In the other dictionaries a capital letter is taken to make a different word, as in a place name.

***

## Combined and split entries

A dictionary often lists the same word more than once: at its alphabetical place and again under its root, or with and without a glottal stop. FormosanBank combines such entries into one only when it is clear that they are the same word.

* **Same spelling:** entries are combined when their definitions are clearly the same. Entries with the same spelling but different definitions stay separate.
* **Spellings that differ only by a glottal stop:** entries are combined when their meanings are very close. The less common spelling becomes an alternate `<FORM>` on the combined entry.

Here too we have been conservative. The comparison was made on the wording of the definitions, so two entries for one word whose definitions are worded differently may remain separate. Expect some near-duplicates.

Some entries have been **split**. In the ILRDF dictionaries, a headword whose definitions carry different voice labels is published as one record per label, so that each record can carry its own `voice`.

For both reasons, **the number of entries is not the number of words** in a dictionary.

***

## One word or two?

Most of these dictionaries do not reliably tell you whether two meanings belong to one word (polysemy) or to two different words that are spelled alike (homophony).

| Corpus | What the source does |
| --- | --- |
| ILRDF Dictionaries | does not distinguish the two |
| Virginia Fey | does not distinguish the two |
| Glosbe | cannot be told from the source |
| Safolu | separates some same-spelled words, but not reliably |
| Cuerq & Pourrias | prints a number on different words with the same spelling; these are separate entries |

So in FormosanBank:

* two entries with the same spelling **may be one word**; and
* one entry with several definitions **may be several words**.

Do not treat same-spelled entries as established homophones, or the definitions of one entry as established senses of a single word, without checking the source.

***

## Bound forms and affixes

**By default, affixes are not entries.** A headword is typically left out when the source calls it an affix, when it is a very short form whose only gloss is grammatical, or when its meaning is only a pronoun. This does require some judgment calls, which can vary from item to item. Moreover, sometimes an item that would be considered an affix is listed as the root of other headwords, in which case it is often retained as its own entry.

**A bound form that is kept is marked `bound="yes"`.** A bound form is one that does not occur as a word by itself, such as a bound root. It is usually written with a hyphen at one edge (`tisa'ʉ-`); any entry written that way carries the mark, including an affix-like item retained because other entries name it as their root.

***

## Voice

A dictionary entry may carry a `voice` attribute on its `<FORM>`, but only where the source itself labels the word's voice (often called *focus*). It is never inferred from the shape of the word.

* The **original** `<FORM>` has the source's own label, for example `AF` or `主事`.
* The **standard** `<FORM>` has `AV`, `PV`, `LV` or `OV`.

Some source labels have no agreed standard voice and are left as the source wrote them. They can appear inside a combined value: an ILRDF entry labelled `使役.受事` has the standard value `使役.PV`. Each corpus page lists the labels it leaves this way. See also [Glossing](../standardization/glossing.md).

***

## Notes and cross-references

Material in a source's definition that is not a definition has been moved to the `notes` attribute of the `<FORM>`:

* pointers to another entry ("see X", "= X", 參見 X);
* references to a part of the printed book that FormosanBank does not hold, such as an appendix;
* statements about the word's stem or origin, in dictionaries that otherwise name no roots.

Sense numbers have been removed from definitions; each numbered sense is its own `<TRANSL>`. A remark in parentheses inside a definition stays in the definition.

***

## Varieties

Each dictionary file holds one variety, named in the file's `dialect` attribute. Where one source covers several varieties, its entries are divided among files according to the source's own labels, and an entry marked for two varieties appears in both. The corpus pages explain each source's labels and how they map to [FormosanBank's dialect names](formosan-dialects.md).

***

## Limits to keep in mind

* **The sources have errors, and so do their transcriptions.** Most of these dictionaries reach us as text typed by volunteers from a printed book, or as a website's database. For Cuerq & Pourrias, every root printed before a dash was checked against the scanned pages; the rest of each line was not.
* **Decisions were made from the definitions.** Linking roots, combining entries, and telling affixes from bound roots were done by comparing what the sources say, mostly without review by speakers of the languages.
* **When in doubt, entries were kept apart.** This keeps the data close to the sources, at the cost of some duplication.

Each corpus page has a "Notes and caveats" section with the specifics for that dictionary, including counts.
