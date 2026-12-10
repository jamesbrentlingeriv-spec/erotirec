import unittest
from unittest.mock import patch

from fastapi import HTTPException

from app.main import (
    SearchRequest,
    _marketplace_links,
    _rank_with_openrouter,
    _search_open_library,
)


class SearchTests(unittest.TestCase):
    def test_open_library_returns_catalog_records(self):
        payload = {
            "docs": [{
                "key": "/works/OL123W",
                "title": "Public Edition",
                "author_name": ["A. Author"],
                "first_publish_year": 2023,
                "edition_key": ["OL456M"],
            }]
        }
        with patch("app.main._http_json", return_value=payload):
            results = _search_open_library("romance")

        self.assertEqual(results[0]["source"], "Open Library")
        self.assertEqual(results[0]["title"], "Public Edition")
        self.assertEqual(results[0]["authors"], ["A. Author"])
        self.assertEqual(results[0]["published_year"], "2023")
        self.assertEqual(results[0]["catalog_url"], "https://openlibrary.org/works/OL123W")
        self.assertIsNone(results[0]["pdf_url"])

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
            "source": "Open Library",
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

    def test_open_library_handles_null_fields(self):
        payload = {
            "docs": [{
                "key": None,
                "title": None,
                "author_name": None,
                "first_publish_year": None,
                "edition_key": None,
            }]
        }
        with patch("app.main._http_json", return_value=payload):
            results = _search_open_library("romance")

        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["title"], "Untitled")
        self.assertEqual(results[0]["authors"], [])
        self.assertEqual(results[0]["published_year"], "")
        self.assertEqual(results[0]["catalog_url"], "")
        self.assertEqual(results[0]["cover_url"], "")

    def test_openrouter_non_array_recommendations_is_reported(self):
        response = {
            "choices": [{
                "message": {
                    "content": '{"recommendations":"internal"}',
                }
            }]
        }
        with patch.dict("os.environ", {"OPENROUTER_API_KEY": "test-key"}), patch(
            "app.main._http_json", return_value=response
        ):
            with self.assertRaises(HTTPException) as error:
                _rank_with_openrouter(SearchRequest(keywords="romance"), [])

        self.assertEqual(error.exception.status_code, 502)
        self.assertIn("not a list", error.exception.detail)

    def test_openrouter_handles_fenced_json_and_non_dict_items(self):
        candidate = {
            "title": "A Real Book",
            "authors": ["A. Author"],
            "description": "",
            "published_year": "",
            "source": "Open Library",
            "catalog_url": "https://books.example/item",
            "pdf_url": None,
            "ocean_pdf_url": None,
            "auralibry_audiobook_url": None,
            "cover_url": "",
        }
        response = {
            "choices": [{
                "message": {
                    "content": (
                        '```json\n'
                        '{"recommendations":["bad-entry",{"candidate_index":0,"reason":"Good match"}]}\n'
                        '```'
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

    def test_openrouter_non_list_recommendations_raises_502(self):
        response = {
            "choices": [{
                "message": {
                    "content": '{"recommendations":{"candidate_index":0}}'
                }
            }]
        }
        with patch.dict("os.environ", {"OPENROUTER_API_KEY": "test-key"}), patch(
            "app.main._http_json", return_value=response
        ):
            with self.assertRaises(HTTPException) as error:
                _rank_with_openrouter(SearchRequest(keywords="slow burn"), [])
        self.assertEqual(error.exception.status_code, 502)

    def test_openrouter_non_object_recommendations_are_ignored(self):
        response = {
            "choices": [{
                "message": {
                    "content": '{"recommendations":["internal"]}',
                }
            }]
        }
        with patch.dict("os.environ", {"OPENROUTER_API_KEY": "test-key"}), patch(
            "app.main._http_json", return_value=response
        ):
            with self.assertRaises(HTTPException) as error:
                _rank_with_openrouter(SearchRequest(keywords="romance"), [])

        self.assertEqual(error.exception.status_code, 502)
        self.assertEqual(
            error.exception.detail,
            "OpenRouter returned no valid recommendations for the catalog results.",
        )


if __name__ == "__main__":
    unittest.main()
