"""
Feed Parser for Google Cloud BigQuery Release Notes
Parses the Atom XML feed into structured JSON data, individual update items,
and generates formatted tweet drafts.
"""

import re
import html
import logging
from datetime import datetime, timezone
import xml.etree.ElementTree as ET
import requests

logger = logging.getLogger(__name__)

DEFAULT_FEED_URL = "https://docs.cloud.google.com/feeds/bigquery-release-notes.xml"
ATOM_NS = {"atom": "http://www.w3.org/2005/Atom"}


def fetch_feed_xml(url=DEFAULT_FEED_URL, timeout=15):
    """Fetch the raw XML feed content from Google Cloud."""
    headers = {
        "User-Agent": "BigQueryReleaseNotesReader/1.0 (+https://cloud.google.com/bigquery)"
    }
    response = requests.get(url, headers=headers, timeout=timeout)
    response.raise_for_status()
    return response.content


def html_to_plain_text(html_str):
    """Convert HTML string to clean, readable plain text."""
    if not html_str:
        return ""
    
    # Replace <br> and <p> closures with spaces/newlines
    text = re.sub(r'<\s*br\s*/?>', '\n', html_str, flags=re.IGNORECASE)
    text = re.sub(r'</\s*p\s*>', '\n\n', text, flags=re.IGNORECASE)
    text = re.sub(r'<\s*li\s*>', '• ', text, flags=re.IGNORECASE)
    text = re.sub(r'</\s*li\s*>', '\n', text, flags=re.IGNORECASE)
    
    # Strip remaining HTML tags
    text = re.sub(r'<[^>]+>', '', text)
    
    # Unescape HTML entities
    text = html.unescape(text)
    
    # Clean up excess whitespace and normalize newlines
    lines = [re.sub(r'[ \t]+', ' ', line).strip() for line in text.splitlines()]
    cleaned_lines = []
    prev_blank = False
    for line in lines:
        if line == '':
            if not prev_blank:
                cleaned_lines.append(line)
            prev_blank = True
        else:
            cleaned_lines.append(line)
            prev_blank = False
            
    return "\n".join(cleaned_lines).strip()


def sanitize_html(html_str):
    """
    Sanitize and enhance HTML for display:
    - Add target="_blank" and rel="noopener noreferrer" to all <a> tags.
    """
    if not html_str:
        return ""
    
    def fix_link(match):
        href = match.group(1)
        if href.startswith("/"):
            href = f"https://cloud.google.com{href}"
        return f'<a href="{href}" target="_blank" rel="noopener noreferrer"'
    
    cleaned = re.sub(r'<a\s+href="([^"]+)"', fix_link, html_str)
    return cleaned.strip()


def extract_badges(plain_text):
    """Extract release stage or feature badges (Preview, GA, Deprecated, Security)."""
    badges = []
    lower = plain_text.lower()
    
    if "preview" in lower:
        badges.append({"label": "Preview", "type": "badge-preview"})
    if "generally available" in lower or "(ga)" in lower or " ga " in lower or " ga." in lower:
        badges.append({"label": "GA", "type": "badge-ga"})
    if "deprecated" in lower or "deprecation" in lower:
        badges.append({"label": "Deprecated", "type": "badge-deprecated"})
    if "security" in lower:
        badges.append({"label": "Security", "type": "badge-security"})
    if "breaking" in lower:
        badges.append({"label": "Breaking Change", "type": "badge-breaking"})
        
    return badges


def generate_tweet_text(date_str, category, plain_text, link, style="standard"):
    """
    Generate pre-composed tweet text based on category, content, link, and style.
    Ensures URL and hashtags fit cleanly.
    """
    category_emoji = {
        "Feature": "🚀",
        "Announcement": "📢",
        "Change": "🔄",
        "Changed": "🔄",
        "Security": "🔒",
        "Issue": "⚠️",
        "Deprecation": "🛑",
        "General": "📦"
    }.get(category, "✨")
    
    hashtags = "#BigQuery #GoogleCloud #DataEngineering"
    
    # Extract first sentence or summary
    sentences = re.split(r'(?<=[.!?])\s+', plain_text.strip())
    first_sentence = sentences[0] if sentences else plain_text.strip()
    
    if len(first_sentence) > 160:
        first_sentence = first_sentence[:157] + "..."
    
    if style == "spotlight":
        tweet = f"{category_emoji} New BigQuery {category} ({date_str})!\n\n{first_sentence}\n\n🔗 {link}\n\n{hashtags}"
    elif style == "short":
        tweet = f"BigQuery update ({date_str}): {first_sentence} {link} #BigQuery"
    else:  # standard
        tweet = f"{category_emoji} BigQuery Update ({date_str}) - {category}:\n\n{first_sentence}\n\n🔗 {link}\n\n{hashtags}"
        
    return tweet


