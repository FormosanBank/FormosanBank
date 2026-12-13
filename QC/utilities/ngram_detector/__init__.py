"""Interpolated character + word n-gram language-model classifier.

A cleaned-up version of the dialect classifier Zakir Makhani wrote on the
``corpora-analysis`` branch (``QC/orthography/dialect_detector.py``), generalised
so the same model answers three questions: which dialect of a known language
(``dialect``), which language with dialects collapsed (``language``), and which
language-and-dialect pair (``fine``). See README.md.
"""
