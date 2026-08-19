"""
Comprehensive Unit & Integration Tests for app.py
"""

import time
import pytest
from app import app, CACHE, get_release_notes

SAMPLE_XML_BYTES = b"""<?xml version="1.0" encoding="utf-8"?>
<feed xmlns="http://www.w3.org/2005/Atom">
  <title>BigQuery - Release notes</title>
  <updated>2026-08-18T12:00:00Z</updated>
  <link href="https://cloud.google.com/bigquery/docs/release-notes" rel="alternate"/>
  <link href="https://docs.cloud.google.com/feeds/bigquery-release-notes.xml" rel="self"/>
  <entry>
    <title>August 18, 2026</title>
    <id>tag:google.com,2026:bigquery-2026-08-18</id>
    <updated>2026-08-18T12:00:00Z</updated>
    <link href="https://cloud.google.com/bigquery/docs/release-notes#August_18_2026" rel="alternate"/>
    <content type="html">&lt;h3&gt;Feature&lt;/h3&gt;&lt;p&gt;BigQuery vector search improvements.&lt;/p&gt;&lt;h3&gt;Announcement&lt;/h3&gt;&lt;p&gt;Scheduled maintenance window update.&lt;/p&gt;</content>
  </entry>
</feed>
"""


@pytest.fixture
def client():
    app.config["TESTING"] = True
    with app.test_client() as client:
        yield client


def test_index_route(client):
    """Test that the homepage HTML is returned."""
    response = client.get("/")
    assert response.status_code == 200
    assert b"BigQuery Release Notes" in response.data
    assert b"Refresh" in response.data


def test_get_release_notes_cache_hit(monkeypatch):
    """Test cache hit logic without calling fetch."""
    CACHE["data"] = {"items": [], "feed": {}, "stats": {}, "entries": []}
    CACHE["timestamp"] = time.time()  # Fresh timestamp

    # Ensure fetch_feed_xml is NOT called
    def fail_if_called(*args, **kwargs):
        pytest.fail("fetch_feed_xml should not be called on cache hit")

    monkeypatch.setattr("app.fetch_feed_xml", fail_if_called)
    data, from_cache = get_release_notes(force_refresh=False)
    assert from_cache is True
    assert data is CACHE["data"]


def test_get_release_notes_stale_fallback(monkeypatch):
    """Test fallback to stale cache when upstream fetch raises an error."""
    stale_data = {"items": [{"id": "stale_1"}], "feed": {}, "stats": {}, "entries": []}
    CACHE["data"] = stale_data
    CACHE["timestamp"] = 0  # Expired timestamp

    def mock_fetch_error(*args, **kwargs):
        raise RuntimeError("Network failure")

    monkeypatch.setattr("app.fetch_feed_xml", mock_fetch_error)
    data, from_cache = get_release_notes(force_refresh=False)
    assert from_cache is True
    assert data == stale_data


def test_get_release_notes_error_no_cache(monkeypatch):
    """Test exception raised when upstream fetch fails and no cache exists."""
    CACHE["data"] = None
    CACHE["timestamp"] = 0

    def mock_fetch_error(*args, **kwargs):
        raise RuntimeError("Fatal connection failure")

    monkeypatch.setattr("app.fetch_feed_xml", mock_fetch_error)
    with pytest.raises(RuntimeError):
        get_release_notes(force_refresh=True)


def test_api_feed_endpoint(client, monkeypatch):
    """Test the /api/feed endpoint returning structured JSON."""
    monkeypatch.setattr("app.fetch_feed_xml", lambda *args, **kwargs: SAMPLE_XML_BYTES)
    
    # Force refresh
    CACHE["data"] = None
    CACHE["timestamp"] = 0

    response = client.get("/api/feed?refresh=1")
    assert response.status_code == 200
    data = response.get_json()
    assert data["success"] is True
    assert data["stats"]["total_items"] == 2
    assert len(data["items"]) == 2


