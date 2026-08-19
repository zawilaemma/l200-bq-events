"""
Unit tests for feed_parser.py
"""

import pytest
from feed_parser import (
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
    <content type="html">&lt;h3&gt;Feature&lt;/h3&gt;&lt;p&gt;BigQuery now supports enhanced vector indexing in &lt;strong&gt;General Availability (GA)&lt;/strong&gt;. Learn more at &lt;a href="/bigquery/docs/vector-index"&gt;docs&lt;/a&gt;.&lt;/p&gt;&lt;h3&gt;Announcement&lt;/h3&gt;&lt;p&gt;New reservation pricing options are available in Preview.&lt;/p&gt;</content>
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


def test_html_to_plain_text():
    html = "<p>Hello <strong>World</strong>!<br>Line 2 with &amp; entity.</p>"
    text = html_to_plain_text(html)
    assert "Hello World!" in text
    assert "Line 2 with & entity." in text


def test_sanitize_html_links():
    html = '<p>Check <a href="/bigquery/docs/intro">documentation</a></p>'
    sanitized = sanitize_html(html)
    assert 'href="https://cloud.google.com/bigquery/docs/intro"' in sanitized
    assert 'target="_blank"' in sanitized
    assert 'rel="noopener noreferrer"' in sanitized


def test_extract_badges():
    text_ga = "This feature is now generally available (GA)."
    badges = extract_badges(text_ga)
    assert any(b["label"] == "GA" for b in badges)

    text_preview = "Feature available in preview."
    badges_preview = extract_badges(text_preview)
    assert any(b["label"] == "Preview" for b in badges_preview)

    text_dep = "This API is deprecated."
    badges_dep = extract_badges(text_dep)
    assert any(b["label"] == "Deprecated" for b in badges_dep)


def test_generate_tweet_text():
    tweet = generate_tweet_text(
        date_str="August 18, 2026",
        category="Feature",
        plain_text="BigQuery now supports enhanced vector search indexing.",
        link="https://cloud.google.com/bigquery/docs/release-notes",
        style="standard"
    )
    assert "BigQuery" in tweet
    assert "#BigQuery" in tweet
    assert "August 18, 2026" in tweet
    assert "https://cloud.google.com/bigquery/docs/release-notes" in tweet


def test_parse_feed_xml():
    parsed = parse_feed_xml(SAMPLE_XML)
    assert parsed["feed"]["title"] == "BigQuery - Release notes"
    assert parsed["stats"]["total_dates"] == 2
    assert parsed["stats"]["total_items"] == 3

    # Check categories
    categories = parsed["stats"]["categories"]
    assert categories.get("Feature") == 1
    assert categories.get("Announcement") == 1
    assert categories.get("General") == 1

    # Check items content
    items = parsed["items"]
    assert len(items) == 3
    assert items[0]["category"] == "Feature"
    assert "vector indexing" in items[0]["plain_text"]
    assert items[1]["category"] == "Announcement"
    assert items[2]["category"] == "General"
