"""
Flask Application for BigQuery Release Notes Viewer & Tweet Generator
"""

import time
import logging
from flask import Flask, render_template, jsonify, request
from feed_parser import (
    fetch_feed_xml,
    parse_feed_xml,
    generate_tweet_text,
    DEFAULT_FEED_URL
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)

# Simple in-memory cache to optimize performance and prevent rate limiting
CACHE = {
    "data": None,
    "timestamp": 0,
    "ttl_seconds": 300  # 5 minutes
}


def get_release_notes(force_refresh=False):
    """
    Get parsed release notes from cache or fetch from upstream feed.
    """
    now = time.time()
    
    if not force_refresh and CACHE["data"] and (now - CACHE["timestamp"] < CACHE["ttl_seconds"]):
        return CACHE["data"], True  # True = from cache
        
    try:
        logger.info("Fetching fresh release notes XML from %s", DEFAULT_FEED_URL)
        xml_bytes = fetch_feed_xml(DEFAULT_FEED_URL)
        parsed_data = parse_feed_xml(xml_bytes)
        CACHE["data"] = parsed_data
        CACHE["timestamp"] = now
        return parsed_data, False
    except Exception as e:
        logger.error("Error fetching release notes: %s", str(e))
        # If cache exists, fall back to it even if expired
        if CACHE["data"]:
            logger.warning("Serving stale cache due to fetch error")
            return CACHE["data"], True
        raise


@app.route("/")
def index():
    """Render the main single-page application."""
    return render_template("index.html")


@app.route("/api/feed", methods=["GET"])
def api_feed():
    """
    API endpoint to fetch the release notes.
    Query params:
      - refresh: '1' or 'true' to force refresh
      - category: filter by category name
      - q: search query string
    """
    force_refresh = request.args.get("refresh", "").lower() in ("1", "true", "yes")
    category_filter = request.args.get("category", "").strip()
    search_query = request.args.get("q", "").strip().lower()
    
    try:
        data, from_cache = get_release_notes(force_refresh=force_refresh)
        
        # Apply filters if requested
        filtered_items = data["items"]
        if category_filter and category_filter != "All":
            filtered_items = [
                item for item in filtered_items
                if item["category"].lower() == category_filter.lower()
            ]
            
        if search_query:
            filtered_items = [
                item for item in filtered_items
                if search_query in item["plain_text"].lower()
                or search_query in item["date"].lower()
                or search_query in item["category"].lower()
            ]
            
        response_payload = {
            "success": True,
            "cached": from_cache,
            "feed": data["feed"],
            "stats": data["stats"],
            "entries": data["entries"],
            "items": filtered_items,
            "filtered_count": len(filtered_items)
        }
        return jsonify(response_payload)
        
    except Exception as e:
        logger.exception("Failed to load feed")
        return jsonify({
            "success": False,
            "error": str(e),
            "message": "Unable to fetch BigQuery release notes. Please check internet connection or retry."
        }), 500


@app.route("/api/tweet-compose", methods=["POST"])
def api_tweet_compose():
    """
    Compose customized tweet drafts for one or multiple items.
    """
    body = request.get_json() or {}
    items = body.get("items", [])
    style = body.get("style", "standard")
    
    if not items:
        return jsonify({"success": False, "error": "No items provided"}), 400
        
    if len(items) == 1:
        item = items[0]
        tweet = generate_tweet_text(
            date_str=item.get("date", ""),
            category=item.get("category", "General"),
            plain_text=item.get("plain_text", ""),
            link=item.get("link", "https://cloud.google.com/bigquery/docs/release-notes"),
            style=style
        )
    else:
        # Multi-item tweet summary
        date_str = items[0].get("date", "Recent")
        bullets = []
        for it in items[:3]:  # max 3 in a single tweet to fit limits
            cat = it.get("category", "Update")
            first_sent = it.get("plain_text", "").split(".")[0].strip()
            if len(first_sent) > 55:
                first_sent = first_sent[:52] + "..."
            bullets.append(f"• [{cat}] {first_sent}")
            
        bullets_text = "\n".join(bullets)
        more_text = f"\n(+{len(items)-3} more updates)" if len(items) > 3 else ""
        link = items[0].get("link", "https://cloud.google.com/bigquery/docs/release-notes")
        tweet = f"🚀 BigQuery Updates ({date_str}):\n\n{bullets_text}{more_text}\n\n🔗 {link}\n\n#BigQuery #GoogleCloud"
        
    return jsonify({
        "success": True,
        "tweet_text": tweet,
        "character_count": len(tweet),
        "style": style
    })


if __name__ == "__main__":
    # Run development server on port 5000
    app.run(host="0.0.0.0", port=5000, debug=True)
