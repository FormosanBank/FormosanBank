"""utils.py – Shared utilities for the Formosan Bank XML parse scripts.

Functions
---------
strip_prosodic_markers(text)
    Strip prosodic and annotation markers (``^``, ``\\``, ``(H)``, etc.)
    from a raw form or ori token.  Call before any other processing.

clean_punctuation(text)
    Normalise full-width / curly punctuation to ASCII equivalents.

extract_notes(text)
    Legacy helper for exact, reviewed source-field repairs. General parser
    paths preserve parenthetical translation content in place.

add_transl_element(parent, lang, text, notes=None, ver=None)
    Create a source-faithful <TRANSL> child element.

expand_infixes(form, en_gloss, zh_gloss)
    If *form* contains infix notation ``<xyz>``, split it into a list
    of ``(form, en, zh)`` sub-morpheme tuples — one per infix plus one
    for the remaining base — so each can become its own ``<M>`` element.
"""

import re
import xml.etree.ElementTree as ET

# Matches a whitespace-delimited token that is entirely uppercase X's,
# used to normalize unintelligible-speech markers (X, XX, XXXX…) to XXXX.
_XXXX_TOKEN_RE = re.compile(r'(?<!\S)X+(?!\S)')

# XML 1.0 permits tab, line feed, carriage return, and the ordinary Unicode
# scalar ranges. Source snapshots occasionally contain escaped editor control
# characters such as U+0008; those have no linguistic content and cannot be
# serialized in FormosanBank XML.
_XML10_INVALID_RE = re.compile(
    r"[^\x09\x0A\x0D\x20-\uD7FF\uE000-\uFFFD\U00010000-\U0010FFFF]"
)

# Matches code-switching bracket markers used in the NTU corpus:
#   <L2M  – opening tag (sometimes <L2E, <L2J, etc.)
#   L2M>  – closing tag
# NTU code-switch markers. The language letter is always upper case (M
# Mandarin, J Japanese, T Taiwanese, C Chinese) and is sometimes absent, so
# matching it case-sensitively is what keeps a word-initial letter safe:
# '<L2haiya' is a bare '<L2' plus the word, not '<L2h' plus 'aiya'.
# The source writes the pair several ways, all attested:
#   <L2Mword   wordL2M>    fully bracketed, letter after L2
#   <L2word    wordL2>     no language letter
#   <L2Tword   wordTL2>    closing transposed, letter before L2
#   <T2word                opening with no L, letter before 2 (once)
#   L2M<word   >L2M        brackets on the inside
#   <L2M>word<L2M>         both tags fully bracketed
# Where the language letter sits between 'L2' and a bracket it cannot be
# confused with word material, so any case is accepted there -- the source
# has at least one lower-case typo, '<L2JyakubaL2j>'. Where the letter abuts
# the word it must be upper case, or a word-initial/final letter would be
# eaten ('<L2haiya' is '<L2' + 'haiya', not '<L2h' + 'aiya').
_L2M_RE = re.compile(
    r'<L2[A-Za-z]?>'   # fully bracketed marker, no content: <L2M>, <L2>
    r'|L2[A-Za-z]?>'   # closing: L2M>, L2j>, L2>
    r'|L2[A-Za-z]?<'   # bracket-outside opening: L2M<
    r'|<L2[A-Z]?'      # opening: <L2M, <L2J, or bare <L2
    # Opening with the L dropped and the letter first: '<T2mi.jioL2T>' (TsouConv-
    # typhoon record 421, the source's only one) left '<T2mi.jio.' in the word
    # FORM (maintainer, 2026-10-18: "fix that stripping."). L is excluded so
    # that '<L2haiya' still reads as '<L2' + 'haiya'.
    r'|<[A-KM-Z]2(?=[a-z])'
    r'|[A-Z]L2>'       # transposed closing: ML2>, TL2>
    r'|>L2[A-Z]?'      # bracket-outside closing: >L2M
    # The `ori` stream drops the brackets altogether and leaves the tag
    # glued to the word: 'hikokiL2J', 'jidenshaL2J', 'ke.yi.maML2'. Only an
    # upper-case tag at a word edge qualifies, so ordinary text is safe.
    r'|[A-Z]L2(?![A-Za-z])'   # bare transposed: maML2
    r'|(?<![A-Za-z])L2[A-Z](?=[A-Za-z])'  # bare opener: L2Jmaemotte
    r'|L2[A-Z]?(?![A-Za-z])'  # bare closing: hikokiL2J, luL2M
    # Closers with one character dropped, each a single source typo
    # (maintainer, 2026-11-18: "Absorb the two fixes into the NTU pipeline
    # itself."): '<L2ThoN2T>.' (sdqNr-ricah_uma 2021s record 14) closes with
    # '2T>' -- the L dropped -- around the Taiwanese particle hoN, and
    # '<L2MshiaolingLM>._' (TsouConv-typhoon record 245) closes with 'LM>'
    # -- the 2 dropped -- around the name shiaoling. Both were previously
    # repaired only post-hoc by repair_l2_markers.py's token map.
    r'|(?<=[A-Za-z])2[A-Z]>'  # closer missing its L: hoN2T>
    r'|(?<=[a-z])L[A-Z]>'     # closer missing its 2: shiaolingLM>
    r'|(?<=[a-z])LM(?![A-Za-z0-9])'  # the same 2-less closer, brackets gone (ori stream): 'shiaolingLM.'
)

# A Mandarin tag pair with no 'L2' at all, wrapping the word: '<Mpi.jiaoM>'
# (Tsou None-1, the source's only one; maintainer, 2026-10-18: strip it, as for
# '<T2...'). Only the M pair, and only around a lower-case word, so infix
# notation ('c<Um>Ura') can never match.
_BARE_M_PAIR_RE = re.compile(r'<M([a-z][^<>\s]*?)M>')

# A tag pair with the L dropped from BOTH ends, opener and closer identical:
# '<M2JtokuvecuM2J>' (TsouConv-informants; the source's only one). Without this
# pre-pass the closer-missing-L alternative of _L2M_RE ('2[A-Z]>', for hoN2T>)
# ate the '2J>' and left '<M2JtokuvecuM', which repair_l2_markers.py's exact
# token map no longer matched (a regression of 2026-11-18, found 2026-11-24).
# The back-references require the two halves to agree, so '<L2ThoN2T>' (opener
# L2T, closer N2T) is never taken for a pair.
_NO_L_PAIR_RE = re.compile(r'<(?P<a>[A-KM-Z])2(?P<b>[A-Z])(?P<word>[a-z][^<>\s]*?)(?P=a)2(?P=b)>')