def parse_entry_items(entry_date, entry_link, entry_id, content_html):
    """
    Split an entry's HTML content by <h3> headers to produce individual items.
    """
    items = []
    
    parts = re.split(r'<h3>(.*?)</h3>', content_html, flags=re.IGNORECASE)
    
    if len(parts) <= 1:
        body_html = parts[0].strip() if parts else ""
        if body_html:
            plain = html_to_plain_text(body_html)
            items.append({
                "id": f"{entry_id}_item_0",
                "date": entry_date,
                "category": "General",
                "content_html": sanitize_html(body_html),
                "plain_text": plain,
                "link": entry_link,
                "badges": extract_badges(plain),
                "tweet_text": generate_tweet_text(entry_date, "General", plain, entry_link)
            })
    else:
        preamble = parts[0].strip()
        idx = 0
        if preamble:
            plain = html_to_plain_text(preamble)
            items.append({
                "id": f"{entry_id}_item_{idx}",
                "date": entry_date,
                "category": "General",
                "content_html": sanitize_html(preamble),
                "plain_text": plain,
                "link": entry_link,
                "badges": extract_badges(plain),
                "tweet_text": generate_tweet_text(entry_date, "General", plain, entry_link)
            })
            idx += 1
            
        for i in range(1, len(parts), 2):
            category = parts[i].strip()
            body_html = parts[i+1].strip() if i+1 < len(parts) else ""
            if not body_html and not category:
                continue
            
            plain = html_to_plain_text(body_html)
            items.append({
                "id": f"{entry_id}_item_{idx}",
                "date": entry_date,
                "category": category if category else "General",
                "content_html": sanitize_html(body_html),
                "plain_text": plain,
                "link": entry_link,
                "badges": extract_badges(plain),
                "tweet_text": generate_tweet_text(entry_date, category if category else "General", plain, entry_link)
            })
            idx += 1
            
    return items


def parse_feed_xml(xml_content):
    """
    Parse Atom XML bytes or string into a structured dictionary.
    """
    if isinstance(xml_content, str):
        xml_content = xml_content.encode("utf-8")
        
    root = ET.fromstring(xml_content)
    
    title_el = root.find("atom:title", ATOM_NS)
    feed_title = title_el.text if title_el is not None else "BigQuery - Release notes"
    
    updated_el = root.find("atom:updated", ATOM_NS)
    feed_updated = updated_el.text if updated_el is not None else ""
    
    link_el = root.find("atom:link[@rel='self']", ATOM_NS)
    if link_el is None:
        link_el = root.find("atom:link", ATOM_NS)
    feed_link = link_el.attrib.get("href", "") if link_el is not None else ""
    
    entries = []
    all_items = []
    category_counts = {}
    
    for entry_el in root.findall("atom:entry", ATOM_NS):
        title_el = entry_el.find("atom:title", ATOM_NS)
        date_str = title_el.text.strip() if title_el is not None and title_el.text else "Unknown Date"
        
        id_el = entry_el.find("atom:id", ATOM_NS)
        entry_id = id_el.text.strip() if id_el is not None and id_el.text else date_str.replace(" ", "_")
        clean_id = re.sub(r'[^a-zA-Z0-9_-]', '_', entry_id)
        
        updated_el = entry_el.find("atom:updated", ATOM_NS)
        updated_ts = updated_el.text.strip() if updated_el is not None and updated_el.text else ""
        
        link_el = entry_el.find("atom:link", ATOM_NS)
        entry_link = link_el.attrib.get("href", "") if link_el is not None else ""
        
        content_el = entry_el.find("atom:content", ATOM_NS)
        content_html = content_el.text if content_el is not None and content_el.text else ""
        
        items = parse_entry_items(date_str, entry_link, clean_id, content_html)
        all_items.extend(items)
        
        for item in items:
            cat = item["category"]
            category_counts[cat] = category_counts.get(cat, 0) + 1
            
        entries.append({
            "id": clean_id,
            "title": date_str,
            "date": date_str,
            "updated": updated_ts,
            "link": entry_link,
            "items": items,
            "item_count": len(items)
        })
        
    return {
        "feed": {
            "title": feed_title,
            "updated": feed_updated,
            "link": feed_link,
            "fetched_at": datetime.now(timezone.utc).isoformat()
        },
        "stats": {
            "total_dates": len(entries),
            "total_items": len(all_items),
            "categories": category_counts
        },
        "entries": entries,
        "items": all_items
    }
