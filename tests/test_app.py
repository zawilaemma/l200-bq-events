"""
Unit and integration tests for Flask app endpoints in app.py
"""

import json
import pytest
from app import app, CACHE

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


def test_api_feed_endpoint(client, monkeypatch):
    """Test the /api/feed endpoint returning structured JSON."""
    # Mock upstream fetch
    monkeypatch.setattr("app.fetch_feed_xml", lambda *args, **kwargs: SAMPLE_XML_BYTES)
    
    # Invalidate cache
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

    response = client.get("/api/feed?category=Feature")
    assert response.status_code == 200
    data = response.get_json()
    assert data["success"] is True
    assert len(data["items"]) == 1
    assert data["items"][0]["category"] == "Feature"


def test_api_feed_search_query(client, monkeypatch):
    """Test search query filtering in /api/feed."""
    monkeypatch.setattr("app.fetch_feed_xml", lambda *args, **kwargs: SAMPLE_XML_BYTES)
    CACHE["data"] = None

    response = client.get("/api/feed?q=vector")
    assert response.status_code == 200
    data = response.get_json()
    assert data["success"] is True
    assert len(data["items"]) == 1
    assert "vector" in data["items"][0]["plain_text"]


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


def test_api_tweet_compose_multi(client):
    """Test /api/tweet-compose endpoint for multiple updates."""
    payload = {
        "items": [
            {
                "date": "August 18, 2026",
                "category": "Feature",
                "plain_text": "Feature 1 description.",
                "link": "https://cloud.google.com/bigquery/docs/release-notes"
            },
            {
                "date": "August 18, 2026",
                "category": "Announcement",
                "plain_text": "Announcement 2 description.",
                "link": "https://cloud.google.com/bigquery/docs/release-notes"
            }
        ],
        "style": "standard"
    }
    response = client.post("/api/tweet-compose", json=payload)
    assert response.status_code == 200
    data = response.get_json()
    assert data["success"] is True
    assert "Feature" in data["tweet_text"]
    assert "Announcement" in data["tweet_text"]