# Matches infix morpheme notation: <n>, <m>, <PF.PFV>, etc.
# Angle-bracket spans whose content is NOT an L2 code-switch marker.
_INFIX_RE = re.compile(r'<([^>]+)>')

# Matches prosodic and annotation markers that must be stripped from form
# strings and ori tokens before any other processing.  Longer / more-specific
# patterns must precede the single-character fallbacks in the alternation.
_PROSODIC_MARKER_RE = re.compile(
    r'\(H(?:x)?\)'          # (H) or (Hx)  aspiration / breath group
    r'|\(\d+(?:\.\d+)?\)'   # (N) or (N.M) pause duration in seconds
    r'|/\\'                  # /\  prosodic boundary
    r'|\\/'                  # \/  prosodic boundary
    r'|<[@Y|X]'              # <@  <Y  <|  <X   annotation span openers
    r'|[@Y|X]>'              # @>  Y>  |>  X>   annotation span closers
    # Named delivery spans. The content is language and is kept; only the
    # tags go. Spelled out rather than matched as any <UPPERCASE> span, so
    # that infix notation such as <PF.PFV> is never mistaken for one.
    r'|<(?:WH|HIGH\.PITCH|LOW\.VOLUME)'   # span openers
    r'|(?:WH|HIGH\.PITCH|LOW\.VOLUME)>'   # span closers
    r'|--'                   # --  double-dash break marker
    r'|[\\^@`;_|&:\[\]]'    # single-char markers: \ ^ @ ` ; _ | & : [ ]
    r'|…'                   # U+2026 HORIZONTAL ELLIPSIS
    r'|[(<]?\b(?:CAUGH(?:ING)?|COUGH(?:ING|S)?|THROAT|THRAOT|TSK|IHI'
    r'|HICCUPING|BREATH)\b[)>]?'   # vocal noises, bracketed or bare
)


def strip_prosodic_markers(text):
    """Strip prosodic and annotation markers from a raw form or ori token.

    These markers are transcription conventions, not part of the language
    form itself.  Call this before any other processing — parenthesis
    handlers, L2-tag strippers, etc. — so that paren-wrapped markers such
    as ``(H)`` or ``(0.8)`` are never mis-identified as editorial insertions.

    Markers stripped
    ----------------
    ``(H)`` ``(Hx)``                aspiration / breath group
    ``(N)`` ``(N.M)``               pause duration, e.g. ``(0.8)``, ``(1.1)``
    ``/\\`` ``\\/``                 prosodic boundary sequences
    ``<@`` ``@>``                   annotation span
    ``<Y`` ``Y>``                   annotation span
    ``<|`` ``|>``                   annotation span
    ``<X`` ``X>``                   uncertain-text span (content is kept)
    ``<WH`` ``WH>``                 whisper span (content is kept)
    ``<HIGH.PITCH`` ``HIGH.PITCH>`` pitch span (content is kept)
    ``<LOW.VOLUME`` ``LOW.VOLUME>`` volume span (content is kept)
    ``(COUGH)`` ``<BREATH>`` etc.   vocal-noise tokens (whole token removed)
    ``--``                          double-dash break marker
    ``\\ ^ @ ` ; _ | & : [ ]``     individual annotation characters
    """
    return _PROSODIC_MARKER_RE.sub('', text)


def strip_l2m(form):
    """Strip NTU code-switching markers from a word FORM string.

    Markers look like ``<L2Mword`` (opening) or ``wordL2M>`` (closing) or
    the fully wrapped ``<L2MwordL2M>``.  The letter after ``L2`` varies
    (M for Mandarin, E for English, J for Japanese, etc.).

    Parameters
    ----------
    form : str
        The raw word form string, possibly containing L2M markers.

    Returns
    -------
    clean : str
        The form with all L2M markers removed.
    is_code_switch : bool
        True if any marker was found and stripped.
    """
    if _NO_L_PAIR_RE.search(form):
        form = _NO_L_PAIR_RE.sub(r'\g<word>', form)
        return _L2M_RE.sub('', form), True
    if _BARE_M_PAIR_RE.search(form):
        form = _BARE_M_PAIR_RE.sub(r'\1', form)
        return _L2M_RE.sub('', form), True
    if _L2M_RE.search(form):
        return _L2M_RE.sub('', form), True
    return form, False


def l2_letter(raw):
    """The language letter of the first code-switch tag in a raw form ('<L2JkikayL2J>' -> 'J'), or None."""
    m = re.search(r'L2([A-Za-z])', raw or '')
    return m.group(1).upper() if m else None


# A code-switched word NTU left without an English gloss gets its language as
# the gloss, and a word written in Han characters is its own Chinese gloss
# (review page round 9, cards "unglossed" and "cs-zho"). Only the tags that
# ruling named: M, J and C, and Han characters with no tag, which are Mandarin.
# Written with parentheses, as the respelled labels publish: this runs after the
# builders' bracket-to-parenthesis canonicalization (step 8).
_L2_LANGUAGE = {'M': 'Mandarin', 'J': 'Japanese', 'C': 'Chinese'}
_HAN = re.compile(r'[㐀-鿿豈-﫿]')


def code_switch_gloss(form, letter, zho, eng):
    """Return (zho, eng) for a word; changed only when its English slot is empty.

    *letter* is the word's code-switch tag letter (None when it had no tag).
    """
    if (eng or '').strip():
        return zho, eng
    han = bool(_HAN.search(form or ''))
    language = _L2_LANGUAGE.get(letter) if letter else ('Mandarin' if han else None)
    if not language:
        return zho, eng
    if han and not (zho or '').strip():
        zho = re.sub(r'[.,?!;:]+$', '', (form or '').strip())
    return zho, f'({language})'

# W FORM values that are known to be omitted from the sentence surface string
# and must be inserted when a count mismatch is detected.
#   XXXX – unintelligible speech marker
#   ye   – Seediq discourse particle
#   ay   – Saisiyat sentence-final particle
#   a    – common Formosan linker/particle
_INSERTABLE_TOKENS = frozenset({'XXXX', 'ye', 'ay', 'a'})


