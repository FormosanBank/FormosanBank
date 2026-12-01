"""ePark's dialect editions, named and coded from FormosanBank's dialects.csv.

ePark (web.klokah.tw) numbers its dialect editions, and the source files carry
that number ("01 南勢阿美語.csv"). EDITIONS says which registered dialect each
number is; the numbering is ePark's own and is not in dialects.csv. The names
and the glottocodes come from the repository's dialects.csv (the registry at the
repository root), so a correction there reaches this corpus's build.
"""

import csv
from pathlib import Path

DIALECTS_CSV = Path(__file__).resolve().parents[3] / "dialects.csv"

# ePark edition number -> (Language, Official) as in dialects.csv. Official is
# "" for a language with a single variety. There is no edition 12.
EDITIONS = {
    "01": ("Amis", "Southern"),
    "02": ("Amis", "Xiuguluan"),
    "03": ("Amis", "Coastal"),
    "04": ("Amis", "Malan"),
    "05": ("Amis", "Hengchun"),
    "06": ("Atayal", "Sekolik"),
    "07": ("Atayal", "Zeaol"),
    "08": ("Atayal", "Wenshui"),
    "09": ("Atayal", "Wanda"),
    "10": ("Atayal", "FourSeasons"),
    "11": ("Atayal", "YilanZeaol"),
    "13": ("Saisiyat", ""),
    "14": ("Thao", ""),
    "15": ("Seediq", "Duda"),
    "16": ("Seediq", "Tegudaya"),
    "17": ("Seediq", "DeluValley"),
    "18": ("Bunun", "Zhuoqun"),
    "19": ("Bunun", "Kaqun"),
    "20": ("Bunun", "Tanqun"),
    "21": ("Bunun", "Luanqun"),
    "22": ("Bunun", "Junqun"),
    "23": ("Paiwan", "Eastern"),
    "24": ("Paiwan", "Northern"),
    "25": ("Paiwan", "Central"),
    "26": ("Paiwan", "Southern"),
    "27": ("Rukai", "Eastern"),
    "28": ("Rukai", "Wutai"),
    "29": ("Rukai", "Dawu"),
    "30": ("Rukai", "Dona"),
    "31": ("Rukai", "Maolin"),
    "32": ("Rukai", "Wanshan"),
    "33": ("Truku", ""),
    "34": ("Kavalan", ""),
    "35": ("Tsou", ""),
    "36": ("Kanakanavu", ""),
    "37": ("Saaroa", ""),
    "38": ("Puyuma", "Nanwang"),
    "39": ("Puyuma", "Zhiben"),
    "40": ("Puyuma", "Xiqun"),
    "41": ("Puyuma", "Jianhe"),
    "42": ("Yami", ""),
    "43": ("Sakizaya", ""),
}


def _registry(dialects_csv=None) -> dict:
    """dialects.csv as {(Language, Official): row}."""
    with open(dialects_csv or DIALECTS_CSV, newline="", encoding="utf-8") as handle:
        return {(row["Language"], (row.get("Official") or "").strip()): row
                for row in csv.DictReader(handle)}


def _stem(language: str, dialect: str) -> str:
    """The XML file name (without .xml) of an edition: <Dialect>_<Language>, or <Language>."""
    return f"{dialect}_{language}" if dialect else language


def edition_names(dialects_csv=None) -> dict:
    """{edition number: file stem}, in edition order, e.g. {"01": "Southern_Amis"}.

    Every edition must be a row of dialects.csv: a renamed or missing dialect
    stops the build here instead of producing a file with an unregistered name.
    """
    registry = _registry(dialects_csv)
    names = {}
    for number, (language, dialect) in EDITIONS.items():
        if (language, dialect) not in registry:
            raise KeyError(f"ePark edition {number} ({language}, {dialect or 'no dialect'}) "
                           "is not a row of dialects.csv")
        names[number] = _stem(language, dialect)
    return names


def glottocodes(dialects_csv=None) -> dict:
    """{file stem: glottocode} for every edition ("" when dialects.csv has none)."""
    registry = _registry(dialects_csv)
    edition_names(dialects_csv)  # same check
    return {_stem(language, dialect): (registry[(language, dialect)].get("glottocode") or "").strip()
            for language, dialect in EDITIONS.values()}
