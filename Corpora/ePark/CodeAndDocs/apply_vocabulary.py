#!/usr/bin/env python3
"""The learning-vocabulary subcorpus (xue_xi_ci_biao_learning_vocabulary, 學習詞表) as the maintainer's rulings make
it. Runs after step 8e and before the cleaning of step 8d, so the website's text it brings in is cleaned like the rest.

vocabulary.tsv has one row per S of the result, in file order, and one row per removed S. Columns:
  file, id        the vocabulary file (<Language>/<Dialect>.xml) and the S id
  action          keep (an entry we publish), new (an S the rulings add), remove (an entry the rulings remove)
  was_form        for keep/remove: the entry's original FORM before this step (checked; a mismatch stops the build)
  origin          entry; slash (a slash alternative of the entry that is its own S); remark (a form from the site's
                  remark on the entry); site word (an item the site has and we did not)
  form, form_notes, variants (JSON [[form, notes], ...]: FORM kindOf="original" ver="alt"), zho, zho_notes, eng,
  eng_notes
  audio           keep (the entry's recording stays on it); untranscribed (the entry's recording moves to TEXT level);
                  site (the site's recording: audio_file, audio_url, start 0, audio_end); site_untranscribed (the
                  same, at TEXT level); untranscribed_site (the entry's recording moves to TEXT level and the site's
                  current recording goes on the S: r13-varrec2, the site re-recorded the word under the same URL);
                  pending (the site's recording is not downloaded yet: no AUDIO); none
  code            the site's item code (word_code), for the parallel identifier
  rule            the rulings applied
Every S of a vocabulary file must be named by exactly one keep or remove row; anything else stops the build.

The table is written by claudeplans/2026-12-15-epark-vocab/build_vocab_table.py from the site's vocabulary records
(the 2026-12-13 item handoff: every record of the site's vocabulary list, item code, level, remark). The maintainer's
rulings it applies (decision page "ePark Update List", rounds 9-15; option texts quoted):
- r9-p: "Remove the 12 placeholder entries"; r11-vp (2026-12-15): "Take the site's word for all 7" (the 7 of the 12
  for which the site now has a word; the other 5 the site still marks 無此詞彙 and are removed). r10-q3: "Remove the 8,
  as for the placeholders (alignment kept)"; r11-vq3: "Remove all 6, as built" (the 6 the site has since changed).
  r13-v-none: "Remove these entries (the dialect then has no entry for the item)". r11-vrmaud: the recordings of
  removed entries become "Untranscribed audio, as built".
- r9-q: "For the loanwords, remove the loanword note from the entry and put "loanword" in the note."
- r10-q1 (14 entries, one alternative a loanword): split, one S per alternative; the loanword alternative carries
  notes="loanword". r10-q2: the table on the card (Luanqun Bunun S 239 and 264 become three S each with the glosses
  given there; usage notes go into notes). r11-v264 (2026-12-15): Luanqun Bunun S 264 takes "The site's form and
  remark (4 S)" instead of the r10-q2 table.
- r11-split: "Split all 2,102; the entry's recording becomes untranscribed audio (TEXT level), as for card D": the
  first alternative keeps the entry's id, the others take id-2, id-3. r14-aslash: "Fine as ruled", with the
  maintainer's note "Make sure this applies to all slash alternatives regardless of when in processing they are
  split": an entry the site's form splits loses its recording to TEXT level too. r12-varrec (2026-12-15): "When it's
  ruled a spelling variant, it can use the audio. It's when we split out to different S's that the audio has to move to
  untranscribed.": an entry that stays one S keeps its recording when every spelling of its 2024 form is on the S or a
  spelling variant (r14-alt) of a form on it; if one of them is a different word the S no longer has, the recording
  stays at TEXT level (r14-aslash, as built).
- r14-alt: "Rule A, the 25% rule I ruled for Safolu": a second form whose letters differ in fewer than 25% of both
  forms' letters is a variant FORM (ver="alt") of the S, otherwise its own S. Applies to slash alternatives and to
  every form taken from a remark.
- r13-v-*: the site's form is taken for every kind of change except apostrophe shape ("Noted: no change"), spacing
  ("No change: spaces at the edges and around / are not text") and 無此詞彙 (removed); the site's ’ and ʼ are
  written ' (card R1 note: "Obviously we are still using '.").
- r13-z-*: "Take the site's Chinese" (all four kinds).
- r13-e: "Take the added notes; keep straight apostrophes; write 05-16 as ethnic group (Taiwan), "plain tribes"",
  note "And then put the notes in notes.": (collectively) and (imperatives) go in the English TRANSL's notes.
  r11-vzho (2026-12-15): "All seven go in the Chinese TRANSL's notes": (祈使) (人) (各族用語) (統稱) (東西) (動物)
  (用在問句), which build step 15 would otherwise delete from the Chinese text.
- r11-vbrk (2026-12-15), Wenshui Atayal S 64, site form "(asigi/ asinku) muwani": "Two phrases: asigi muwani /
  asinku muwani" (two S).
- r11-vhan, r11-vwai, r11-vids (2026-12-15) approve as built: Chinese printed inside a site form goes in that form's
  notes; a "(外)" label in a Luanqun Bunun remark is written "loanword"; ids of added S are the entry's id + -2, -3
  (slash), + -r1, -r2 (remark), and the next integer after the file's highest id (new site words).
- r12-vhan (2026-12-15): "C for the first two and last one. For the two clothing ones, the Chinese/English definitions
  are 男褲/men's pants and 女褲/women's pants, respectively.": Coastal Amis S 73 數物, S 74 數人 and Wutai Rukai S 797-2
  動物 go in the Chinese TRANSL's notes; Kaqun Bunun S 539 and 539-2 are glossed 男褲 / men's pants, 女褲 / women's pants.
- r13-lvl: the original FORM's notes begin "Learning Vocab Level N" (the item's level on the site).
- r13-rem, r14 REMARK2, r15-rem3 (A), r15-rem-also, r15-rem-loan: the site's remarks become forms (by r14-alt) or
  notes. A new S from a remark has no recording and no level; its FORM's notes say "ePark remark" (and a bracketed
  label, or "loanword, <language>").
- r14-f: "Lists: do not pair; every form takes the whole gloss".
- r12-only: "Add every one that is a word (not the 無此詞彙 "no such word" placeholders)"; r14-match: "Accept the 436;
  keep the 6 as entries without an item code; add the site's 26-15 and 26-55…59 as missing words".
- r6-k, r12-aud, r13-listen: the site's recording for entries we publish without one (flagged 1 and flagged 0).
Several notes on one FORM are joined with " | ".

    python apply_vocabulary.py --xml-dir Final_XML --table vocabulary.tsv
"""
import argparse, collections, csv, json, sys
from pathlib import Path
from lxml import etree