def insert_xxxx_tokens(ori, words):
    """Insert missing particle/marker tokens into the sentence FORM string
    wherever a W element has a known-omissible FORM but no corresponding
    token exists in the surface text.

    Known-omissible tokens: XXXX (unintelligible speech), ye (Seediq),
    ay (Saisiyat), a (common linker/particle).

    Only acts when the number of whitespace-delimited tokens in *ori* is
    strictly less than len(*words*), and only when at least one W FORM is
    in ``_INSERTABLE_TOKENS``.

    Parameters
    ----------
    ori : str
        The sentence surface-form string (already cleaned/joined).
    words : list
        The list of word entries for this sentence (each entry is a list
        whose first element is the W FORM string).

    Returns
    -------
    str
        The (possibly modified) sentence FORM string.
    """
    tokens = ori.split()
    n_s = len(tokens)
    n_w = len(words)

    if n_s >= n_w:
        return ori  # counts match (or more surface tokens) — nothing to do

    # Count how many times each insertable token appears in the W list and
    # in the surface.  Only token types where the W list has a surplus over
    # the surface are candidates for insertion — if the surface already
    # contains as many 'ye's (etc.) as the Ws do, that token is not missing.
    w_type_counts: dict = {}
    for w in words:
        if w[0] in _INSERTABLE_TOKENS:
            w_type_counts[w[0]] = w_type_counts.get(w[0], 0) + 1

    surface_type_counts: dict = {}
    for tok in tokens:
        if tok in _INSERTABLE_TOKENS:
            surface_type_counts[tok] = surface_type_counts.get(tok, 0) + 1

    # Collect (w_index, form) only for token types that are genuinely under-
    # represented in the surface relative to the W list.
    insertable = [
        (i, w[0]) for i, w in enumerate(words)
        if w[0] in _INSERTABLE_TOKENS
        and surface_type_counts.get(w[0], 0) < w_type_counts.get(w[0], 0)
    ]
    if not insertable:
        return ori  # mismatch but no deficit of known-omissible tokens

    # Insert each token at its W index position.
    # Insertion math: for each prior insertion the list grows by 1 and the
    # target index also grows by 1 — they cancel, so w_idx is always correct.
    for w_idx, form in insertable:
        pos = min(w_idx, len(tokens))
        if pos < len(tokens) and tokens[pos] == form:
            continue  # token already present at this position — skip
        tokens.insert(pos, form)
        if len(tokens) >= n_w:
            break  # stop once counts are balanced

    return ' '.join(tokens)

# Regex that identifies speaker-role labels (Q&A labels, conversation participants).
# Pattern: one or two uppercase letters followed by a colon, e.g. A:, B:, Q:, R:, M:, SP:.
# These tokens always have empty glosses; lowercase colon-tokens (o:, i:, so:) are
# genuine discourse markers with glosses and must NOT be suppressed.
_SPEAKER_TOKEN_RE = re.compile(r'^[A-Z]{1,2}:$')

# Matches inline speaker labels inside free-translation strings, e.g. "A: " or "B: ".
# These appear at the start of a string or after a sentence boundary punctuation + space.
_INLINE_SPEAKER_LABEL_RE = re.compile(r'(?:^|(?<=\s))([A-Z]{1,2}):\s*')


def strip_speaker_labels_from_translation(text: str) -> str:
    """Remove inline speaker-role labels (e.g. ``A:``, ``B:``, ``Q:``) from a
    free-translation string, preserving the actual content.

    For example::

        "A: Have you been to Namasia? B: No."
        → "Have you been to Namasia? No."

        "A: 你去過那瑪夏嗎？ B: 沒有。"
        → "你去過那瑪夏嗎？ 沒有。"

    Only strips labels that are one or two uppercase letters followed by a
    colon and a space, so abbreviations mid-sentence are not affected.
    """
    return _INLINE_SPEAKER_LABEL_RE.sub('', text).strip()


# A speaker label whose gloss cell merely repeats the label is still a label:
# the source writes rows such as ['D:', 'D:...', 'D:...'] or ['E', 'E', 'E'].
# The echo may carry punctuation (colon, period, ellipsis) and a parenthesised
# transcription annotation such as a pause duration, e.g. 'P:...(1.1)'.
_LABEL_ECHO_RE = re.compile(r"^\s*([A-Z])\s*[:.\u2026]*\s*(?:\([^)]*\))?\s*[.\u2026]*\s*$")


def gloss_echoes_label(form: str, gloss: str) -> bool:
    """Return True when *gloss* merely restates the speaker label in *form*."""
    letter = (form or "").strip().rstrip(":.\u2026 ")
    if len(letter) != 1 or not letter.isupper():
        return False
    match = _LABEL_ECHO_RE.match((gloss or "").strip())
    return bool(match) and match.group(1) == letter


def is_speaker_token(form: str, zh: str = '', en: str = '') -> bool:
    """Return True when *form* is a speaker-role label that should be suppressed.

    A token is a speaker label when it matches the pattern ``[A-Z]{1,2}:`` AND
    both gloss columns are empty (or absent).  Passing zh/en is optional – when
    they are supplied the empty-gloss guard is applied here as well.
    """
    if not _SPEAKER_TOKEN_RE.match(form):
        return False
    # '_' is the source's absent-gloss placeholder, not a gloss. Treating it as
    # one lets a labelled turn such as ['D:', '_', '_'] escape suppression.
    def _absent(value: str) -> bool:
        return (value or "").strip() in ("", "_") or gloss_echoes_label(form, value)

    if not _absent(zh) or not _absent(en):
        return False   # has a gloss → not a bare speaker label
    return True

# Legacy set kept for any callers that still use ``t in SPEAKER_TOKENS``.
# Prefer is_speaker_token() for new code.
SPEAKER_TOKENS = {'Q:', 'A:', 'B:', 'R:', 'C:', 'D:', 'F:', 'G:', 'H:', 'I:', 'K:',
                  'M:', 'N:', 'O:', 'P:', 'S:', 'T:', 'U:', 'W:', 'Y:'}

# Matches a token that is entirely wrapped in parentheses, e.g. '(So)', '(i)', '(mesa),'.
# Used to detect annotation insertions that have no corresponding gloss entry (pattern 1).
PAREN_TOKEN_RE = re.compile(r'^\([^)]+\)[,!?.]?$')

# Grammaticality parentheticals. The two conventions are OPPOSITE in meaning
# and must not be conflated with ordinary optional parentheses:
#   *(text)  – text is OBLIGATORY: the source marks the sentence as
#              ungrammatical WITHOUT it, so the attested sentence INCLUDES
#              text. Keep the content, dropping only the '*( )' marking.
#   (*text)  – text is FORBIDDEN: ungrammatical WITH it. Remove marking and
#              content entirely (no <W> element is emitted for such a token).
OBLIGATORY_PAREN_RE = re.compile(r'\*\(([^)]*)\)')
FORBIDDEN_PAREN_RE = re.compile(r'\(\*[^)]*\)')