def test_api_feed_category_filter(client, monkeypatch):
    """Test category filtering in /api/feed."""
    monkeypatch.setattr("app.fetch_feed_xml", lambda *args, **kwargs: SAMPLE_XML_BYTES)
    CACHE["data"] = None

    # Filter by specific category
    response = client.get("/api/feed?category=Feature")
    assert response.status_code == 200
    data = response.get_json()
    assert data["success"] is True
    assert len(data["items"]) == 1
    assert data["items"][0]["category"] == "Feature"

    # Category "All" should return all items
    response_all = client.get("/api/feed?category=All")
    data_all = response_all.get_json()
    assert len(data_all["items"]) == 2


def test_api_feed_search_query(client, monkeypatch):
    """Test search query filtering in /api/feed across text, date, and category."""
    monkeypatch.setattr("app.fetch_feed_xml", lambda *args, **kwargs: SAMPLE_XML_BYTES)
    CACHE["data"] = None

    # Search by text
    res_text = client.get("/api/feed?q=vector")
    assert res_text.status_code == 200
    data_text = res_text.get_json()
    assert len(data_text["items"]) == 1
    assert "vector" in data_text["items"][0]["plain_text"]

    # Search by date
    res_date = client.get("/api/feed?q=August")
    data_date = res_date.get_json()
    assert len(data_date["items"]) == 2

    # Search by category name
    res_cat = client.get("/api/feed?q=announcement")
    data_cat = res_cat.get_json()
    assert len(data_cat["items"]) == 1


def test_api_feed_error_handling(client, monkeypatch):
    """Test /api/feed returning 500 when fetch fails without cache."""
    CACHE["data"] = None
    CACHE["timestamp"] = 0

    def mock_fetch_error(*args, **kwargs):
        raise ConnectionError("Service unreachable")

    monkeypatch.setattr("app.fetch_feed_xml", mock_fetch_error)
    response = client.get("/api/feed")
    assert response.status_code == 500
    data = response.get_json()
    assert data["success"] is False
    assert "error" in data


def test_api_tweet_compose_empty(client):
    """Test /api/tweet-compose with missing or empty items."""
    response = client.post("/api/tweet-compose", json={"items": []})
    assert response.status_code == 400
    data = response.get_json()
    assert data["success"] is False
    assert "No items provided" in data["error"]


def test_api_tweet_compose_single(client):
    """Test /api/tweet-compose endpoint for a single update."""
    payload = {
        "items": [
            {
                "date": "August 18, 2026",
                "category": "Feature",
                "plain_text": "BigQuery now introduces automated vector index management.",
                "link": "https://cloud.google.com/bigquery/docs/vector"
            }
        ],
        "style": "standard"
    }
    response = client.post("/api/tweet-compose", json=payload)
    assert response.status_code == 200
    data = response.get_json()
    assert data["success"] is True
    assert "BigQuery" in data["tweet_text"]
    assert "https://cloud.google.com/bigquery/docs/vector" in data["tweet_text"]
    assert data["character_count"] > 0


def test_api_tweet_compose_multi_and_truncation(client):
    """Test /api/tweet-compose with 4+ items and long sentences."""
    payload = {
        "items": [
            {
                "date": "August 18, 2026",
                "category": "Feature",
                "plain_text": "This is an extremely long first sentence that exceeds fifty-five characters in length easily. Secondary sentence.",
                "link": "https://cloud.google.com/bigquery/docs/release-notes"
            },
            {
                "date": "August 18, 2026",
                "category": "Announcement",
                "plain_text": "Short update 2.",
                "link": "https://cloud.google.com/bigquery/docs/release-notes"
            },
            {
                "date": "August 18, 2026",
                "category": "Change",
                "plain_text": "Short update 3.",
                "link": "https://cloud.google.com/bigquery/docs/release-notes"
            },
            {
                "date": "August 18, 2026",
                "category": "Security",
                "plain_text": "Short update 4.",
                "link": "https://cloud.google.com/bigquery/docs/release-notes"
            }
        ],
        "style": "standard"
    }
    response = client.post("/api/tweet-compose", json=payload)
    assert response.status_code == 200
    data = response.get_json()
    assert data["success"] is True
    assert "(+1 more updates)" in data["tweet_text"]
    assert "..." in data["tweet_text"]
