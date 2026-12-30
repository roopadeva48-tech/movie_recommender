"""Offline regression checks for the optional dashboard feature."""
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import requests

import posters


class PosterTests(unittest.TestCase):
    def test_cache_and_retry(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(
            posters, "CACHE", Path(folder) / "cache.json"
        ), patch.dict(os.environ, TMDB_API_KEY="dummy"), patch.object(
            posters, "tmdb", side_effect=["url", None, requests.Timeout(), "retry"]
        ) as lookup:
            for title, result in [("Avatar", "url"), ("Unknown", None)]:
                for _ in range(2):
                    self.assertEqual(posters.poster_urls([title]), {title: result})
            self.assertEqual(lookup.call_count, 2)
            lookup.assert_any_call("Avatar", "2009", "dummy")
            self.assertIsNone(posters.poster_urls(["Other"])["Other"])
            self.assertEqual(posters.poster_urls(["Other"])["Other"], "retry")

    @patch("posters.requests.get")
    def test_year_match(self, get):
        get.return_value.json.return_value = {"results": [
            {"title": "Traffic", "release_date": "2000-01-01", "poster_path": "/wrong.jpg"},
            {"title": "Traffic", "release_date": "2016-01-01", "poster_path": "/right.jpg"},
        ]}
        self.assertEqual(posters.tmdb("Traffic", "2016", "dummy"),
                         "https://image.tmdb.org/t/p/w342/right.jpg")

    @patch("posters.requests.get")
    def test_redirect_to_another_movie(self, get):
        get.return_value.json.return_value = {
            "type": "standard", "title": "Lightyear (film)", "description": "2022 film",
            "thumbnail": {"source": "https://upload.wikimedia.org/wrong.jpg"},
        }
        self.assertIsNone(posters.wikipedia("Beyond Infinity", "2022"))