def resolve_ungrammatical_parens(text):
    """Resolve *(X) / (*X) grammaticality notation in *text*.

    ``*(X)`` → ``X`` (obligatory: content kept); ``(*X)`` → ``''`` (forbidden:
    content removed). Matches anywhere in the string, so combined forms like
    ``'(na)(*sua)'`` → ``'(na)'`` and ``'arivuree(*=cu/ci)=maku'`` →
    ``'arivuree=maku'`` are handled. May return an empty string when the whole
    token was a forbidden parenthetical; callers should then drop the token
    (and its gloss entry).
    """
    if not text:
        return text
    text = OBLIGATORY_PAREN_RE.sub(r'\1', text)
    text = FORBIDDEN_PAREN_RE.sub('', text)
    return text.strip()


def _drop_starred_slash(tok):
    """If *tok* contains slash-separated alternatives and any start with ``*``,
    drop those alternatives and return the remaining non-starred one.

    Returns the original token unchanged when it contains no slash, or when
    none of the slash-parts start with ``*``.  Returns ``None`` when ALL
    alternatives start with ``*`` (the whole token is ungrammatical and the
    caller should drop it entirely).

    Examples
    --------
    ``'patuelre/*makanaelre'`` → ``'patuelre'``
    ``'*tu-a-/ma-auvagavagay'`` → ``'ma-auvagavagay'``
    ``'*bad/*alsoBad'``         → ``None``
    """
    if not tok or '/' not in tok:
        return tok
    parts = tok.split('/')
    good = [p for p in parts if not p.startswith('*')]
    if len(good) == len(parts):
        return tok          # no starred alternatives — nothing to do
    return good[0] if good else None   # None → whole token is ungrammatical


# Matched quote-pair groups.  All characters in a group are treated as the
# same "quote type" for parity counting purposes, so that e.g. a curly open
# quote " and curly close quote " are counted together.  The nth standalone
# quote-only token of a given group (0-based) is an opener if n is even, a
# closer if n is odd — regardless of which character was actually used.
# This means that even mis-typed curly quotes are handled correctly by
# context (is there already an open quote earlier in the sentence?) rather
# than by blindly trusting the visual direction of the glyph.
_QUOTE_GROUPS = [
    frozenset('"\u201c\u201d'),   # straight " + curly " "
    # Note: single quotes (' \u2018 \u2019) are intentionally absent —
    # they are script characters in Formosan languages (glottal stops etc.)
    # and are exempt from punct-only classification entirely, so they never
    # reach the quote-direction logic in join_ori_tokens.
    frozenset('\u300c\u300d'),    # 「 」
    frozenset('\u300e\u300f'),    # 『 』
    frozenset('\u00ab\u00bb'),    # « »
]


def _quote_group(token):
    """Return the group index for a quote-only token, or -1 if not a quote."""
    chars = set(token)
    for i, grp in enumerate(_QUOTE_GROUPS):
        if chars <= grp:          # every char in the token belongs to this group
            return i
    return -1


def join_ori_tokens(tokens):
    """Join ori tokens into a FORM string, attaching punct-only tokens
    directly to an adjacent word token without an intervening space.

    Attachment direction for standalone quote-only tokens is determined by
    **parity of prior occurrences** of the same quote group within the same
    sentence:
    - Even count seen so far (0, 2, …) → opener → attach FORWARD to the
      following word token.
    - Odd count (1, 3, …) → closer → attach BACKWARD to the preceding token.

    This correctly handles both well-formed curly pairs (``" … "``) and
    mis-typed ones (e.g. two open curly quotes used as a pair), because the
    decision is based on whether a matching opener has already been seen rather
    than on the visual direction of the glyph.

    All other punct-only tokens (commas, periods, ``??``, etc.) attach
    backward to the preceding token unconditionally.

    This keeps the whitespace-separated word count in <FORM> in sync with
    the number of <W> elements (which also omit punct-only entries).
    """
    # Pre-scan: decide forward/backward for every token in one pass.
    quote_group_counts = {}   # group_index → number of quote tokens seen so far
    directions = []           # 'forward', 'backward', or None (non-punct word)

    for t in tokens:
        if not is_punct_only(t):
            directions.append(None)
            continue
        grp = _quote_group(t)
        if grp >= 0:
            # Quote-only punct: use parity to decide direction.
            count = quote_group_counts.get(grp, 0)
            directions.append('forward' if count % 2 == 0 else 'backward')
            quote_group_counts[grp] = count + 1
        else:
            # Non-quote punct (comma, period, ??, …): always attach backward.
            directions.append('backward')

    # Second pass: build the joined string using the pre-computed directions.
    parts = []
    pending_prefix = ''   # quote opener waiting to prepend to the next word

    for t, direction in zip(tokens, directions):
        if direction == 'forward':
            pending_prefix += t
        elif direction == 'backward':
            if parts:
                parts[-1] += t
            else:
                # Nothing precedes yet — defer to the next word as a prefix.
                pending_prefix += t
        else:
            parts.append(pending_prefix + t)
            pending_prefix = ''

    # Flush any trailing prefix (e.g. an opener with no following word).
    if pending_prefix:
        if parts:
            parts[-1] += pending_prefix
        else:
            parts.append(pending_prefix)

    return ' '.join(parts)


def _norm_paren(s):
    """Normalise a paren-wrapped token or gloss form for membership comparison.

    Strips trailing punctuation, outer parentheses, and morpheme-boundary
    hyphens so that ori token ``(ngipalay).`` correctly matches gloss form
    ``(ngi-palay).``, and ori token ``(i)`` matches gloss form ``i``.
    """
    s = re.sub(r'[,!?.]$', '', s)   # strip trailing punct
    s = re.sub(r'^\(|\)$', '', s)   # strip outer parens
    s = s.replace('-', '')           # strip morpheme boundaries
    return s

# Matches a string that contains at least one letter or digit (i.e. is not purely punctuation).
_HAS_ALNUM_RE = re.compile(r'[^\W_]', re.UNICODE)

