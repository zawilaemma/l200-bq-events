"""
Comprehensive Unit Tests for feed_parser.py
"""

import pytest
import requests
from feed_parser import (
    fetch_feed_xml,
    html_to_plain_text,
    sanitize_html,
    extract_badges,
    generate_tweet_text,
    parse_entry_items,
    parse_feed_xml
)

SAMPLE_XML = """<?xml version="1.0" encoding="utf-8"?>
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
    <content type="html">&lt;p&gt;Overview notice before sections.&lt;/p&gt;&lt;h3&gt;Feature&lt;/h3&gt;&lt;p&gt;BigQuery now supports enhanced vector indexing in &lt;strong&gt;General Availability (GA)&lt;/strong&gt;. Learn more at &lt;a href="/bigquery/docs/vector-index"&gt;docs&lt;/a&gt;.&lt;/p&gt;&lt;h3&gt;Announcement&lt;/h3&gt;&lt;p&gt;New reservation pricing options are available in Preview.&lt;/p&gt;</content>
  </entry>
  <entry>
    <title>August 10, 2026</title>
    <id>tag:google.com,2026:bigquery-2026-08-10</id>
    <updated>2026-08-10T12:00:00Z</updated>
    <link href="https://cloud.google.com/bigquery/docs/release-notes#August_10_2026" rel="alternate"/>
    <content type="html">&lt;p&gt;Routine maintenance update for cloud metadata storage.&lt;/p&gt;</content>
  </entry>
</feed>
"""


def test_fetch_feed_xml_success(monkeypatch):
    class MockResponse:
        content = b"<feed></feed>"
        def raise_for_status(self):
            pass

    monkeypatch.setattr("requests.get", lambda url, headers, timeout: MockResponse())
    result = fetch_feed_xml("http://fake-url.com")
    assert result == b"<feed></feed>"


def test_fetch_feed_xml_failure(monkeypatch):
    def mock_get(url, headers, timeout):
        raise requests.RequestException("Network timeout")

    monkeypatch.setattr("requests.get", mock_get)
    with pytest.raises(requests.RequestException):
        fetch_feed_xml("http://fake-url.com")


def test_html_to_plain_text():
    # Empty string check
    assert html_to_plain_text("") == ""
    assert html_to_plain_text(None) == ""

    # Complex HTML with list items and entities
    html = "<p>Intro paragraph.</p><ul><li>Item 1</li><li>Item 2 &amp; extra</li></ul><br><p>End</p>"
    text = html_to_plain_text(html)
    assert "Intro paragraph." in text
    assert "• Item 1" in text
    assert "Item 2 & extra" in text
    assert "End" in text


def test_sanitize_html():
    assert sanitize_html("") == ""
    assert sanitize_html(None) == ""

    html = '<p>Check <a href="/bigquery/docs/intro">documentation</a> and <a href="https://cloud.google.com/other">other</a>.</p>'
    sanitized = sanitize_html(html)
    assert 'href="https://cloud.google.com/bigquery/docs/intro"' in sanitized
    assert 'target="_blank"' in sanitized
    assert 'rel="noopener noreferrer"' in sanitized


def test_extract_badges():
    # Test all badge categories
    text = "This feature is in preview with generally available (GA) components. It addresses a security advisory for deprecated breaking change APIs."
    badges = extract_badges(text)
    labels = [b["label"] for b in badges]
    assert "Preview" in labels
    assert "GA" in labels
    assert "Security" in labels
    assert "Deprecated" in labels
    assert "Breaking Change" in labels

    # Empty badge test
    assert extract_badges("Just a routine patch.") == []


def test_generate_tweet_text_styles():
    date_str = "August 18, 2026"
    category = "Feature"
    text = "BigQuery now supports enhanced vector search indexing."
    link = "https://cloud.google.com/bigquery/docs/release-notes"

    # Standard style
    std_tweet = generate_tweet_text(date_str, category, text, link, style="standard")
    assert "🚀 BigQuery Update (August 18, 2026) - Feature:" in std_tweet
    assert link in std_tweet

    # Spotlight style
    spotlight_tweet = generate_tweet_text(date_str, category, text, link, style="spotlight")
    assert "🚀 New BigQuery Feature (August 18, 2026)!" in spotlight_tweet

    # Short style
    short_tweet = generate_tweet_text(date_str, category, text, link, style="short")
    assert "BigQuery update (August 18, 2026):" in short_tweet

    # Long text truncation (>160 chars)
    long_text = "A" * 200 + ". More details here."
    long_tweet = generate_tweet_text(date_str, "Announcement", long_text, link)
    assert "..." in long_tweet


def test_parse_entry_items_edge_cases():
    # Single item without h3
    items_no_h3 = parse_entry_items("Aug 1", "https://link", "id_1", "<p>Simple body</p>")
    assert len(items_no_h3) == 1
    assert items_no_h3[0]["category"] == "General"

    # Empty body
    items_empty = parse_entry_items("Aug 1", "https://link", "id_2", "")
    assert len(items_empty) == 0

    # Multiple items with empty segments
    items_empty_parts = parse_entry_items("Aug 1", "https://link", "id_3", "<h3></h3><h3>Feature</h3><p>Real feature</p>")
    assert len(items_empty_parts) == 1
    assert items_empty_parts[0]["category"] == "Feature"


def test_parse_feed_xml():
    parsed = parse_feed_xml(SAMPLE_XML)
    assert parsed["feed"]["title"] == "BigQuery - Release notes"
    assert parsed["stats"]["total_dates"] == 2
    assert parsed["stats"]["total_items"] == 4  # 1 preamble + 2 h3 items + 1 item in second entry

    # Bytes input
    parsed_bytes = parse_feed_xml(SAMPLE_XML.encode("utf-8"))
    assert parsed_bytes["stats"]["total_dates"] == 2


def test_parse_feed_xml_fallback_link():
    xml_no_self_link = """<?xml version="1.0" encoding="utf-8"?>
    <feed xmlns="http://www.w3.org/2005/Atom">
      <title>BigQuery - Release notes</title>
      <link href="https://cloud.google.com/bigquery/docs/release-notes"/>
    </feed>
    """
    parsed = parse_feed_xml(xml_no_self_link)
    assert parsed["feed"]["link"] == "https://cloud.google.com/bigquery/docs/release-notes"
