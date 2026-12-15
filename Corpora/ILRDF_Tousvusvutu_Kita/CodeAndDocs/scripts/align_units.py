from __future__ import annotations

import re

import source_components

from ilrdf_common import (
    CSV_FIELDS,
    PROCESSED_FILES,
    clean_text,
    detect_language,
    han_count,
    latin_count,
    load_config,
    one_line_text,
    parse_args,
    read_jsonl,
    write_csv,
    write_jsonl,
)


CHINESE_HEADING_RE = re.compile(
    r"^(本篇詞彙|本篇例句|詞根|延伸學習|族語挑戰賽|原住民族語言學習刊物|工作站|最前線|"
    r"高級|中高級|優級|初級|中級|年|月|季|學習|王少妤|執行長|製作協力|劇照提供|"
    r"董事會|教育推廣組|文化小百科|交誼活動|健康與福祉|觀賞|編輯|編輯顧問|發行單位|地址|電話|ISBN|ISSN)"
)

NOISE_RE = re.compile(
    r"(https?://|www\.|@|%[0-9A-Fa-f]{2}|\b(ISSN|ISBN|ILRDF|Copyright)\b)",
    re.I,
)
DUPLICATE_FORM_CLEANUP_ROWS: list[dict] = []


# Source-evidenced fragments that are page captions, answer-key residue, or
# English reference-title continuations rather than standalone Formosan body.
NON_BODY_SOURCE_BLOCK_IDS = {
    "toxsvxsvxtx01_p010_b017",
    "toxsvxsvxtx01_p010_b245",
    "toxsvxsvxtx01_p010_b248",
    "toxsvxsvxtx01_p011_b001",
    "toxsvxsvxtx01_p011_b003",
    "toxsvxsvxtx01_p011_b004",
    "toxsvxsvxtx01_p011_b005",
    "toxsvxsvxtx01_p011_b006",
    "toxsvxsvxtx01_p011_b007",
    "toxsvxsvxtx01_p011_b008",
    "toxsvxsvxtx01_p011_b009",
    "toxsvxsvxtx01_p011_b010",
    "toxsvxsvxtx01_p011_b011",
    "toxsvxsvxtx01_p011_b013",
    "toxsvxsvxtx02_p044_b048",
    "toxsvxsvxtx01_p059_b006",
    "toxsvxsvxtx01_p059_b009",
    "toxsvxsvxtx01_p059_b011",
    "toxsvxsvxtx01_p059_b012",
    "toxsvxsvxtx03_p057_b003",
    "toxsvxsvxtx03_p057_b004",
    "toxsvxsvxtx03_p057_b006",
    "toxsvxsvxtx03_p054_b009",
    "toxsvxsvxtx03_p054_b033",
    "toxsvxsvxtx03_p054_b035",
    "toxsvxsvxtx03_p054_b038",
    "toxsvxsvxtx03_p055_b006",
    "toxsvxsvxtx03_p055_b007",
    "toxsvxsvxtx03_p055_b008",
    "toxsvxsvxtx03_p055_b009",
    "toxsvxsvxtx03_p055_b010",
    "toxsvxsvxtx03_p055_b020",
    "toxsvxsvxtx03_p055_b021",
    "toxsvxsvxtx03_p055_b022",
    "toxsvxsvxtx03_p055_b023",
    "toxsvxsvxtx03_p055_b024",
    "toxsvxsvxtx03_p059_b042",
    "toxsvxsvxtx03_p125_b042",
    "Kita1_p024_b043",
    "Kita1_p025_b043",
    "Kita2_p024_b036",
    "Kita2_p024_b037",
    "Kita2_p024_b024",
    "Kita2_p024_b031",
    "Kita2_p025_b024",
    "Kita2_p025_b031",
    # Kita3 pp.50–51 repeat a multilingual medal table. These four labels
    # resemble sentence text but are table-side Atayal/Thao labels, not the
    # Central Paiwan article that begins later on the spread.
    "Kita3_p050_b006",
    "Kita3_p050_b009",
    "Kita3_p050_b012",
    "Kita3_p050_b029",
    "Kita3_p051_b006",
    "Kita3_p051_b009",
    "Kita3_p051_b012",
    "Kita3_p051_b029",
}

NON_BODY_CHINESE_BLOCK_IDS = {
    "toxsvxsvxtx01_p011_b025",
    "toxsvxsvxtx01_p011_b026",
    "toxsvxsvxtx01_p011_b027",
    "Kita2_p017_b019",
    "Kita2_p017_b021",
    "Kita2_p043_b007",
    "Kita2_p043_b009",
}

SOURCE_BACKED_SHORT_TRANSLATION_BLOCK_IDS = {
    "toxsvxsvxtx03_p057_b034",
    "toxsvxsvxtx04_p028_b012",
    "toxsvxsvxtx04_p028_b016",
    "toxsvxsvxtx04_p028_b019",
    "toxsvxsvxtx04_p028_b028",
    "toxsvxsvxtx04_p029_b013",
    "toxsvxsvxtx04_p029_b016",
    "toxsvxsvxtx04_p029_b019",
    "toxsvxsvxtx04_p029_b022",
    "toxsvxsvxtx04_p029_b033",
}

MIXED_CHINESE_TRANSLATION_BLOCK_IDS = {
    "toxsvxsvxtx02_p018_b056",
    "toxsvxsvxtx02_p018_b060",
    "toxsvxsvxtx02_p018_b061",
}

CHINESE_BLOCK_REPLACEMENTS = {
    "Kita2_p037_b015": "請從以下的食材圈出製作醃魚的材料！",
}

MIXED_FORMOSAN_BLOCK_REPLACEMENTS = {
    "toxsvxsvxtx04_p008_b012": "(o sakacowat",
    "toxsvxsvxtx04_p008_b018": "Iingkay ko",
    "toxsvxsvxtx04_p008_b019": "i 2019 a mihcaan,",
    "toxsvxsvxtx04_p035_b023": "184 ku umase",
}