SECTION = 'xue_xi_ci_biao_learning_vocabulary'
XL = '{http://www.w3.org/XML/1998/namespace}lang'


def el(tag, text=None, **attrs):
    e = etree.Element(tag)
    for k, v in attrs.items():
        if v: e.set(XL if k == 'lang' else k, v)
    if text is not None: e.text = text
    return e


def audio(r):
    return el('AUDIO', file=r['audio_file'], url=r['audio_url'], start='0', end=r['audio_end'])


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--xml-dir', required=True)
    ap.add_argument('--table', required=True)
    a = ap.parse_args()
    rows = list(csv.DictReader(open(a.table, encoding='utf-8', newline=''), delimiter='\t'))
    by_file = collections.defaultdict(list)
    for r in rows:
        by_file[r['file']].append(r)
    counts, errors = collections.Counter(), []
    files = sorted(p.relative_to(Path(a.xml_dir) / SECTION).as_posix() for p in (Path(a.xml_dir) / SECTION).glob('*/*.xml'))
    if set(files) != set(by_file):
        errors.append(f'files in the build and in the table differ: {sorted(set(files) ^ set(by_file))}')
    for rel in files:
        rs = by_file.get(rel, [])
        path = Path(a.xml_dir) / SECTION / rel
        tree = etree.parse(str(path))
        root = tree.getroot()
        old = {s.get('id'): s for s in root.findall('S')}
        named = [r['id'] for r in rs if r['action'] in ('keep', 'remove')]
        if sorted(named) != sorted(old) or len(named) != len(set(named)):
            missing = set(old) - set(named); extra = set(named) - set(old)
            errors.append(f'{rel}: S not named by the table {sorted(missing)[:10]}; table rows with no such S {sorted(extra)[:10]}')
            continue
        loose = []
        new_S = []
        for r in rs:
            if r['action'] in ('keep', 'remove'):
                s = old[r['id']]
                form = s.find("FORM[@kindOf='original']")
                if (form.text or '') != r['was_form']:
                    errors.append(f"{rel} S {r['id']}: original FORM is {form.text!r}, the table expects {r['was_form']!r}")
                    continue
                au = s.find('AUDIO')
                if (au is not None) != (r['audio'] in ('keep', 'untranscribed', 'untranscribed_site')):
                    errors.append(f"{rel} S {r['id']}: recording {'present' if au is not None else 'absent'}, "
                                  f"the table says {r['audio']!r}"); continue
                if r['audio'] in ('untranscribed', 'untranscribed_site'):
                    s.remove(au); loose.append(au); counts['recordings -> untranscribed (TEXT level)'] += 1
                if r['action'] == 'remove':
                    counts[f"S removed ({r['rule']})"] += 1
                    continue
            if r['action'] not in ('keep', 'new', 'remove'):
                errors.append(f"{rel} S {r['id']}: unknown action {r['action']!r}"); continue
            S = el('S', id=r['id'])
            S.append(el('FORM', r['form'], kindOf='original', notes=r['form_notes']))
            for v, vn in (json.loads(r['variants']) if r['variants'] else []):
                S.append(el('FORM', v, kindOf='original', ver='alt', notes=vn)); counts['variant FORMs'] += 1
            S.append(el('TRANSL', r['zho'], lang='zho', notes=r['zho_notes']))
            if r['eng']:
                S.append(el('TRANSL', r['eng'], lang='eng', notes=r['eng_notes']))
            else:
                counts['S with no English (a remark gives only Chinese)'] += 1
            if r['audio'] == 'keep':
                S.append(old[r['id']].find('AUDIO')); counts['recordings kept on their entry'] += 1
            elif r['audio'] == 'site':
                S.append(audio(r)); counts["the site's recording put on the entry"] += 1
            elif r['audio'] == 'untranscribed_site':
                S.append(audio(r)); counts["the site's new recording put on the entry (ours untranscribed; r13-varrec2)"] += 1
            elif r['audio'] == 'site_untranscribed':
                loose.append(audio(r)); counts["the site's recording, untranscribed (the entry is split)"] += 1
            elif r['audio'] == 'pending':
                counts['NOT YET DOWNLOADED: the site recording of a new word (no AUDIO)'] += 1
            elif r['audio'] not in ('none', 'untranscribed'):
                errors.append(f"{rel} S {r['id']}: unknown audio {r['audio']!r}"); continue
            counts[f"S {r['action']} ({r['origin']})"] += 1
            new_S.append(S)
        for s in old.values():
            root.remove(s)
        first = root[0] if len(root) else None
        for au in loose:
            if first is not None: first.addprevious(au)
            else: root.append(au)
        for S in new_S:
            root.append(S)
        etree.indent(root, space='    ')
        tree.write(str(path), xml_declaration=True, encoding='UTF-8')
    for k, v in sorted(counts.items()):
        print(f'  {k}: {v}')
    if errors:
        print(f'{len(errors)} problem(s):', *errors[:20], sep='\n  ')
        sys.exit(1)


if __name__ == '__main__':
    main()