# Single-quote-like characters that function as script markers (glottal stops,
# laryngeals, etc.) in Formosan and other languages.  A token composed entirely
# of these characters must NOT be classified as punctuation-only, because it may
# carry phonological content that cannot be resolved automatically.
_SINGLE_QUOTE_CHARS = frozenset(
    "'"        # U+0027 ASCII apostrophe
    '`'        # U+0060 grave accent / backtick
    '\u2018'   # U+2018 LEFT SINGLE QUOTATION MARK  '
    '\u2019'   # U+2019 RIGHT SINGLE QUOTATION MARK '
    '\u02bc'   # U+02BC MODIFIER LETTER APOSTROPHE  ʼ
    '\u02bb'   # U+02BB MODIFIER LETTER TURNED COMMA ʻ
    '\u00b4'   # U+00B4 ACUTE ACCENT                ´
    '\u02be'   # U+02BE MODIFIER LETTER RIGHT HALF RING ʾ
    '\u02bf'   # U+02BF MODIFIER LETTER LEFT HALF RING  ʿ
    '\u2032'   # U+2032 PRIME                        ′
)

# Internal parser sentinel for a source token explicitly transcribed as
# unknown (``??`` or longer). Consumers convert it to ``<UNCLEAR/>`` before
# XML serialization, so it must never appear in generated output.
UNCLEAR_SENTINEL = "\ufffc"


def is_punct_only(form):
    """Return True if *form* consists entirely of punctuation / whitespace.

    Exception: tokens composed *entirely* of single-quote-like characters
    (apostrophe, modifier-letter apostrophe, grave accent, etc.) are NOT
    treated as punctuation.  These characters function as glottal-stop or
    laryngeal markers in Formosan scripts and cannot be handled automatically.

    Mixed tokens such as ``?'`` (question mark + apostrophe) still count as
    punctuation-only and will be attached to an adjacent word by
    ``join_ori_tokens``.
    """
    s = form or ""
    if not s:
        return True
    if s == UNCLEAR_SENTINEL:
        return False
    if _HAS_ALNUM_RE.search(s):
        return False  # contains a letter or digit — definitely not punct-only
    # No alnum: exempt only if EVERY character is a single-quote script marker.
    if all(c in _SINGLE_QUOTE_CHARS for c in s):
        return False
    return True


_PN_GLOSS_VALUES = {'人名', 'PN'}


def fill_propername_gloss(words: list, col_zh: int, col_en: int) -> None:
    """In-place: if a word has empty glosses, starts with a capital letter,
    and its immediate predecessor also starts with a capital letter whose
    gloss is '人名' or 'PN', fill the empty gloss with '人名' (zh) and 'PN' (en).

    This handles consecutive proper-name tokens where the second token was
    left unglossed in the source (e.g. "Pani Kanapaniana." or "Ka'angena Paicʉ.").
    """
    max_col = max(col_zh, col_en)
    for i in range(1, len(words)):
        w = words[i]
        w_prev = words[i - 1]
        if len(w) <= max_col or len(w_prev) <= max_col:
            continue
        zh = w[col_zh]
        en = w[col_en]
        # Current word must have empty glosses in both columns
        if (zh and zh.strip() not in ('', '_')) or (en and en.strip() not in ('', '_')):
            continue
        # Current form must start with a capital letter
        form = (w[0] or '').lstrip('^')  # strip leading ^ (asterisk variants)
        if not form or not form[0].isupper():
            continue
        # Previous form must start with a capital letter
        form_prev = (w_prev[0] or '').lstrip('^')
        if not form_prev or not form_prev[0].isupper():
            continue
        # Previous gloss must be a proper-name value
        zh_prev = (w_prev[col_zh] or '').strip()
        en_prev = (w_prev[col_en] or '').strip()
        if zh_prev in _PN_GLOSS_VALUES or en_prev in _PN_GLOSS_VALUES:
            w[col_zh] = '人名'
            w[col_en] = 'PN'


def filter_punct_words(words, s_id="", issues_writer=None, src=""):
    """Filter gloss triples whose form is purely punctuation.

    Parameters
    ----------
    words : list of [form, zh, en]
        The raw gloss triples for a sentence.
    s_id : str
        Sentence identifier, used in error messages.
    issues_writer : csv.writer or None
        If provided, rows are written here for punct-form entries that have
        non-empty translations (which indicates a data problem).
    src : str
        Source file path or name, used in error messages.

    Returns
    -------
    list of [form, zh, en]
        Only entries whose form contains at least one alphanumeric character.
    """
    result = []
    for w in words:
        if w[0]:
            # If ===+ appears and either gloss column contains '=' (indicating
            # a clitic boundary), collapse the run to a single '=' so the
            # clitic is preserved in the FORM.  Otherwise strip the whole run
            # (it is just a discourse / prosodic marker with no clitic).
            has_clitic = any(
                '=' in (w[j] if j < len(w) and w[j] else '')
                for j in (1, 2)
            )
            form = w[0]
            if has_clitic and re.search(r'={3,}', form):
                form = re.sub(r'={3,}', '=', form)
            form = re.sub(r'={2,}', '', form)
            form = re.sub(r'^X+$', 'XXXX', form)  # normalise unintelligible markers (X, XX, …) → XXXX
        else:
            form = w[0]
        if form != w[0]:
            w = list(w)
            w[0] = form
        if not is_punct_only(form):
            result.append(w)
            continue
        # Form is punct-only — check whether the translations are also empty/punct.
        zh = w[1] if len(w) > 1 else ""
        en = w[2] if len(w) > 2 else ""
        if is_punct_only(zh or "") and is_punct_only(en or ""):
            # Benign: trailing punctuation entry — silently drop it.
            pass
        else:
            # Translations have content: something is wrong in the source data.
            msg = (f"punct-only FORM '{form}' has non-empty TRANSL "
                   f"zh='{zh}' en='{en}' in {s_id}"
                   + (f" ({src})" if src else ""))
            print(f"  WARNING: {msg}")
            if issues_writer is not None:
                issues_writer.writerow([s_id, "punct_form_with_transl", form, zh, en])
    return result


