# Original sentence review (the sentence line for records printed only as a segmented line)

## Result

The previous implementation used one global function for source-only forms:
it removed every hyphen and infix bracket and changed every equals sign to a
space. The 21 affected records are now represented by exact decisions in
`original_sentence_decisions.tsv`. Fourteen values differ from the printed
analysis and seven are exact copies.

The generator validates each decision against its sentence ID, PDF page,
exact source form, and `source_checked` status. It does not derive a value from
the characters present in the source. A changed source row therefore fails the
build instead of receiving a new automatic transformation.

## Why the current values are supported

The equals sign in this dissertation marks an analyzed clitic boundary, but
that fact alone was not treated as proof that a space belongs in the surface.
The dissertation's natural lines repeatedly show the same clitics as separate
words:

- PDF page 38 prints paradigm `lukus =mu`; PDF page 39 example (9) has natural
  `kuxul mu` aligned with `kuxul=mu`; example (178) has natural `lukus mu`
  aligned with `lukus=mu`.
- Natural examples write `ku` separately where analysis has `=ku`, including
  example (5b).
- Natural examples write `nami`, `na`, and `ta` separately where analysis has
  `=nami`, `=na`, and `=ta`, including examples (10), (16), (20), (29), and
  (44).

The hyphens in the Table 1-1 cases are morpheme boundaries inside aligned word
units. PDF pages 23 and 24 print the corresponding gloss analysis, such as
`AV-die`, `AV-sleep`, and `bigness=3s.GEN`. The optional `kiya` row explicitly
states that the word is often omitted, so both the full and omitted surfaces
are retained as separate FORM values.

PDF page 116 prints `R<m>ngaw` and aligns it with an actor-focus infix inside
the word. The reviewed surface `Rmngaw` resolves that infix notation without
changing any surrounding word boundary.

## Scope

- 9 Table 1-1 records on PDF pages 23 and 24
- 11 example (8) phrase-paradigm records on PDF pages 38 and 39
- 1 printed infix case in example (68) on PDF page 116
- 21 exact decisions total
- 14 changed surfaces
- 7 exact source copies

The other 585 XML sentences use natural source lines and do not pass through
this decision mechanism. The complete source analysis remains in W tiers and
the tracked extraction sidecars.

The source PDF SHA-256 is
`b40c235b9874ab7de96ab96e8bca79f345529ffb4b88e99614b4620f47e882a7`.
The decision manifest SHA-256 is
`8fe9af75cf72d169d7cb209134c6b2dd50abb2a402387466854c765b3b752b37`.