CHART_COUNT_MIXED_RE = re.compile(r"^ku umase\s+([\d,]+)\s*人$")

MIXED_BLOCK_SPLITS = {
    "toxsvxsvxtx01_p011_b014": ("miaranau cu ku na Kaosiung-sʉ Namasia-ci tumatuturu kari Kanakanavu.", "我在高雄市那瑪夏區教卡那卡那富語已經很久了。"),
    "toxsvxsvxtx01_p011_b016": ("niaranai ku Kaosiung iavatu cumacʉ’ʉra kasua.", "我從高雄來看你。"),
    "toxsvxsvxtx01_p011_b021": ("ka’anʉ kipatʉsʉ masini, tia pai’e’i nuari.", "現在不努力，將來會後悔。"),
    "toxsvxsvxtx01_p011_b023": ("kipatʉsʉin kasu ia, tia ku kipatʉsʉ kangvang.", "你如果努力，我也會努力。"),
    "toxsvxsvxtx01_p011_b024": ("kipatʉsʉa! tia cu kasu makacʉkʉna.", "加油!你將要抵達了。"),
    "toxsvxsvxtx02_p029_b035": ("mapushaz qumbu painan.", "在地人： 大約二十"),
    "toxsvxsvxtx02_p030_b038": ("shduu, pathathawawan!", "在地人： 沒問題，來，笑一"),
    "toxsvxsvxtx02_p030_b056": ("makikalhiwan itia sa mashashu a lisia qa?", "Tuba： 請問有別的顏色"),
    "toxsvxsvxtx02_p030_b067": ("sa tuali?", "Tuba： 可不可以用信用卡"),
    "toxsvxsvxtx02_p031_b009": ("ua, numa sa akaanin thuini?", "服務生： 好的，今天想吃什麼"),
    "toxsvxsvxtx02_p031_b035": ("ua, muhiaw piarurunik ihun.", "服務生： 好的，馬上幫您準"),
    "toxsvxsvxtx02_p031_b056": ("makikalhiwan itia sa WiFi isa ianan qa?", "Tuba： 請問房間裡有提供"),
    "toxsvxsvxtx02_p031_b057": ("", "WiFi 嗎？"),
    "toxsvxsvxtx02_p031_b061": ("itia, khaa itia sa WiFi.", "櫃檯"),
}

FORMOSAN_WORD_RE = re.compile(r"[A-Za-zÀ-ÖØ-öø-ÿʉʔʕɁɂɐ-ʯ’']+")
SINGLE_FORMOSAN_LETTER_RE = re.compile(r"[A-Za-zÀ-ÖØ-öø-ÿʉʔʕɁɂɐ-ʯ’']")


KITA_SDG_PANELS = [
    {
        "sdg": "SDG1",
        "title": ["Kita1_p012_b010", "Kita1_p012_b008"],
        "title_chinese": ["Kita1_p012_b009"],
        "description": ["Kita1_p012_b005", "Kita1_p012_b006"],
        "description_chinese": ["Kita1_p012_b007"],
    },
    {
        "sdg": "SDG2",
        "title": ["Kita1_p012_b004", "Kita1_p012_b029"],
        "title_chinese": ["Kita1_p012_b030"],
        "description": ["Kita1_p012_b001", "Kita1_p012_b002"],
        "description_chinese": ["Kita1_p012_b003"],
    },
    {
        "sdg": "SDG3",
        "title": ["Kita1_p012_b016", "Kita1_p012_b011"],
        "title_chinese": ["Kita1_p012_b012"],
        "description": ["Kita1_p012_b013", "Kita1_p012_b014"],
        "description_chinese": ["Kita1_p012_b015"],
    },
    {
        "sdg": "SDG4",
        "title": ["Kita1_p012_b022", "Kita1_p012_b017"],
        "title_chinese": ["Kita1_p012_b018"],
        "description": ["Kita1_p012_b019", "Kita1_p012_b020"],
        "description_chinese": ["Kita1_p012_b021"],
    },
    {
        "sdg": "SDG5",
        "title": ["Kita1_p012_b025", "Kita1_p012_b023"],
        "title_chinese": ["Kita1_p012_b024"],
        "description": ["Kita1_p012_b026", "Kita1_p012_b027"],
        "description_chinese": ["Kita1_p012_b028"],
    },
    {
        "sdg": "SDG6",
        "title": ["Kita1_p013_b038", "Kita1_p013_b035", "Kita1_p013_b036"],
        "title_chinese": ["Kita1_p013_b037"],
        "description": ["Kita1_p013_b032", "Kita1_p013_b033"],
        "description_chinese": ["Kita1_p013_b034"],
    },
    {
        "sdg": "SDG7",
        "title": ["Kita1_p013_b045", "Kita1_p013_b043"],
        "title_chinese": ["Kita1_p013_b044"],
        "description": ["Kita1_p013_b039", "Kita1_p013_b040", "Kita1_p013_b041"],
        "description_chinese": ["Kita1_p013_b042"],
    },
    {
        "sdg": "SDG8",
        "title": ["Kita1_p013_b051", "Kita1_p013_b046"],
        "title_chinese": ["Kita1_p013_b047"],
        "description": ["Kita1_p013_b048", "Kita1_p013_b049"],
        "description_chinese": ["Kita1_p013_b050"],
    },
    {
        "sdg": "SDG9",
        "title": ["Kita1_p013_b060", "Kita1_p013_b057", "Kita1_p013_b058"],
        "title_chinese": ["Kita1_p013_b059"],
        "description": ["Kita1_p013_b052", "Kita1_p013_b053", "Kita1_p013_b054"],
        "description_chinese": ["Kita1_p013_b055", "Kita1_p013_b056"],
    },
    {
        "sdg": "SDG10",
        "title": ["Kita1_p014_b007", "Kita1_p014_b001"],
        "title_chinese": ["Kita1_p014_b002"],
        "description": ["Kita1_p014_b003", "Kita1_p014_b004", "Kita1_p014_b005"],
        "description_chinese": ["Kita1_p014_b006"],
    },
    {
        "sdg": "SDG11",
        "title": ["Kita1_p014_b012", "Kita1_p014_b008"],
        "title_chinese": ["Kita1_p014_b009"],
        "description": ["Kita1_p014_b010"],
        "description_chinese": ["Kita1_p014_b011"],
    },
    {
        "sdg": "SDG12",
        "title": ["Kita1_p014_b018", "Kita1_p014_b013"],
        "title_chinese": ["Kita1_p014_b014"],
        "description": ["Kita1_p014_b015", "Kita1_p014_b016"],
        "description_chinese": ["Kita1_p014_b017"],
    },
    {
        "sdg": "SDG13",
        "title": ["Kita1_p014_b025", "Kita1_p014_b019"],
        "title_chinese": ["Kita1_p014_b020"],
        "description": ["Kita1_p014_b021", "Kita1_p014_b022", "Kita1_p014_b023"],
        "description_chinese": ["Kita1_p014_b024"],
    },
    {
        "sdg": "SDG14",
        "title": ["Kita1_p015_b033", "Kita1_p015_b030", "Kita1_p015_b031"],
        "title_chinese": ["Kita1_p015_b032"],
        "description": ["Kita1_p015_b027", "Kita1_p015_b028"],
        "description_chinese": ["Kita1_p015_b029"],
    },
    {
        "sdg": "SDG15",
        "title": ["Kita1_p015_b038", "Kita1_p015_b034"],
        "title_chinese": ["Kita1_p015_b035"],
        "description": ["Kita1_p015_b036"],
        "description_chinese": ["Kita1_p015_b037"],
    },
    {
        "sdg": "SDG16",
        "title": ["Kita1_p015_b044", "Kita1_p015_b042"],
        "title_chinese": ["Kita1_p015_b043"],
        "description": ["Kita1_p015_b039", "Kita1_p015_b040"],
        "description_chinese": ["Kita1_p015_b041"],
    },
    {
        "sdg": "SDG17",
        "title": ["Kita1_p015_b050", "Kita1_p015_b048"],
        "title_chinese": ["Kita1_p015_b049"],
        "description": ["Kita1_p015_b045", "Kita1_p015_b046"],
        "description_chinese": ["Kita1_p015_b047"],
    },
]

