from __future__ import annotations

import csv
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "CodeAndDocs/scripts"))

import ilrdf_common  # noqa: E402


class StableResponseHeadersTest(unittest.TestCase):
    def test_excludes_volatile_response_headers(self) -> None:
        headers = {
            "Date": "Wed, 22 Jul 2026 07:10:44 GMT",
            "Content-Type": "application/javascript",
            "Content-Length": "42",
            "ETag": '"source-version"',
            "Server": "Apache",
            "Set-Cookie": "session=volatile",
        }

        self.assertEqual(
            ilrdf_common.stable_response_headers(headers),
            {
                "Content-Length": "42",
                "Content-Type": "application/javascript",
                "ETag": '"source-version"',
            },
        )


class DurableResponseContentTest(unittest.TestCase):
    def test_normalizes_dynamic_ilrdf_html_fields(self) -> None:
        result = ilrdf_common.FetchResult(
            url="https://www.ilrdf.org.tw/basic/",
            status=200,
            content_type="text/html; charset=UTF-8",
            content=(
                '<input name="vc" value="abcdef">\t\r\n'
                '瀏覽人次：2,216,011&nbsp;網頁更新日期：2026/07/17&nbsp;今日日期：2026/07/22\t\r\n'
                '<p>unchanged CRLF</p>\r\n'
            ).encode(),
            final_url="https://www.ilrdf.org.tw/basic/",
            headers={},
        )

        self.assertEqual(
            ilrdf_common.durable_response_content(result).decode(),
            '<input name="vc" value="[dynamic]">\n'
            '瀏覽人次：[dynamic]&nbsp;網頁更新日期：2026/07/17&nbsp;今日日期：[dynamic]\n'
            '<p>unchanged CRLF</p>\r\n',
        )

    def test_omits_dynamic_error_page_body_from_inventory_evidence(self) -> None:
        result = ilrdf_common.FetchResult(
            url="https://www.ilrdf.org.tw/missing",
            status=404,
            content_type="text/html",
            content=b"dynamic error page",
            final_url="https://www.ilrdf.org.tw/missing",
            headers={},
        )

        row = ilrdf_common.inventory_row(result)

        self.assertEqual((row["bytes"], row["sha256"]), (0, ""))

    def test_sorts_sitemap_entries_by_location(self) -> None:
        result = ilrdf_common.FetchResult(
            url="https://www.ilrdf.org.tw/sitemap.xml",
            status=200,
            content_type="application/xml",
            content=(
                '<?xml version="1.0"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
                '<url><loc>https://example.test/z</loc></url>'
                '<url><loc>https://example.test/a</loc></url>'
                '</urlset>'
            ).encode(),
            final_url="https://www.ilrdf.org.tw/sitemap.xml",
            headers={},
        )

        content = ilrdf_common.durable_response_content(result).decode()

        self.assertLess(content.index("https://example.test/a"), content.index("https://example.test/z"))

    def test_normalizes_robots_line_endings(self) -> None:
        result = ilrdf_common.FetchResult(
            url="https://www.ilrdf.org.tw/robots.txt",
            status=200,
            content_type="text/plain",
            content=b"User-agent: *\r\nAllow: /\r\n",
            final_url="https://www.ilrdf.org.tw/robots.txt",
            headers={},
        )

        self.assertEqual(
            ilrdf_common.durable_response_content(result),
            b"User-agent: *\nAllow: /\n",
        )


class LanguageMappingTest(unittest.TestCase):
    def test_maps_kita_three_source_labels_to_canonical_dialects(self) -> None:
        expected = {
            "Pinuyumayan ngaiyan i Puyuma 南王卑南語": ("Puyuma", "Nanwang"),
            "’Oponoho Drekai vaha 萬山魯凱語": ("Rukai", "Wanshan"),
            "na senavalj a kai 北排灣語": ("Paiwan", "Northern"),
            "teldrɨdrɨkanɨ 茂林魯凱語": ("Rukai", "Maolin"),
            "swadrekay wathakongadavane 多納魯凱語": ("Rukai", "Dona"),
            "pinaiwanan a penucunugan 排灣語文樂方言": ("Paiwan", "Central"),
            "tinarakasavakan a pinuyumayan 建和卑南語": ("Puyuma", "Jianhe"),
        }
        for label, (language, dialect) in expected.items():
            with self.subTest(label=label):
                mapped = ilrdf_common.detect_language(label)
                self.assertIsNotNone(mapped)
                self.assertEqual((mapped["name"], mapped["dialect"]), (language, dialect))

    def test_maps_tousvusvutu_four_source_labels_to_canonical_dialects(self) -> None:
        expected = {
            "卡群布農語": ("Bunun", "Kaqun"),
            "德鹿谷賽德克語": ("Seediq", "DeluValley"),
            "德路固賽德克語": ("Seediq", "DeluValley"),
            "德固達雅賽德克語": ("Seediq", "Tegudaya"),
            "都達賽德克語": ("Seediq", "Duda"),
            "kari Truku 太魯閣語": ("Truku", "Truku"),
            "西群卑南語": ("Puyuma", "Xiqun"),
            "Bubukun 郡群布農語": ("Bunun", "Junqun"),
            "MalasTakbanuaz 巒群布農語": ("Bunun", "Luanqun"),
            "南排灣語": ("Paiwan", "Southern"),
            "大武魯凱語": ("Rukai", "Dawu"),
            "東排灣語": ("Paiwan", "Eastern"),
        }
        for label, (language, dialect) in expected.items():
            with self.subTest(label=label):
                mapped = ilrdf_common.detect_language(label)
                self.assertIsNotNone(mapped)
                self.assertEqual((mapped["name"], mapped["dialect"]), (language, dialect))


