---
name: gloss-change-kinds
description: Use when refreshing the dated "How much standardization changed the glosses" section of the Glossing docs page, or when asked how many gloss changes are typos, standardization, collapsing, splitting, elaboration or reanalysis. Recounts every difference between original and standard glosses across all glossed corpora and sorts each into kinds by the maintainer's rulings.
---

# Gloss change kinds

Counts every difference between a source gloss (`TRANSL kindOf="original"`) and the published standard gloss
(`TRANSL kindOf="standard"`) in every corpus that has `Glossing/ConversionTables/<Corpus>.tsv`, and sorts each
difference into a kind. The result is published as a **dated snapshot** in
`docs/site/en-us/standardization/glossing.md` (section "How much standardization changed the glosses"). The
site build does not regenerate it: it changes only when someone reruns this skill.

## When to rerun

When the maintainer asks, typically after new glossed corpora are ported or many conversion-table rulings
have landed. Nothing triggers it automatically.

## Run it

1. **Worktree at current main.** Never pin FormosanBank: `git fetch origin main` and create a worktree from
   `origin/main` (never the shared checkout). The scripts read `Corpora/`, `Glossing/` and `QC/glossing/` from it.
2. **Run everything:**
   ```bash
   source /workspace/FormosanBank/.venv/bin/activate
   bash .claude/skills/gloss-change-kinds/scripts/run_all.sh <worktree> <output folder outside the repo> <YYYY-MM-DD>
   ```
   It takes about 10 minutes (9 on 2026-12-13, 21 corpora). Corpora are rebuilt one at a time: each one is rebuilt six times by
   `QC/glossing/apply_gloss_standard.py` (unmodified) on copies with the standard tier stripped. NTU needs about
   2 GB of RAM. Never run two copies at once on a 7 GB machine (that has run out of memory before).
3. **Read the output, not just the exit code** (all in the output folder):
   - `variants/build_all.log`: one line per corpus, `units N changed M`. A corpus with `changed 0` that has
     standard glosses means the build failed for it.
   - `classify_stdout.txt`: the corpus × kind table and the `ORIG NOT COUNTED` lines (original-tier changes
     left out, and why).
   - `spot_check.txt`: draws 6 rows per kind and re-derives each from the XML. It must say N/N; a mismatch is a
     classifier bug, not a data quirk. Fix it before publishing.
   - `glossing-change-kinds.md`: the section as it will appear.
   - Compare with the section now on the page. If a kind moved by more than a few percent, find out which
     corpus and which labels moved it (from `rewrites.tsv`) and tell the maintainer before publishing.