def looks_like_layout_noise(text: str) -> bool:
    text = one_line_text(text)
    if not text:
        return True
    if NOISE_RE.search(text):
        return True
    letters = latin_count(text)
    if letters < 3:
        return True
    tokens = re.findall(r"\S+", text)
    if len(tokens) >= 24:
        single_letter_tokens = sum(1 for token in tokens if re.fullmatch(r"[A-Za-zÀ-ÖØ-öø-ÿʉʔʕɁɂɐ-ʯ]", token))
        if single_letter_tokens / len(tokens) >= 0.45:
            return True
    if len(text) > 120 and letters / max(len(text), 1) < 0.35:
        return True
    return False


def looks_like_letter_spaced_formosan(text: str) -> bool:
    text = one_line_text(text)
    if not text or NOISE_RE.search(text) or han_count(text):
        return False
    tokens = re.findall(r"\S+", text)
    if len(tokens) < 8:
        return False
    single_letter_tokens = sum(1 for token in tokens if SINGLE_FORMOSAN_LETTER_RE.fullmatch(token))
    return single_letter_tokens >= 8 and single_letter_tokens / len(tokens) >= 0.55


def looks_like_extraction_ligature_artifact(text: str) -> bool:
    compact = re.sub(r"\s+", "", one_line_text(text).lower())
    if len(compact) < 3 or "ff" not in compact:
        return False
    return set(compact) <= {"b", "f", "i", "l", "t"}


SINGLE_SOURCE_CHAR = r"[A-Za-zÀ-ÖØ-öø-ÿʉʔʕɁɂɐ-ʯ0-9'’]"
LETTER_SPACED_RUN_RE = re.compile(
    rf"(?<!\S)(?:{SINGLE_SOURCE_CHAR}\s+){{5,}}{SINGLE_SOURCE_CHAR}(?=$|[\s,.;:!?，。；：])"
)
LETTER_SPACED_SOURCE_REPAIRS = {
    "taRaqitannayencumincumai": "taRaqitan na yencumin cu mai",
    "nayencuminseRaynebianya": "na yencumin seRay nebian ya",
}


def collapse_letter_spaced_source_runs(text: str) -> tuple[str, int]:
    count = 0

    def repl(match: re.Match[str]) -> str:
        nonlocal count
        count += 1
        return re.sub(r"\s+", "", match.group(0))

    return LETTER_SPACED_RUN_RE.sub(repl, text), count


def repair_collapsed_letter_spaced_source_runs(text: str) -> tuple[str, int]:
    count = 0
    repaired = text
    for collapsed, restored in LETTER_SPACED_SOURCE_REPAIRS.items():
        occurrences = repaired.count(collapsed)
        if occurrences:
            repaired = repaired.replace(collapsed, restored)
            count += occurrences
    return repaired, count