def clean_punctuation(text):
    """
    Replace full-width punctuation and curly quotes with ASCII equivalents.

    Args:
        text (str): The input text to be cleaned.

    Returns:
        str: The cleaned text.
    """
    cleaned_text = _XML10_INVALID_RE.sub("", text)
    cleaned_text = cleaned_text.replace("，", ",")
    cleaned_text = cleaned_text.replace("。", ".")
    cleaned_text = cleaned_text.replace("！", "!")
    cleaned_text = cleaned_text.replace("？", "?")
    cleaned_text = cleaned_text.replace("；", ";")
    cleaned_text = cleaned_text.replace("：", ":")
    cleaned_text = cleaned_text.replace("＝", "=")
    cleaned_text = cleaned_text.replace("／", "/")
    cleaned_text = cleaned_text.replace("（", "(")
    cleaned_text = cleaned_text.replace("）", ")")
    cleaned_text = cleaned_text.replace("【", "[")
    cleaned_text = cleaned_text.replace("】", "]")
    cleaned_text = cleaned_text.replace("《", '"')
    cleaned_text = cleaned_text.replace("》", '"')
    cleaned_text = cleaned_text.replace("\u201c", '"')
    cleaned_text = cleaned_text.replace("\u201d", '"')
    cleaned_text = cleaned_text.replace("\u2018", "'")
    cleaned_text = cleaned_text.replace("\u2019", "'")
    cleaned_text = re.sub(r'={2,}', '', cleaned_text)  # prosodic/filler marker (==, ===, …)
    cleaned_text = cleaned_text.replace("「這是真的中文翻譯」", "")  # placeholder translation
    cleaned_text = _XXXX_TOKEN_RE.sub('XXXX', cleaned_text)  # unintelligible markers

    return cleaned_text.strip()


_PSEUDO_SPLIT = re.compile(r"[-=](?![^<>]*>)")
_PSEUDO_FORM = re.compile(r"([^\s<>=-]+)<([^<>]+)>([^\s<>=-]+)")
_PSEUDO_GLOSS = re.compile(r"([^<>]+)<([^<>]+)>([^<>]+)")
_LATIN_CODE = re.compile(r"[0-9]*[A-Z][A-Z0-9]*(?:\.[0-9A-Za-z]+)*")
_CJK_CODES = {
    "主焦", "受焦", "處焦", "工焦", "參焦", "非主焦",
    "主事焦點", "受事焦點", "處所焦點", "工具焦點", "參考焦點",
    "完成", "完成貌", "過去", "未來", "使役", "使動", "靜態", "重疊",
    "名物化", "改變狀態", "狀態改變", "祈使", "否定", "主格", "屬格", "斜格",
}


def _is_gloss_code(piece):
    return bool(_LATIN_CODE.fullmatch(piece)) or piece in _CJK_CODES


def linearize_pseudo_infixes(w_form, eng, zho):
    """Rewrite pseudo-infix notation X<Y>Z / A<B>C as X-Y-Z / A-B-C.

    Maintainer ruling 2026-11-30 (double-duty page, card N3): "we rewrite
    X<Y>Z/A<B>C as X-Y-Z/A-B-C. Put a note in the W about what the original
    was, and that this is being treated as a typo because a morpheme that
    occurs between two other morphemes is not an infix in the normal sense.
    This needs to happen before standardization."

    Scope (the maintainer's population, 2026-11-29): a piece whose form is
    X<Y>Z with letters on BOTH sides of one bracket, whose gloss pieces are
    A<B>C with A and C both present, and where A and C "look like distinct
    glosses, one of which is lexical and one of which is a gloss code".
    Everything else keeps the bracket: a word-initial/final bracket or an
    empty A is a real infix edge-glossed the Leipzig way (q<m>ita,
    k<n>malu); a form-copy or both-lexical A/C (K<AV>A-eat, do<PFV>song)
    is not two distinct glosses; multi-bracket pieces are left alone.

    Returns (w_form, eng, zho, note): note is None when nothing matched,
    else one sentence per rewritten piece recording the original.
    """
    fparts = [p for p in _PSEUDO_SPLIT.split(w_form) if p]
    eparts = [p for p in _PSEUDO_SPLIT.split(eng) if p]
    zparts = [p for p in _PSEUDO_SPLIT.split(zho) if p]
    notes = []
    for j, piece in enumerate(fparts):
        fm = _PSEUDO_FORM.fullmatch(piece)
        if not fm:
            continue
        ge = eparts[j] if j < len(eparts) else ""
        gz = zparts[j] if j < len(zparts) else ""
        if not ge.strip() and not gz.strip():
            continue
        parsed = {}
        ok = True
        for name, g in (("eng", ge), ("zho", gz)):
            if not g.strip():
                continue
            gm = _PSEUDO_GLOSS.fullmatch(g)
            if not gm or not gm.group(1).strip() or not gm.group(3).strip():
                ok = False
                break
            parsed[name] = gm
        if not ok or not parsed:
            continue
        mixed = any(_is_gloss_code(gm.group(1)) != _is_gloss_code(gm.group(3))
                    for gm in parsed.values())
        if not mixed:
            continue
        new_piece = "-".join(fm.groups())
        w_form = w_form.replace(piece, new_piece, 1)
        if "eng" in parsed:
            eng = eng.replace(ge, "-".join(parsed["eng"].groups()), 1)
        if "zho" in parsed:
            zho = zho.replace(gz, "-".join(parsed["zho"].groups()), 1)
        shown = " / ".join(g for g in (ge, gz) if g.strip())
        notes.append(
            f"source wrote {piece} '{shown}'; re-parsed as {new_piece} - the "
            "medial bracket is treated as a typo (a morpheme that occurs "
            "between two other morphemes is not an infix in the normal sense)")
    return w_form, eng, zho, ("; ".join(notes) or None)


_INFIX_SPAN = re.compile(r'<[^>]+>')
_INFIX_RUN = re.compile(r'(?:<[^>]+>)+')


def _host_sides(gloss):
    """The gloss either side of a gloss's single run of bracket spans, or None."""
    if len(_INFIX_RUN.findall(gloss)) != 1:
        return None
    before, after = _INFIX_RUN.split(gloss)
    return before.strip('-'), after.strip('-')