class MergeInventoryTest(unittest.TestCase):
    def test_preserves_timestamp_when_source_evidence_is_unchanged(self) -> None:
        fields = ilrdf_common.CSV_FIELDS["url_inventory"]
        with tempfile.TemporaryDirectory() as tmp_dir:
            inventory_path = Path(tmp_dir) / "url_inventory.csv"
            existing = {field: "" for field in fields}
            existing.update(
                {
                    "url": "https://example.test/source",
                    "issue_id": "Kita3",
                    "http_status": "200",
                    "sha256": "abc123",
                    "crawl_timestamp_utc": "2026-07-22T07:00:00+00:00",
                }
            )
            ilrdf_common.write_csv(inventory_path, [existing], fields)
            refreshed = dict(existing)
            refreshed["crawl_timestamp_utc"] = "2026-07-22T08:00:00+00:00"

            with patch.dict(ilrdf_common.PROCESSED_FILES, {"url_inventory": inventory_path}):
                ilrdf_common.merge_inventory([refreshed])

            with inventory_path.open(newline="", encoding="utf-8-sig") as handle:
                row = next(csv.DictReader(handle))
            self.assertEqual(row["crawl_timestamp_utc"], existing["crawl_timestamp_utc"])

    def test_refreshes_timestamp_when_source_hash_changes(self) -> None:
        fields = ilrdf_common.CSV_FIELDS["url_inventory"]
        with tempfile.TemporaryDirectory() as tmp_dir:
            inventory_path = Path(tmp_dir) / "url_inventory.csv"
            existing = {field: "" for field in fields}
            existing.update(
                {
                    "url": "https://example.test/source",
                    "issue_id": "Kita3",
                    "http_status": "200",
                    "sha256": "old",
                    "crawl_timestamp_utc": "2026-07-22T07:00:00+00:00",
                }
            )
            ilrdf_common.write_csv(inventory_path, [existing], fields)
            refreshed = dict(existing)
            refreshed.update(
                {
                    "sha256": "new",
                    "crawl_timestamp_utc": "2026-07-22T08:00:00+00:00",
                }
            )

            with patch.dict(ilrdf_common.PROCESSED_FILES, {"url_inventory": inventory_path}):
                ilrdf_common.merge_inventory([refreshed])

            with inventory_path.open(newline="", encoding="utf-8-sig") as handle:
                row = next(csv.DictReader(handle))
            self.assertEqual(row["crawl_timestamp_utc"], refreshed["crawl_timestamp_utc"])

    def test_duplicate_observations_compare_the_final_row_to_existing_evidence(self) -> None:
        fields = ilrdf_common.CSV_FIELDS["url_inventory"]
        with tempfile.TemporaryDirectory() as tmp_dir:
            inventory_path = Path(tmp_dir) / "url_inventory.csv"
            existing = {field: "" for field in fields}
            existing.update(
                {
                    "url": "https://example.test/source",
                    "issue_id": "issue",
                    "http_status": "200",
                    "sha256": "same",
                    "notes": "final observation",
                    "crawl_timestamp_utc": "2026-07-22T07:00:00+00:00",
                }
            )
            ilrdf_common.write_csv(inventory_path, [existing], fields)
            interim = dict(existing, notes="interim observation", crawl_timestamp_utc="2026-07-22T08:00:00+00:00")
            final = dict(existing, crawl_timestamp_utc="2026-07-22T08:01:00+00:00")

            with patch.dict(ilrdf_common.PROCESSED_FILES, {"url_inventory": inventory_path}):
                ilrdf_common.merge_inventory([interim, final])

            with inventory_path.open(newline="", encoding="utf-8-sig") as handle:
                row = next(csv.DictReader(handle))
            self.assertEqual(row["crawl_timestamp_utc"], existing["crawl_timestamp_utc"])

    def test_transport_failure_does_not_replace_successful_inventory_evidence(self) -> None:
        fields = ilrdf_common.CSV_FIELDS["url_inventory"]
        with tempfile.TemporaryDirectory() as tmp_dir:
            inventory_path = Path(tmp_dir) / "url_inventory.csv"
            existing = {field: "" for field in fields}
            existing.update(
                {
                    "url": "https://example.test/source",
                    "http_status": "200",
                    "sha256": "source",
                    "crawl_timestamp_utc": "2026-07-22T07:00:00+00:00",
                }
            )
            ilrdf_common.write_csv(inventory_path, [existing], fields)
            failed = dict(existing, http_status="0", sha256="", crawl_timestamp_utc="2026-07-22T08:00:00+00:00")

            with patch.dict(ilrdf_common.PROCESSED_FILES, {"url_inventory": inventory_path}):
                ilrdf_common.merge_inventory([failed])

            with inventory_path.open(newline="", encoding="utf-8-sig") as handle:
                row = next(csv.DictReader(handle))
            self.assertEqual((row["http_status"], row["sha256"]), ("200", "source"))


if __name__ == "__main__":
    unittest.main()