def clean_formosan_unit_text(text: str) -> tuple[str, list[str]]:
    actions: list[str] = []
    cleaned = text

    bullet_count = cleaned.count("●")
    if bullet_count:
        cleaned = re.sub(r"\s*●\s*", " ", cleaned)
        actions.append(f"removed_bullet_marker:{bullet_count}")

    cleaned, letter_spaced_count = collapse_letter_spaced_source_runs(cleaned)
    if letter_spaced_count:
        actions.append(f"collapsed_letter_spaced_runs:{letter_spaced_count}")

    cleaned, repaired_letter_spaced_count = repair_collapsed_letter_spaced_source_runs(cleaned)
    if repaired_letter_spaced_count:
        actions.append(f"repaired_collapsed_letter_spaced_runs:{repaired_letter_spaced_count}")

    cleaned = re.sub(r"\s+([,.;:!?，。；：])", r"\1", cleaned)
    cleaned = re.sub(r"\s{2,}", " ", cleaned).strip()
    return cleaned, actions


def looks_like_scrambled_exercise_fragment(text: str) -> bool:
    text = one_line_text(text)
    if re.fullmatch(r"(?:[A-Z]\.\s*){2,}", text):
        return True
    return text.count("/") >= 2 and " / " in text


def has_excessive_digit_noise(text: str) -> bool:
    digits = sum(ch.isdigit() for ch in text)
    return digits > max(8, len(text) * 0.40)


def is_language_label_text(text: str) -> bool:
    if not detect_language(text):
        return False
    if han_count(text) > 0:
        return True

    words = FORMOSAN_WORD_RE.findall(text)
    sentence_like = len(words) >= 5 or re.search(r"[,;:()\"“”’、，]", text)
    sentence_like = sentence_like or (len(words) >= 3 and re.search(r"[.!?？！]", text))
    if sentence_like:
        return False
    return len(text) <= 80


def block_is_known_non_body_artifact(block: dict) -> bool:
    text = one_line_text(block.get("clean_text", ""))
    if block.get("block_id") in NON_BODY_SOURCE_BLOCK_IDS:
        return True
    if text.lower() == "read":
        return True
    if re.fullmatch(r"\d{1,2}:\d{2}", text):
        return True
    if looks_like_extraction_ligature_artifact(text):
        return True
    if re.fullmatch(r"\(?Principles of M[aā]ori Data Sovereignty", text, re.I):
        return True
    if re.search(r"\bAns:", text):
        return True
    if looks_like_scrambled_exercise_fragment(text):
        return True
    if text.startswith("Dmeangal hnang Kah,mdudul phnang Kari(paah"):
        return True
    if re.fullmatch(r"SSPW\(paah iril o .+", text):
        return True
    if re.fullmatch(r"Sîng-hông、Bûn-lī）", text):
        return True
    return False


def formosan_block_text(block: dict) -> str:
    if "reviewed_role" in block:
        return block["clean_text"]
    replacement = MIXED_FORMOSAN_BLOCK_REPLACEMENTS.get(block.get("block_id", ""))
    if replacement is not None:
        return replacement
    return block.get("clean_text", "")


def chinese_block_text(block: dict) -> str:
    if "reviewed_role" in block:
        return block["clean_text"]
    replacement = CHINESE_BLOCK_REPLACEMENTS.get(block.get("block_id", ""))
    if replacement is not None:
        return replacement
    return block.get("clean_text", "")


def split_mixed_source_block(block: dict) -> list[dict]:
    if "reviewed_role" in block:
        return [block]
    reviewed = source_components.reviewed_components(block)
    if reviewed is not None:
        return reviewed
    split = MIXED_BLOCK_SPLITS.get(block.get("block_id", ""))
    if split is None:
        match = CHART_COUNT_MIXED_RE.fullmatch(one_line_text(block.get("clean_text", "")))
        if match:
            split = (f"{match.group(1)} ku umase", "人")
    if split is None:
        return [block]

    formosan_text, chinese_text = split
    out: list[dict] = []
    if formosan_text:
        formosan = dict(block)
        formosan["clean_text"] = formosan_text
        formosan["script_class"] = "formosan_latin"
        formosan["likely_section_type"] = "article_body"
        formosan["split_component"] = "formosan_from_mixed"
        out.append(formosan)
    if chinese_text:
        chinese = dict(block)
        chinese["clean_text"] = chinese_text
        chinese["script_class"] = "chinese_han"
        chinese["likely_section_type"] = "chinese_translation"
        chinese["split_component"] = "chinese_from_mixed"
        out.append(chinese)
    return out