def _split_glossed_host(form, form_infixes, en_gloss, en_infixes, zh_gloss,
                        zh_infixes, ca_reduplication, report):
    """Morphemes for a piece whose infix (or run of adjacent infixes,
    's<in><ta>tapul') sits inside host letters and whose
    gloss names the host on BOTH sides of the bracket; None for every other
    piece (those keep the older split, which glues the two sides together).
    Maintainer's rulings of 2026-12-16 (page "Why morpheme glosses disagree
    with word glosses"):

    * card 1, the same gloss both sides ('s<m>malu', 'make<AF>make'): "Gloss
      the morpheme once (make, not makemake)" -> s-malu 'make';
    * card 2, two different glosses ('m<n>ddengu', 'AF<PFV>dry'): "Split into
      two morphemes, each with its own source gloss" -> m 'AF', ddengu 'dry';
    * card 3, each side glossed by its own letters in Kanakanavu
      ('k<um>a-kʉn', 'K<AF>A-eat'): "Gloss it Ca / Ca重疊, as the rest of NTU
      Kanakanavu does" -> k-a 'Ca' / 'Ca重疊' (ca_reduplication=True only for
      Kanakanavu).

    A piece whose gloss languages disagree on which of these it is, or that
    glosses by letters outside Kanakanavu, is left to the older split and
    counted in report."""
    if len(_INFIX_RUN.findall(form)) != 1:
        return None
    if ((en_gloss and len(en_infixes) != len(form_infixes))
            or (zh_gloss and len(zh_infixes) != len(form_infixes))):
        return None
    before_form, after_form = _INFIX_RUN.split(form)
    if not before_form or not after_form:
        return None
    kinds = {}
    sides = {}
    for lang, gloss in (('eng', en_gloss), ('zho', zh_gloss)):
        if not gloss:
            continue
        side = _host_sides(gloss)
        if side is None:
            return None
        a, b = side
        if not a or not b:
            kinds[lang] = 'one side'
        elif a == b:
            kinds[lang] = 'same'
        elif a.lower() == before_form.lower() and b.lower() == after_form.lower():
            kinds[lang] = 'letters'
        else:
            kinds[lang] = 'different'
        sides[lang] = side
    found = set(kinds.values())
    if not found or found == {'one side'}:
        return None
    infix_ms = [(f'<{fi}>', f'<{en_infixes[i]}>' if en_gloss else '',
                 f'<{zh_infixes[i]}>' if zh_gloss else '')
                for i, fi in enumerate(form_infixes)]
    en_a, en_b = sides.get('eng', ('', ''))
    zh_a, zh_b = sides.get('zho', ('', ''))

    def note(what):
        if report is not None:
            report[what] = report.get(what, 0) + 1

    if found == {'same'}:
        note('host glossed the same both sides: glossed once')
        return [*infix_ms, (f'{before_form}-{after_form}', en_a, zh_a)]
    if found == {'letters'} and ca_reduplication:
        note('host glossed by its letters: Ca / Ca重疊')
        return [*infix_ms, (f'{before_form}-{after_form}',
                          'Ca' if en_gloss else '', 'Ca重疊' if zh_gloss else '')]
    if found == {'different'}:
        note('host glossed differently either side: split in two')
        return [*infix_ms, (before_form, en_a, zh_a), (after_form, en_b, zh_b)]
    note('host glossed both sides, no ruling covers it: left glued '
         + '/'.join(f'{k}={v}' for k, v in sorted(kinds.items())))
    return None


def realign_infix_glosses(parts, *gloss_parts_lists, report=None):
    """Move a word's infix gloss brackets onto the pieces that hold the infixes.

    NTU sometimes writes the bracket on the other side of a hyphen from the
    infix: 'm-<n>angan' glossed '<PFV>AF-take'. Paired at the hyphen, 'm' gets
    '<PFV>AF' and '<n>angan' gets 'take', and no bracket is left for the infix's
    own gloss. Maintainer 2026-12-16, card 4: "Give the bracketed gloss to the
    infix and the rest to the prefix". Applied only when a gloss has as many
    pieces and as many brackets as the form but in other pieces; the brackets
    are moved, in order, to the front of the gloss of the piece whose infix
    they gloss (or its end, for a piece-final infix). Returns the gloss lists."""
    f_counts = [len(_INFIX_SPAN.findall(p)) for p in parts]
    out = []
    for glosses in gloss_parts_lists:
        g_counts = [len(_INFIX_SPAN.findall(g)) for g in glosses]
        if (len(glosses) != len(parts) or g_counts == f_counts
                or sum(g_counts) != sum(f_counts) or not sum(f_counts)):
            out.append(glosses)
            continue
        spans = [sp for g in glosses for sp in _INFIX_SPAN.findall(g)]
        stripped = [_INFIX_SPAN.sub('', g) for g in glosses]
        new = []
        for p, g, n in zip(parts, stripped, f_counts):
            take, spans = spans[:n], spans[n:]
            if take and p.endswith('>') and not p.startswith('<'):
                new.append(g + ''.join(take))
            else:
                new.append(''.join(take) + g)
        if report is not None:
            report['infix gloss moved to the infix piece'] = (
                report.get('infix gloss moved to the infix piece', 0) + 1)
        out.append(new)
    return out


