from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "CodeAndDocs/scripts"))

import crawl_ebooks  # noqa: E402
from ilrdf_common import FetchResult  # noqa: E402


class StaticFetcher:
    def __init__(self, result: FetchResult) -> None:
        self.result = result

    def get(self, url: str) -> FetchResult:
        return self.result


class SaveIfOkTest(unittest.TestCase):
    def test_does_not_persist_error_page_body(self) -> None:
        result = FetchResult(
            url="https://example.test/missing.js",
            status=404,
            content_type="text/html",
            content=b"<html><title>Not found</title></html>",
            final_url="https://example.test/missing.js",
            headers={"Date": "volatile"},
        )
        inventory: list[dict] = []
        with tempfile.TemporaryDirectory() as tmp_dir:
            path = Path(tmp_dir) / "missing.js"
            crawl_ebooks.save_if_ok(
                StaticFetcher(result),
                result.url,
                path,
                inventory,
                "kita",
                "Kita3",
                "probe",
            )
            self.assertFalse(path.exists())

        self.assertEqual(len(inventory), 1)
        self.assertEqual(inventory[0]["http_status"], 404)


if __name__ == "__main__":
    unittest.main()
