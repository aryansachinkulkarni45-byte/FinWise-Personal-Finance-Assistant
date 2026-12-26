import json
import unittest
from unittest.mock import Mock, patch

from data_sources import (
    build_research_context,
    get_alpha_vantage_quote,
    get_india_inflation_history,
    search_finance_news,
)


class DataSourceTests(unittest.TestCase):
    @patch("data_sources.requests.get")
    def test_news_keeps_only_allowlisted_publishers(self, get):
        response = Mock()
        response.raise_for_status.return_value = None
        response.content = b'''<?xml version="1.0"?><rss><channel>
          <item><title>RBI announces policy update</title><link>https://news.google.com/rss/articles/example1</link><pubDate>Fri, 26 Dec 2026 08:00:00 GMT</pubDate><source url="https://www.rbi.org.in/">Reserve Bank of India</source><description>Policy statement summary</description></item>
          <item><title>Unverified blog claim</title><link>https://news.google.com/rss/articles/example2</link><pubDate>Fri, 26 Dec 2026 08:00:00 GMT</pubDate><source url="https://random-blog.example/">Random Blog</source><description>Not trusted</description></item>
        </channel></rss>'''
        get.return_value = response
        result = search_finance_news("latest RBI repo rate")
        self.assertEqual(len(result["items"]), 1)
        self.assertEqual(result["items"][0]["publisher"], "Reserve Bank of India")
        self.assertIn("26 Dec 2026", result["items"][0]["published"])

    @patch("data_sources.requests.get")
    def test_world_bank_inflation_series_is_annual_and_parsed(self, get):
        response = Mock()
        response.raise_for_status.return_value = None
        response.json.return_value = [
            {"page": 1},
            [
                {"date": "2024", "value": 4.95},
                {"date": "2023", "value": 5.65},
                {"date": "2022", "value": None},
            ],
        ]
        get.return_value = response
        result = get_india_inflation_history()
        self.assertEqual(result["observations"][-1]["year"], "2024")
        self.assertIn("annual", result["note"].lower())

    @patch("data_sources.requests.get")
    def test_alpha_vantage_quote_parses_market_fields(self, get):
        response = Mock()
        response.raise_for_status.return_value = None
        response.json.return_value = {
            "Global Quote": {
                "01. symbol": "IBM", "05. price": "291.25",
                "09. change": "1.25", "10. change percent": "0.43%",
                "07. latest trading day": "2026-12-24",
            }
        }
        get.return_value = response
        result = get_alpha_vantage_quote("IBM", "test-key")
        self.assertEqual(result["symbol"], "IBM")
        self.assertEqual(result["price"], 291.25)

    def test_missing_alpha_key_is_clear(self):
        result = get_alpha_vantage_quote("IBM", "")
        self.assertIn("ALPHA_VANTAGE_API_KEY", result["error"])

    def test_research_context_includes_source_links_and_freshness_policy(self):
        news = {"items": [{
            "title": "Markets recap", "publisher": "Reuters",
            "published": "26 Dec 2026, 10:00 UTC", "summary": "Index movements",
            "url": "https://news.google.com/rss/articles/test",
        }]}
        context = build_research_context("latest stock market", news)
        self.assertIn("Reuters", context)
        self.assertIn("Source URL", context)
        self.assertIn("publication date", context.lower())


if __name__ == "__main__":
    unittest.main()