def expand_infixes(form, en_gloss, zh_gloss, ca_reduplication=False, report=None):
    """Expand a morpheme that carries infix notation into sub-morpheme tuples.

    In the NTU corpus, infixes are written inside angle brackets within the
    surface form (e.g. ``q<n>qda``) and their glosses are likewise bracketed
    in the English and Chinese gloss strings (e.g. ``<PF.PFV>throw``).

    If *form* contains one or more ``<xyz>`` spans this function returns a
    list of ``(form, en, zh)`` tuples:

    * One tuple per infix: form = ``'<xyz>'``, en/zh = the bracketed portion
      of the corresponding gloss string.
    * One trailing tuple for the base: the base form uses ``-`` to mark
      the embedding point(s) (e.g. ``q<n>qda`` → ``q-qda``); leading/trailing
      hyphens are stripped for word-initial/final infixes (``<n>apa`` → ``apa``).
      Annotator-error hyphens immediately after ``>`` in gloss strings are
      also stripped (``<AF>-eat`` → base gloss ``eat``).

    If *form* contains no angle-bracket spans the function returns the
    unchanged triple wrapped in a one-element list.

    Examples
    --------
    >>> expand_infixes('q<n>qda', '<PF.PFV>throw', '<受焦.完成>投下')
    [('<n>', '<PF.PFV>', '<受焦.完成>'), ('q-qda', 'throw', '投下')]

    >>> expand_infixes('s<m>iling', '<AF>-ask', '<主焦>-問')
    [('<m>', '<AF>', '<主焦>'), ('s-iling', 'ask', '問')]

    >>> expand_infixes('m<n>ddengu', 'AF<PFV>dry', '主焦<完成>乾')
    [('<n>', '<PFV>', '<完成>'), ('m-ddengu', 'AFdry', '主焦乾')]
    """
    form_infixes = _INFIX_RE.findall(form)
    if not form_infixes:
        return [(form, en_gloss, zh_gloss)]

    en_infixes = _INFIX_RE.findall(en_gloss)
    zh_infixes = _INFIX_RE.findall(zh_gloss)

    # A bracket can hold infixes joined by '-': 'la<in-i>haib' glossed
    # '<PFV-PFV>pass' is -in- PFV and -i- PFV (maintainer, 2026-09-30). It is
    # split only where each gloss's bracket splits into as many pieces, so
    # every infix keeps a gloss of its own.
    fp, ep, zp = ([x.split('-') for x in xs] for xs in (form_infixes, en_infixes, zh_infixes))
    shape = [len(x) for x in fp]
    if (max(shape) > 1 and all(all(x) for x in fp)
            and all(not g or [len(x) for x in g] == shape for g in (ep, zp))):
        form_infixes = [p for x in fp for p in x]
        en_infixes = [p for x in ep for p in x]
        zh_infixes = [p for x in zp for p in x]

    hosts = _split_glossed_host(form, form_infixes, en_gloss, en_infixes,
                                zh_gloss, zh_infixes, ca_reduplication, report)
    if hosts is not None:
        return hosts

    # Replace each run of consecutive infix spans with '-' to mark the
    # embedding point, then strip leading/trailing '-' for word-initial/final
    # infixes (e.g. '<n>apa' → 'apa', 'q<n>qda' → 'q-qda').
    root_form = re.sub(r'(?:<[^>]+>)+', '-', form).strip('-')

    # Remove the infix gloss spans.  Some annotators write "<AF>-eat" with a
    # spurious leading hyphen; strip that artefact with lstrip.
    root_en = _INFIX_RE.sub('', en_gloss).lstrip('-')
    root_zh = _INFIX_RE.sub('', zh_gloss).lstrip('-')

    result = []
    for i, fi in enumerate(form_infixes):
        # An infix with no bracketed gloss left for it gets no gloss in that
        # language: not its own letters ('<n>'). Maintainer, 2026-12-16, on
        # the infix-gloss page: "Give the infix no gloss in that language,
        # like the rest of the word" (the word has no gloss in that language)
        # and "Give the infix no gloss in that language" (the word gloss has
        # no bracket for the infix). An empty gloss writes no TRANSL.
        ei = f'<{en_infixes[i]}>' if i < len(en_infixes) else ''
        zi = f'<{zh_infixes[i]}>' if i < len(zh_infixes) else ''
        if report is not None and ((en_gloss and i >= len(en_infixes))
                                   or (zh_gloss and i >= len(zh_infixes))):
            report['infix left unglossed: no bracket in the word gloss'] = (
                report.get('infix left unglossed: no bracket in the word gloss', 0) + 1)
        result.append((f'<{fi}>', ei, zi))

    result.append((root_form, root_en, root_zh))
    return result


def extract_notes(text):
    """
    Extract parenthetical commentary from a translation string.

    Recognises both ASCII parentheses ``()`` and full-width ``（）``.

    Parameters
    ----------
    text : str
        The translation string, possibly containing ``(commentary)`` or
        ``（commentary）`` spans.

    Returns
    -------
    cleaned : str
        The translation with all parenthetical spans removed and
        surrounding whitespace normalised.
    notes : str or None
        The original, uncleaned string when any parenthetical content was
        removed, or ``None`` when there was none.
    """
    # Strip innermost parenthetical spans repeatedly so nested commentary like
    # '(*All teachers hit student(s).)' is removed whole rather than leaving a
    # dangling '.)' behind (the inner '(s)' would otherwise terminate a single
    # first-')' match early).
    cleaned = text
    while True:
        stripped = re.sub(r'\s*[(\uff08][^()\uff08\uff09]+[)\uff09]\s*', ' ', cleaned)
        if stripped == cleaned:
            break
        cleaned = stripped
    cleaned = re.sub(r'\s+', ' ', cleaned).strip()
    had_parenthetical = cleaned != re.sub(r'\s+', ' ', text).strip()
    return cleaned, (text if had_parenthetical else None)


def strip_form_parens(text):
    """
    Remove parenthetical spans ``(...)`` from a sentence FORM string.

    Parenthetical words in the original text (e.g. optional elements,
    annotator insertions) have no corresponding ``<W>`` element and
    inflate the surface word count.  This function strips them so that
    the ``<FORM>`` text matches the glossed word sequence.

    Parameters
    ----------
    text : str
        The sentence form string.

    Returns
    -------
    cleaned : str
        The form string with every ``(...)`` span and its surrounding
        whitespace removed, collapsed to a single space between words.
    notes : str or None
        The original unmodified *text* if any parenthetical content was
        removed; ``None`` otherwise.
    """
    cleaned = re.sub(r'\s*\([^)]*\)\s*', ' ', text).strip()
    cleaned = re.sub(r'\s+', ' ', cleaned)
    if cleaned != text:
        return cleaned, text
    return text, None


def add_transl_element(parent, lang, text, *, notes=None, ver=None):
    """
    Create a ``<TRANSL>`` child element on *parent*.

    Translation text is preserved in place. Parentheses may encode natural
    elaboration, agreement notation, or source-authored alternatives, so a
    generic parser cannot safely classify or delete them. Reviewed callers
    may supply a source-backed ``notes`` value or ``ver="alt"`` explicitly.

    Parameters
    ----------
    parent : xml.etree.ElementTree.Element
        The parent XML element.
    lang : str
        BCP-47 language tag written to ``xml:lang``  (e.g. ``"zh"``).
    text : str
        The translation string.

    Returns
    -------
    xml.etree.ElementTree.Element
        The newly created ``<TRANSL>`` element.
    """
    elem = ET.SubElement(parent, "TRANSL")
    elem.set("xml:lang", lang)
    if ver:
        elem.set("ver", ver)
    elem.text = text or ""
    if notes:
        elem.set("notes", notes)
    return elem


def source_notes_from_free(free_entries):
    """Return ordered, unique ``#n`` source annotations.

    The NTU JSON uses ``#n`` lines for source-authored linguistic and
    editorial notes.  They are evidence, not free translations, so callers
    store the returned string on the owning original FORM rather than emit a
    TRANSL element.  Apart from removing the two-character field marker and
    surrounding whitespace, the source text is preserved verbatim.
    """
    notes = []
    seen = set()
    for entry in free_entries or []:
        if not isinstance(entry, str) or entry[:2] != "#n":
            continue
        note = entry[2:].strip()
        if note and note not in seen:
            seen.add(note)
            notes.append(f"source note: {note}")
    return " | ".join(notes) or None


def merge_notes(*notes):
    """Join non-empty note strings without duplicating identical values."""
    merged = []
    seen = set()
    for note in notes:
        if note and note not in seen:
            seen.add(note)
            merged.append(note)
    return " | ".join(merged) or None
