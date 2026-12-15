"""Write Metadata/article_headings.csv: each article's printed language heading.

Every magazine article prints a heading near the top of its first page (or the
second page of a spread): the language's own name, then its Chinese name, e.g.
"kari Truku 太魯閣語", "lrekai zoko wathakongadavadavane 多納魯凱語",
"pinaiwanan 排灣語 a penucunugan 文樂方言". The Chinese name decides the
language and dialect. segment_articles.py reads the table; a heading whose
source block text changes is refused there.

Maintainer, 2026-12-12: "Yes, take the language and dialect from the article's
own heading given in the source."

Run after prepare_build.py has written data/processed/articles.jsonl:
    python CodeAndDocs/scripts/make_article_headings.py
"""

from __future__ import annotations

import re

from ilrdf_common import PROCESSED_FILES, ROOT, read_jsonl, sha256_text, write_csv

OUTPUT = ROOT / "CodeAndDocs/Metadata/article_headings.csv"
FIELDS = ["article_id", "page", "block_ids", "heading_text", "heading_sha256", "chinese_name", "language", "dialect"]

# Chinese language names as printed in the headings -> (FormosanBank language, dialect).
# A dialect-specific name wins over a bare language name in the same heading.
HEADING_NAMES = {
    "秀姑巒阿美語": ("Amis", "Xiuguluan"), "阿美秀姑巒語": ("Amis", "Xiuguluan"),
    "南勢阿美語": ("Amis", "Southern"), "海岸阿美語": ("Amis", "Coastal"), "馬蘭阿美語": ("Amis", "Malan"),
    "阿美語": ("Amis", "unknown"),
    "賽考利克泰雅語": ("Atayal", "Sekolik"), "澤敖利泰雅語": ("Atayal", "Zeaol"), "汶水泰雅語": ("Atayal", "Wenshui"),
    "四季泰雅語": ("Atayal", "FourSeasons"), "四季語泰雅": ("Atayal", "FourSeasons"), "泰雅語": ("Atayal", "unknown"),
    "巒群布農語": ("Bunun", "Luanqun"), "郡群布農語": ("Bunun", "Junqun"), "卡群布農語": ("Bunun", "Kaqun"),
    "布農語": ("Bunun", "unknown"),
    "卡那卡那富語": ("Kanakanavu", "Kanakanavu"), "噶瑪蘭語": ("Kavalan", "Kavalan"),
    "南排灣語": ("Paiwan", "Southern"), "北排灣語": ("Paiwan", "Northern"), "東排灣語": ("Paiwan", "Eastern"),
    "中排灣語": ("Paiwan", "Central"), "文樂方言": ("Paiwan", "Central"), "排灣語": ("Paiwan", "unknown"),
    "西群卑南語": ("Puyuma", "Xiqun"), "南王卑南語": ("Puyuma", "Nanwang"), "建和卑南語": ("Puyuma", "Jianhe"),
    "卑南語": ("Puyuma", "unknown"),
    "霧台魯凱語": ("Rukai", "Wutai"), "萬山魯凱語": ("Rukai", "Wanshan"), "茂林魯凱語": ("Rukai", "Maolin"),
    "多納魯凱語": ("Rukai", "Dona"), "大武魯凱語": ("Rukai", "Dawu"), "東魯凱語": ("Rukai", "Eastern"),
    "魯凱語": ("Rukai", "unknown"),
    "拉阿魯哇語": ("Saaroa", "Saaroa"), "賽夏語": ("Saisiyat", "Saisiyat"), "撒奇萊雅語": ("Sakizaya", "Sakizaya"),
    "德鹿谷賽德克語": ("Seediq", "DeluValley"), "德路固賽德克語": ("Seediq", "DeluValley"),
    "德固達雅賽德克語": ("Seediq", "Tegudaya"), "都達賽德克語": ("Seediq", "Duda"), "賽德克語": ("Seediq", "unknown"),
    "邵語": ("Thao", "Thao"), "太魯閣語": ("Truku", "Truku"), "鄒語": ("Tsou", "Tsou"),
    "雅美語": ("Yami", "Yami"), "達悟語": ("Yami", "Yami"), "達悟族語": ("Yami", "Yami"), "雅美(達悟)語": ("Yami", "Yami"),
}
HAN_RUN = re.compile(r"[一-鿿()（）]+")
SKIP_TYPES = {"navigation", "page_number"}


def heading_names(text: str) -> list[str]:
    return [run for run in HAN_RUN.findall(text) if run in HEADING_NAMES]


def pick(names: list[str]) -> tuple[str, str] | None:
    if not names:
        return None
    readings = [HEADING_NAMES[n] for n in names]
    specific = [r for r in readings if r[1] != "unknown"]
    chosen = specific[0] if specific else readings[0]
    if any(r[0] != chosen[0] for r in readings):
        return None  # two languages in one heading: not a heading
    return chosen


def find_heading(article: dict, blocks: list[dict]) -> dict | None:
    start = int(article["page_start"])
    pages = {start, min(start + 1, int(article["page_end"]))}
    page_blocks = sorted(
        (b for b in blocks if b["issue_id"] == article["issue_id"] and int(b["page_number"]) in pages
         and b["script_class"] not in SKIP_TYPES),
        key=lambda b: (int(b["page_number"]), int(b["block_order"])),
    )
    for index, block in enumerate(page_blocks):
        group = [block]
        text = block["clean_text"]
        if not heading_names(text) and index + 1 < len(page_blocks):
            # A heading split across two extracted lines: "kari Truku" / "太魯閣語 ...".
            nxt = page_blocks[index + 1]
            if nxt["page_number"] == block["page_number"] and re.match(r"[一-鿿]", nxt["clean_text"]) \
                    and re.search(r"[A-Za-z’']", text) and not HAN_RUN.search(text):
                group, text = [block, nxt], text + " " + nxt["clean_text"]
        names = heading_names(text)
        # A heading is short and names one language; body sentences and lists are not headings.
        # Chinese sentence punctuation marks running text or a list of languages, never a heading.
        if not names or len(text) > 90 or "人次" in text or re.search(r"[，。、；]", text):
            continue
        reading = pick(names)
        if reading is None:
            continue
        return {
            "article_id": article["article_id"],
            "page": block["page_number"],
            "block_ids": "|".join(b["block_id"] for b in group),
            "heading_text": text,
            "heading_sha256": sha256_text(text),
            "chinese_name": "|".join(names),
            "language": reading[0],
            "dialect": reading[1],
        }
    return None


def main() -> None:
    blocks = read_jsonl(PROCESSED_FILES["blocks"])
    rows = []
    for article in read_jsonl(PROCESSED_FILES["articles"]):
        if article.get("source_family") == "ilrdf_news_excerpt":
            continue
        found = find_heading(article, blocks)
        if found:
            rows.append(found)
    write_csv(OUTPUT, rows, FIELDS)
    print(f"make_article_headings: {len(rows)} headings written to {OUTPUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