def block_is_formosan_body(block: dict) -> bool:
    if "reviewed_role" in block:
        return block["reviewed_role"] == "form"
    text = formosan_block_text(block)
    if block_is_known_non_body_artifact(block):
        return False
    if not text or han_count(text):
        return False
    if "\ufffd" in text or re.search(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", text):
        return False
    if looks_like_layout_noise(text):
        return False
    if has_excessive_digit_noise(text):
        return False
    if is_language_label_text(text):
        return False
    if block.get("script_class") not in {"formosan_latin", "mixed"}:
        return False
    if block.get("likely_section_type") in {"navigation", "page_number", "footer"}:
        return False
    return True


def block_is_letter_spaced_formosan_body(block: dict) -> bool:
    if "reviewed_role" in block:
        return block["reviewed_role"] == "form"
    text = formosan_block_text(block)
    if block_is_known_non_body_artifact(block):
        return False
    if not text or han_count(text):
        return False
    if "\ufffd" in text or re.search(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", text):
        return False
    if not looks_like_letter_spaced_formosan(text):
        return False
    if has_excessive_digit_noise(text):
        return False
    if block.get("script_class") not in {"formosan_latin", "mixed"}:
        return False
    if block.get("likely_section_type") in {"navigation", "page_number", "footer"}:
        return False
    return True


def block_is_formosan_source_text(block: dict) -> bool:
    return block_is_formosan_body(block) or block_is_letter_spaced_formosan_body(block)


def block_is_misclassified_latin_formosan_body(block: dict) -> bool:
    if "reviewed_role" in block:
        return False
    text = formosan_block_text(block)
    if block_is_known_non_body_artifact(block):
        return False
    if not text or han_count(text) or NOISE_RE.search(text):
        return False
    if "\ufffd" in text or re.search(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", text):
        return False
    if latin_count(text) < 3:
        return False
    if has_excessive_digit_noise(text):
        return False
    if is_language_label_text(text):
        return False
    if block.get("script_class") not in {"english_latin", "unknown"}:
        return False
    if block.get("likely_section_type") in {"navigation", "page_number", "footer"}:
        return False
    return True


def block_is_contextual_formosan_source(block: dict, previous_block: dict | None, next_block: dict | None) -> bool:
    if block_is_formosan_source_text(block):
        return True
    if not block_is_misclassified_latin_formosan_body(block):
        return False
    if next_block is not None and block_is_chinese_body(next_block):
        return True
    return any(
        neighbor is not None and block_is_formosan_source_text(neighbor)
        for neighbor in (previous_block, next_block)
    )


def block_is_chinese_body(block: dict) -> bool:
    if "reviewed_role" in block:
        return block["reviewed_role"] == "translation"
    if block.get("block_id") in NON_BODY_CHINESE_BLOCK_IDS:
        return False
    text = chinese_block_text(block)
    if "\ufffd" in text or re.search(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", text):
        return False
    if re.search(r"\b(ISSN|ISBN|ILRDF|Copyright|Youtube|Facebook|Instagram)\b", text, re.I):
        return False
    if block.get("likely_section_type") == "navigation":
        return False
    if block.get("block_id") in MIXED_CHINESE_TRANSLATION_BLOCK_IDS:
        return han_count(text) > 0
    return block.get("script_class") == "chinese_han"


def chinese_is_heading_or_metadata(text: str, block_id: str = "") -> bool:
    text = one_line_text(text)
    if not text:
        return False
    if block_id in SOURCE_BACKED_SHORT_TRANSLATION_BLOCK_IDS:
        return False
    if re.fullmatch(r"[」』）)、，。！？；：\s]+", text):
        return True
    if re.search(r"(譯者|劇照提供|照片提供|研究發展組|教育推廣組)[：:]", text):
        return True
    if re.match(r"^(?:(?:照片|圖片)(?:提供|來源)|劇照提供|攝影)[／/|｜：:]", text):
        return True
    if re.search(r"(系統畫面|劇照|照片|圖片|圖像)$", text):
        return True
    if re.fullmatch(r"(高級|中高級|優級|初級|中級)\s*[\u3400-\u9fff]{0,12}語", text):
        return True
    if re.fullmatch(r"[A-Za-zÀ-ÖØ-öø-ÿʉʔʕɁɂɐ-ʯ’']+\s+(字根|重疊詞|延伸詞)\s+.+", text):
        return True
    if re.fullmatch(r"人(?:\s*[\d,]+)?", text):
        return True
    if CHINESE_HEADING_RE.fullmatch(text):
        return True
    if len(text) <= 15 and text.endswith("語"):
        return True
    if len(text) <= 4 and not re.search(r"[。！？；，、]", text):
        return True
    return False


def plausible_translation_pair(formosan: str, chinese: str, chinese_block_ids: list[str] | None = None) -> tuple[bool, str]:
    if not chinese:
        return False, "no_chinese_counterpart"
    source_backed_short_label = bool(
        set(chinese_block_ids or []).intersection(SOURCE_BACKED_SHORT_TRANSLATION_BLOCK_IDS)
    )
    if source_backed_short_label:
        return True, ""
    if chinese_is_heading_or_metadata(chinese):
        return False, "chinese_heading_or_metadata_not_emitted"
    if len(re.findall(r"[\u3400-\u4dbf\u4e00-\u9fff]", chinese)) <= 2 and len(formosan) > 12:
        return False, "translation_length_mismatch_not_emitted"
    if len(re.findall(r"[A-Za-zÀ-ÖØ-öø-ÿʉʔʕɁɂɐ-ʯ’']+", formosan)) <= 1 and len(chinese) > 20:
        return False, "vocabulary_explanation_not_emitted_as_translation"
    flen = len(formosan)
    clen = len(chinese)
    if flen > 80 and clen < 12:
        return False, "translation_length_mismatch_not_emitted"
    if clen > 80 and flen < 12:
        return False, "translation_length_mismatch_not_emitted"
    ratio = max(flen / max(clen, 1), clen / max(flen, 1))
    if ratio > 12:
        return False, "translation_length_mismatch_not_emitted"
    if ratio > 7 and (flen > 50 or clen > 50):
        return False, "translation_length_mismatch_not_emitted"
    return True, ""


def split_sentences(text: str, chinese: bool = False) -> list[str]:
    text = one_line_text(text)
    if not text:
        return []
    if chinese:
        pieces = re.split(r"(?<=[。！？])\s*", text)
    else:
        pieces = re.split(r"(?<=[.!?])\s+", text)
    return [p.strip() for p in pieces if p.strip()]


def make_unit(article: dict, order: int, formosan_blocks: list[dict], chinese_blocks: list[dict], method: str, confidence: str, warning: str = "") -> dict:
    f_raw = clean_text("\n".join(formosan_block_text(b) for b in formosan_blocks), collapse_newlines=True)
    c_raw = clean_text("\n".join(chinese_block_text(b) for b in chinese_blocks if b.get("translation_language", "zho") != "eng"), collapse_newlines=True)
    e_raw = clean_text("\n".join(chinese_block_text(b) for b in chinese_blocks if b.get("translation_language") == "eng"), collapse_newlines=True)
    f_text, f_text_actions = clean_formosan_unit_text(one_line_text(f_raw))
    c_text = one_line_text(c_raw)
    mixed_warning = "mixed_han_formosan_fragment_extracted" if any(
        b.get("block_id", "") in MIXED_FORMOSAN_BLOCK_REPLACEMENTS
        or b.get("split_component") == "formosan_from_mixed"
        for b in formosan_blocks
    ) else ""
    letter_spaced_warning = "letter_spaced_source_text_retained" if any(
        looks_like_letter_spaced_formosan(formosan_block_text(b)) for b in formosan_blocks
    ) else ""
    misclassified_latin_warning = "misclassified_latin_source_text_retained" if any(
        block_is_misclassified_latin_formosan_body(b) for b in formosan_blocks
    ) else ""
    cleanup_warning = ";".join(f_text_actions)
    warning = ";".join(x for x in [warning, mixed_warning, letter_spaced_warning, misclassified_latin_warning, cleanup_warning] if x)
    pages = [int(b[key]) for b in formosan_blocks + chinese_blocks for key in ("page_number", "source_page_end") if key in b]
    block_ids = list(dict.fromkeys(
        block_id for b in formosan_blocks + chinese_blocks
        for block_id in b.get("source_block_ids", [b["block_id"]])
    ))
    page_urls = sorted({b["page_url"] for b in formosan_blocks + chinese_blocks if b.get("page_url")})
    unit_kind = "paragraph" if len(f_text) > 60 or len(c_text) > 60 else "sentence"
    if not c_text:
        unit_kind = "monolingual_paragraph" if len(f_text) > 60 else "monolingual_sentence"
    if method.startswith("fallback"):
        unit_kind = "article" if method == "fallback_article" else "page"
    return {
        "article_id": article["article_id"],
        "unit_id": f"{article['article_id']}_u{order:03}",
        "unit_order": order,
        "issue_id": article["issue_id"],
        "page_number_start": min(pages) if pages else article.get("page_start", ""),
        "page_number_end": max(pages) if pages else article.get("page_end", ""),
        "unit_type": unit_kind,
        "formosan_unit_raw": f_raw,
        "formosan_unit_clean": f_text,
        "chinese_unit_raw": c_raw,
        "chinese_unit_clean": c_text,
        "english_unit_raw_if_present": e_raw,
        "english_unit_clean_if_present": one_line_text(e_raw),
        "alignment_method": method,
        "alignment_confidence": confidence,
        "source_page_urls": "|".join(page_urls),
        "source_block_ids": "|".join(block_ids),
        "form_component_ids": [source_components.source_component_key(b) for b in formosan_blocks],
        "translation_component_ids": [source_components.source_component_key(b) for b in chinese_blocks],
        "source_segment": 0,
        "translation_alternates": [value for b in formosan_blocks for value in b.get("translation_alternates", [])],
        "form_alternates": [value for b in formosan_blocks for value in b.get("form_alternates", [])],
        "words": [word for b in formosan_blocks for word in b.get("words", [])],
        "variant_of": next((b["variant_of"] for b in formosan_blocks if b.get("variant_of")), ""),
        "source_notes": "\n".join(dict.fromkeys(
            b["source_notes"] for b in formosan_blocks + chinese_blocks if b.get("source_notes")
        )),
        "parse_warnings": warning,
    }


def append_unit(units: list[dict], article: dict, formosan_blocks: list[dict], chinese_blocks: list[dict], method: str, confidence: str, warning: str = "") -> None:
    unit = make_unit(article, len(units) + 1, formosan_blocks, chinese_blocks, method, confidence, warning)
    if not unit["formosan_unit_clean"]:
        return
    if any(han_count(formosan_block_text(b)) and b.get("reviewed_role") != "form" for b in formosan_blocks):
        raise ValueError(f"unreviewed mixed-script FORM: {unit['source_block_ids']}")
    if formosan_blocks and all(b.get("reviewed_role") == "form" for b in formosan_blocks):
        units.append(unit)
        return
    if looks_like_layout_noise(unit["formosan_unit_clean"]):
        if unit["chinese_unit_clean"]:
            unit["parse_warnings"] = ";".join(
                x for x in [unit.get("parse_warnings", ""), "translated_layout_noise_retained"] if x
            )
            units.append(unit)
            return
        if "letter_spaced_source_text_retained" in (unit.get("parse_warnings") or ""):
            unit["parse_warnings"] = ";".join(
                x for x in [unit.get("parse_warnings", ""), "layout_spaced_source_retained_without_translation"] if x
            )
            units.append(unit)
            return
        return
    # Split only when both sides have an obvious one-to-one sentence count.
    if unit["chinese_unit_clean"]:
        f_sentences = split_sentences(unit["formosan_unit_clean"], chinese=False)
        c_sentences = split_sentences(unit["chinese_unit_clean"], chinese=True)
        if 1 < len(f_sentences) == len(c_sentences) <= 5:
            if any(looks_like_layout_noise(f_sentence) for f_sentence in f_sentences):
                units.append(unit)
                return
            child_checks = [plausible_translation_pair(f_sentence, c_sentence)[0] for f_sentence, c_sentence in zip(f_sentences, c_sentences)]
            if not all(child_checks):
                units.append(unit)
                return
            for segment, (f_sentence, c_sentence) in enumerate(zip(f_sentences, c_sentences), start=1):
                child = dict(unit)
                child["source_segment"] = segment
                child["unit_id"] = f"{article['article_id']}_u{len(units) + 1:03}"
                child["unit_order"] = len(units) + 1
                child["unit_type"] = "sentence"
                child["formosan_unit_raw"] = f_sentence
                child["formosan_unit_clean"] = f_sentence
                child["chinese_unit_raw"] = c_sentence
                child["chinese_unit_clean"] = c_sentence
                child["parse_warnings"] = ";".join(x for x in [warning, "sentence_split_equal_counts"] if x)
                units.append(child)
            return
    units.append(unit)


def renumber_units(article: dict, units: list[dict]) -> list[dict]:
    out = []
    for order, unit in enumerate(units, start=1):
        renumbered = dict(unit)
        renumbered["unit_id"] = f"{article['article_id']}_u{order:03}"
        renumbered["unit_order"] = order
        out.append(renumbered)
    return out


def article_span(article: dict, start: int, end: int) -> dict:
    span = dict(article)
    span["page_start"] = start
    span["page_end"] = end
    return span


def required_blocks(block_by_id: dict[str, dict], block_ids: list[str], role: str = "form") -> list[dict]:
    missing = [block_id for block_id in block_ids if block_id not in block_by_id]
    if missing:
        raise ValueError(f"missing required source blocks: {', '.join(missing)}")
    result = []
    for block_id in block_ids:
        block = block_by_id[block_id]
        parts = source_components.reviewed_components(block)
        if parts is None:
            result.append(block)
        else:
            result.extend(part for part in parts if part["reviewed_role"] == role)
    return result


def append_source_ordered_unit(units: list[dict], article: dict, formosan_blocks: list[dict], chinese_blocks: list[dict], warning: str) -> None:
    unit = make_unit(
        article,
        len(units) + 1,
        formosan_blocks,
        chinese_blocks,
        "source_visual_order",
        "0.94",
        warning,
    )
    if unit["formosan_unit_clean"]:
        units.append(unit)


def append_kita_sdg_panel_units(units: list[dict], article: dict, blocks: list[dict]) -> None:
    block_by_id = {block["block_id"]: block for block in blocks}
    warning = "kita_sdg_panel_visual_order_repaired"
    for panel in KITA_SDG_PANELS:
        append_source_ordered_unit(
            units,
            article,
            required_blocks(block_by_id, panel["title"]),
            required_blocks(block_by_id, panel["title_chinese"], "translation"),
            warning,
        )
        append_source_ordered_unit(
            units,
            article,
            required_blocks(block_by_id, panel["description"]),
            required_blocks(block_by_id, panel["description_chinese"], "translation"),
            warning,
        )


def align_kita_sdg_article(article: dict, blocks: list[dict]) -> list[dict]:
    # The flipbook search text for the SDG inventory pages duplicates spreads
    # and orders floating SDG labels after their panels. Keep the source-visible
    # panel order from the rendered PDF, then let the generic aligner handle the
    # surrounding prose and exercises.
    units: list[dict] = []
    units.extend(align_article_generic(article_span(article, 11, 11), blocks))
    append_kita_sdg_panel_units(units, article, blocks)
    units.extend(align_article_generic(article_span(article, 16, 17), blocks))
    return renumber_units(article, units)


def align_kita2_christmas_article(article: dict, blocks: list[dict]) -> list[dict]:
    units: list[dict] = []
    block_by_id = {block["block_id"]: block for block in blocks}
    append_source_ordered_unit(
        units,
        article,
        required_blocks(block_by_id, ["Kita2_p024_b036", "Kita2_p024_b037"]),
        required_blocks(block_by_id, ["Kita2_p024_b035"], "translation"),
        "kita2_christmas_title_visual_order_repaired",
    )
    units.extend(align_article_generic(article, blocks))
    return renumber_units(article, units)


def apply_reviewed_placement(blocks: list[dict]) -> list[dict]:
    """Move reviewed components with place_before ahead of the named source block."""
    movers = [b for b in blocks if b.get("place_before")]
    if not movers:
        return blocks
    rest = [b for b in blocks if not b.get("place_before")]
    for target in dict.fromkeys(b["place_before"] for b in movers):
        index = next((i for i, b in enumerate(rest) if b.get("block_id") == target), None)
        if index is None:
            raise ValueError(f"reviewed placement target not in article: {target}")
        group = [b for b in movers if b["place_before"] == target]
        rest[index:index] = group
    return rest


# Punctuation printed straight after a footnote number (cikiw¹!) is a text block
# of its own in the e-book's text (b035 "…malowiday5", b036 ","), and the
# aligner drops blocks that hold only punctuation. Join such a block to the
# Formosan block before it when that block's source text ended in a digit that
# the review removed as a footnote marker. Maintainer, 2026-12-14 (card
# r8-footnote-punct): "Fix by the rule (restore all 10)".
PUNCTUATION_ONLY_RE = re.compile(r"[.,!?:;”’\"]+")


def ends_in_removed_footnote(block: dict) -> bool:
    source = one_line_text(block.get("raw_text") or "")
    kept = one_line_text(block.get("clean_text") or "")
    return bool(re.search(r"[^\W\d_]['’”]?\d{1,2}$", source)) and not re.search(r"\d$", kept)


def attach_footnote_punctuation(blocks: list[dict]) -> list[dict]:
    out: list[dict] = []
    for block in blocks:
        text = one_line_text(block.get("clean_text") or "")
        previous = out[-1] if out else None
        if (
            previous is not None
            and "reviewed_role" not in block
            and PUNCTUATION_ONLY_RE.fullmatch(text)
            and block_is_formosan_source_text(previous)
            and ends_in_removed_footnote(previous)
        ):
            joined = dict(previous)
            joined["clean_text"] = previous["clean_text"].rstrip() + text
            joined["footnote_punctuation_block"] = block.get("block_id", "")
            out[-1] = joined
            continue
        out.append(block)
    return out


def align_article_generic(article: dict, blocks: list[dict]) -> list[dict]:
    relevant = [
        b for b in blocks
        if b["issue_id"] == article["issue_id"]
        and int(article["page_start"]) <= int(b["page_number"]) <= int(article["page_end"])
    ]
    relevant.sort(key=lambda b: (int(b["page_number"]), int(b["block_order"])))
    relevant = source_components.distinct_source_blocks(relevant)
    relevant = source_components.layout_components(article["article_id"], relevant, blocks)
    relevant = [child for block in relevant for child in split_mixed_source_block(block)]
    relevant = apply_reviewed_placement(relevant)
    relevant = attach_footnote_punctuation(relevant)
    units = []
    pending_formosan: list[dict] = []
    i = 0
    while i < len(relevant):
        block = relevant[i]
        previous_block = relevant[i - 1] if i > 0 else None
        next_block = relevant[i + 1] if i + 1 < len(relevant) else None
        if block_is_contextual_formosan_source(block, previous_block, next_block):
            if block.get("starts_unit") and pending_formosan:
                append_unit(units, article, pending_formosan, [], "monolingual_formosan_block", "0.78", "reviewed_next_unit_boundary")
                pending_formosan = []
            pending_formosan.append(block)
            if block.get("ends_unit"):
                append_unit(units, article, pending_formosan, [], "reviewed_source_layout", "1.00")
                pending_formosan = []
            i += 1
            continue
        if block_is_chinese_body(block) and pending_formosan:
            chinese_blocks = [block]
            j = i + 1
            while (
                j < len(relevant)
                and not chinese_blocks[-1].get("ends_unit")
                and block_is_chinese_body(relevant[j])
                and (relevant[j].get("reviewed_role") == "translation" or not chinese_is_heading_or_metadata(chinese_block_text(relevant[j]), relevant[j].get("block_id", "")))
            ):
                chinese_blocks.append(relevant[j])
                j += 1
            candidate = make_unit(article, len(units) + 1, pending_formosan, chinese_blocks, "adjacent_block", "0.78")
            plausible, warning = plausible_translation_pair(
                candidate["formosan_unit_clean"],
                candidate["chinese_unit_clean"],
                [b.get("block_id", "") for b in chinese_blocks],
            )
            if any(b.get("reviewed_role") == "translation" for b in chinese_blocks):
                plausible, warning = True, ""
            if plausible:
                confidence = "0.78" if len(pending_formosan) <= 2 and len(chinese_blocks) <= 2 else "0.68"
                append_unit(units, article, pending_formosan, chinese_blocks, "adjacent_block", confidence)
            elif warning == "translation_length_mismatch_not_emitted" and looks_like_layout_noise(candidate["formosan_unit_clean"]):
                append_unit(units, article, pending_formosan, chinese_blocks, "adjacent_block", "0.58", warning)
            else:
                append_unit(units, article, pending_formosan, [], "monolingual_formosan_block", "0.52", warning)
            pending_formosan = []
            i = j
            continue
        if block_is_chinese_body(block):
            pending_formosan = []
        i += 1

    if pending_formosan:
        append_unit(units, article, pending_formosan, [], "monolingual_formosan_block", "0.52", "no_adjacent_chinese_counterpart")
    return [u for u in units if u["formosan_unit_clean"]]


def align_article(article: dict, blocks: list[dict]) -> list[dict]:
    if article.get("article_id") == "kita_01_003":
        return align_kita_sdg_article(article, blocks)
    if article.get("article_id") == "kita_02_005":
        return align_kita2_christmas_article(article, blocks)
    return align_article_generic(article, blocks)


def dedupe_article_units(article: dict, units: list[dict]) -> list[dict]:
    by_source: dict[tuple, list[dict]] = {}
    for unit in units:
        key = (
            tuple(unit["form_component_ids"]), tuple(unit["translation_component_ids"]),
            unit["formosan_unit_clean"], unit["chinese_unit_clean"],
        )
        by_source.setdefault(key, []).append(unit)

    kept: list[dict] = []
    for group in by_source.values():
        if len(group) == 1:
            kept.append(group[0])
            continue
        best = group[0]
        kept.append(best)
        for unit in group:
            if unit is best:
                continue
            DUPLICATE_FORM_CLEANUP_ROWS.append(
                {
                    "article_id": article.get("article_id", ""),
                    "dropped_unit_id": unit.get("unit_id", ""),
                    "kept_unit_id": best.get("unit_id", ""),
                    "formosan_unit_clean": unit["formosan_unit_clean"],
                    "dropped_chinese_unit_clean": unit.get("chinese_unit_clean", ""),
                    "kept_chinese_unit_clean": best.get("chinese_unit_clean", ""),
                    "reason": "same_reviewed_source_occurrence",
                }
            )

    out: list[dict] = []
    for unit in sorted(kept, key=lambda u: int(u.get("unit_order") or 0)):
        renumbered = dict(unit)
        renumbered["unit_order"] = len(out) + 1
        renumbered["unit_id"] = f"{article['article_id']}_u{len(out) + 1:03}"
        out.append(renumbered)
    return out


def duplicate_form_score(unit: dict) -> tuple[int, int, int, int, int, int]:
    form = unit.get("formosan_unit_clean", "")
    chinese = unit.get("chinese_unit_clean", "")
    plausible, _ = plausible_translation_pair(form, chinese)
    return (
        1 if chinese else 0,
        1 if plausible else 0,
        0 if chinese_is_heading_or_metadata(chinese) else 1,
        -len(re.findall(r"[。！？]", chinese)),
        -len(chinese),
        -int(unit.get("unit_order") or 0),
    )


def main() -> None:
    args = parse_args()
    load_config(args.config)
    articles = read_jsonl(PROCESSED_FILES["articles"])
    blocks = read_jsonl(PROCESSED_FILES["blocks"])
    units: list[dict] = []
    for article in articles:
        if not article.get("ISO_639_3"):
            continue
        units.extend(dedupe_article_units(article, align_article(article, blocks)))
    write_jsonl(PROCESSED_FILES["aligned"], units)
    write_csv(PROCESSED_FILES["duplicate_form_cleanup"], DUPLICATE_FORM_CLEANUP_ROWS, CSV_FIELDS["duplicate_form_cleanup"])
    print(f"align_units: wrote {len(units)} aligned units")


if __name__ == "__main__":
    main()