4. **Update the page** on a branch in the worktree:
   ```bash
   python .claude/skills/gloss-change-kinds/scripts/summarize.py --fb <worktree> --out <output folder> --date <YYYY-MM-DD> \
       --page <worktree>/docs/site/en-us/standardization/glossing.md
   ```
   This replaces the old section, or the first time inserts it before "## Related". Then the second section,
   "Genitive and possessive: how many glosses changed label" (maintainer, 2026-12-21: "add a new section to report
   numbers for changes to GEN/POSS, whatever their mechanism"):
   ```bash
   python .claude/skills/gloss-change-kinds/scripts/gen_poss_section.py --fb <worktree> --out <output folder> --date <YYYY-MM-DD> \
       --page <worktree>/docs/site/en-us/standardization/glossing.md
   ```
   It reads the same variants, NTU's `gloss_fixes.tsv` and `Glossing/ItemRegistry/*.tsv`, and writes
   `gen-poss-section.md` and `gen_poss_changes.tsv` (one row per changed gloss). `docs/` is not a shared
   file: no approval trailer is needed for the page. Changes to this skill (`.claude/`) are shared: ask first.
5. Hand the maintainer the push and PR commands. He pushes; `gh` does not run in the container.

## What the scripts do

| Script | Reads | Writes |
|---|---|---|
| `scripts/build_variants.py --fb --corpus --out` | the corpus XML, its conversion table and `.rules.tsv` | `<out>/<Corpus>.json.gz`: per unit gloss, the original, the published standard, and the tool's output under six rule sets (all rules; table only; all but one judgment rule ×4) |
| `scripts/classify.py --fb --variants --out --original-tier` | the variants, `data/original-tier/`, NTU `gloss_fixes.tsv` | `rewrites.tsv` (one row per change), `notes.json`, `orig_skipped.json` |
| `scripts/examples.py --fb --out` | `rewrites.tsv` + XML | `page_data.json` (counts and one example sentence per distinct change, for review pages) |
| `scripts/spot_check.py --fb --rewrites` | `rewrites.tsv` + XML | pass/fail per sampled row |
| `scripts/summarize.py --fb --out --date [--page]` | `rewrites.tsv`, `notes.json` | `glossing-change-kinds.md`, and the page if `--page` |
| `scripts/gen_poss_section.py --fb --out --date [--page]` | the variants, NTU `gloss_fixes.tsv`, `Glossing/ItemRegistry/*.tsv`, the XML of corpora with their own table | `gen-poss-section.md`, `gen_poss_changes.tsv`, and the page if `--page` |
| `scripts/gloss_kinds_common.py` | | helpers shared by the above (stripping, running the tool, reading glosses) |

**Unit:** one M gloss, or the W gloss of a word with no M, in one gloss language. **Change:** one gloss piece
changed by one step. **Steps:** 0 original-tier repairs; 1 conversion table + format; 2 judgment rules
(context rules, added voice, twin voice, whole-gloss); 3 corrections applied after the tool. A correction that
undoes a rule cancels both. Every step counts ("Count every step"; "Denominator is number of rewrites, not
number of items.").

## The rulings it encodes (maintainer's words; the full log is `claudeplans/gloss-categories/PLAN.md`)

First match wins, in this order (`classify.py`, the step-1 and step-2 loops):

1. **Typo** (tested first: "Anything that would meet the criteria for a typo is a typo"):
   C1 slip rows (`SLIP_ROWS`); C2a/C2b the rarity tests ("the intersection is <5% of the union" for the twin
   pairing); C3 code left out (≥90%, ≥5 uses); C4 recorded corrections and rulings (Bunun ACC: "Typo. We're
   assuming that ACC doesn't really exist in Bunun."); C5 original-tier repairs.
   A `-` / `=` corrected in the original tier to the sign the reference grammar writes (`category` = `sign` in
   the repair list) is a C5 typo, one per gloss cell, although its pieces are unchanged ("Make sure the -/=
   rewrites are handled the way we normally handle typos and are counted as such in our documentation on gloss
   standardization.", 2026-12-26), in any corpus, born digital or not (2026-12-26, he chose "Count the 3 glosses as
   typo corrections" for Song's and Chang's). A `-` / `=` corrected in the word itself counts once, as `word`, when
   no gloss of that word was corrected. Other separator-only differences stay uncounted.
2. **Reanalysis**: the ruled list `REANALYSIS` (NTU Bunun 狀態→DUR; Kanakanavu REC/重現/再現→MULT; Kavalan
   LF/處焦/處所焦點→PV; he chose the option "Keep as run: NTU reanalysis, Kavalan-Chang standardization").
3. **Elaboration**: a piece added ("if we added .AV, then it's by definition an elaboration"). Except `POSS`
   on a *my* / *our* word (100 Paiwan Texts *my* → `1SG.POSS`): he chose "One standardization" (2026-12-13), so
   only the *my* → `1SG` row is counted (`POSS_WORDS`).
4. **Standardization**: pronoun translation words; "Replacing an "F" with a "V" is always standardization.";
   "Replacing Chinese with a latin gloss code is standardization UNLESS it meets the criteria for being a typo";
   self-gloss → code ("<um>-><AV> is standardization").
5. **Collapsing**: the OV rule ("If multiple glosses are mapped to OV for a langauge and ALL the xs in every
   x->OV are mapped to OV, then it's collapsing."); morpheme test <50% (≥5 uses); "If conversion means one of
   the glosses disappears (it isn't otherwise used anymore in that corpus for that language), it's a collapse."
   (applied as reading D: the source also writes the code itself ≥5 times). Chinese labels: he chose the option "Same tests as
   English" (2026-12-13), i.e. the OV rule and the morpheme test among Chinese labels only.
6. **Splitting**: a context rule replacing a label the source uses for the item. **Unplaced**: anything left.

Language is judged separately (he chose the option "Yes: judge each language separately; language is not
context").
Alignment fixes are not changes: "Moving a gloss doesn't count as a rewrite. That's an alignment fix. We have to
actually change the content of the gloss."

**Adding a ruling:** put it in `classify.py` at the rule it changes, with his words and date in a comment, add
it to the list above, log it in `claudeplans/gloss-categories/PLAN.md`, rerun, and show the counts it moved.
Do not change a default or add a rule without his words. `K4=A|B|C|D` and `ZH=lit` reproduce the unruled
readings he compared (round-2 card k4b, round-4 card zhread). Leave the defaults (`E`, `test`).

## Original-tier repairs (`data/original-tier/`)

Step 0 is not computed from the XML. It comes from one TSV per corpus listing every place the published
original tier differs from the source as first extracted: `<Corpus>.tsv` and `<Corpus>.placeholders.tsv`,
columns `corpus file element_id gloss_lang before after category evidence`. Agents built these on 2026-12-12 by
comparing each corpus's build history and correction files. They are reused as they are.

- Only corpora on `BORN_DIGITAL` count ("The only edits to the original tier we should be counting, anyway, are
  ones that change the glosses. So for things born digital, we'll count ILCAA, Nowbucyang, Truku-Lowking,
  Naomi-Tsukida, Amis-Kavalan-Lin, Blust, NTU, RauDong, Wild-Lehmann, Yedda, HundredPaiwanStories, and
  Wakelin."). Adding a corpus to that list needs his ruling.
- **Corrections recorded in the corpora's own build tables** are added by
  `scripts/ntu_cell_decision_rows.py --fb <worktree> --write`. Run it before the count. It reads NTU's
  `pipeline/gloss_cell_decisions.tsv` (every row after line 163 is made again each run), every
  `Corpora/*/CodeAndDocs/**/gloss_sign_corrections.tsv` (columns `element_id tier language printed published basis`;
  maintainer 2026-12-26: "Will our typo counter be able to read these tables in the corpora builds? Because we need
  that."), the sign corrections in Chang's Kavalan decision tables, and Nowbucyang's `clitic_merges.tsv` (the printed
  gloss token joins the clitic with a hyphen; the build writes `=`). A new sign correction in any corpus goes in
  such a table, read by that corpus's build, so the count finds it.
- **Refresh a corpus's TSV** when its original tier was rebuilt or hand-corrected since the TSV was made. A
  newly ported glossed corpus has no TSV, so its step 0 is empty. Say so in the report rather than leaving it
  silent, and ask whether to build one (same columns; `before` = the source as extracted, `after` = published,
  `evidence` = the commit or correction file that made the change).

## Known limits

- The comparison is against the published tiers at one commit. Glosses a build leaves without a standard tier
  (Blust, Ferrell, Yedda by design) are reported under "Not counted".
- Step-0 rows have no language code; `summarize.py` takes the language from the file's folder or its
  `xml:lang` + `dialect` (`trv` + Truku → Truku, other `trv` → Seediq; never read `trv` as Truku).
