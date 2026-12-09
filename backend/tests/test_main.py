import unittest
from unittest.mock import patch

from fastapi import HTTPException

from app.main import (
    SearchRequest,
    _marketplace_links,
    _rank_with_openrouter,
    _search_google_books,
)


class SearchTests(unittest.TestCase):
    def test_google_books_only_exposes_provider_confirmed_pdf_downloads(self):
        payload = {
            "items": [
                {
                    "volumeInfo": {"title": "Public Edition", "authors": ["A. Author"]},
                    "accessInfo": {
                        "pdf": {
                            "isAvailable": True,
                            "downloadLink": "https://books.example/public.pdf",
                        }
                    },
                },
                {
                    "volumeInfo": {"title": "Preview Only"},
                    "accessInfo": {
                        "pdf": {
                            "isAvailable": False,
                            "downloadLink": "https://books.example/restricted.pdf",
                        }
                    },
                },
            ]
        }
        with patch("app.main._http_json", return_value=payload):
            results = _search_google_books("romance")

        self.assertEqual(results[0]["pdf_url"], "https://books.example/public.pdf")
        self.assertIsNone(results[1]["pdf_url"])

    def test_marketplace_links_search_for_title_and_author(self):
        links = _marketplace_links("Moonlit Hearts", ["A. Author"])
        self.assertIn("Moonlit+Hearts+A.+Author", links["Amazon"])
        self.assertEqual(
            set(links),
            {
                "Amazon", "Barnes & Noble", "Bookshop.org", "Google Play Books",
                "Kobo", "Apple Books", "ThriftBooks", "AbeBooks",
            },
        )
        self.assertIn("Moonlit+Hearts+A.+Author", links["Kobo"])

    def test_openrouter_candidates_are_validated_before_return(self):
        candidate = {
            "title": "A Real Book",
            "authors": ["A. Author"],
            "description": "",
            "published_year": "",
            "source": "Google Books",
            "catalog_url": "https://books.example/item",
            "pdf_url": None,
            "ocean_pdf_url": "https://books.example/ocean.pdf",
            "auralibry_audiobook_url": "https://books.example/audiobook",
            "cover_url": "",
        }
        response = {
            "choices": [{
                "message": {
                    "content": (
                        '{"recommendations":['
                        '{"candidate_index":8,"reason":"Invalid index"},'
                        '{"candidate_index":0,"reason":"Matches the requested mood"}]}'
                    )
                }
            }]
        }
        with patch.dict("os.environ", {"OPENROUTER_API_KEY": "test-key"}), patch(
            "app.main._http_json", return_value=response
        ):
            results = _rank_with_openrouter(SearchRequest(keywords="slow burn"), [candidate])

        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["title"], "A Real Book")
        self.assertEqual(results[0]["reason"], "Matches the requested mood")
        self.assertIn("Amazon", results[0]["marketplace_links"])
        self.assertEqual(
            results[0]["ocean_pdf_url"],
            "https://books.example/ocean.pdf",
        )
        self.assertEqual(
            results[0]["auralibry_audiobook_url"],
            "https://books.example/audiobook",
        )

    def test_missing_openrouter_key_is_reported(self):
        with patch.dict("os.environ", {}, clear=True):
            with self.assertRaises(HTTPException) as error:
                _rank_with_openrouter(SearchRequest(keywords="romance"), [])
        self.assertEqual(error.exception.status_code, 503)


if __name__ == "__main__":
    unittest.main()
