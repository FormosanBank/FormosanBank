# Reproducibility

`CodeAndDocs/generate_xml.sh` builds the canonical XML from the tracked
ledgers in `CodeAndDocs/`. It does not read `Private/` and does not need the
private dissertation. With the private PDF and `pdftotext` present,
`CodeAndDocs/refresh_source.sh` re-extracts those ledgers (including the exact
W/M tier ledger); `generate_xml.sh` then builds the same XML from them.

The build uses the current FormosanBank checkout (found as described in the
README) and never pins it; the commit used is recorded in
`CodeAndDocs/provenance.json`. A rerun of `generate_xml.sh` on a clean checkout
reproduces the XML byte for byte and leaves `git status` empty.

The checks are in `CodeAndDocs/validate.sh`.
