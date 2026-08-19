# BigQuery Release Notes Viewer & Tweet Generator

A modern, responsive web application built with **Python Flask** and **plain vanilla HTML, CSS, and JavaScript**. It live-syncs with the official [Google Cloud BigQuery Release Notes Atom Feed](https://docs.cloud.google.com/feeds/bigquery-release-notes.xml), displays all updates categorized with status badges, provides a one-click refresh button with spinner animation, and allows selecting any update(s) to draft and publish tweets directly to 𝕏 (Twitter).

---

## 🌟 Key Features

1. **Live BigQuery Feed Fetching & Parsing**
   - Fetches and parses the official Atom XML feed (`https://docs.cloud.google.com/feeds/bigquery-release-notes.xml`).
   - Automatically decomposes date entries into individual update items by category (*Feature, Announcement, Change, Security, Issue*).
   - Detects release maturity badges (*Preview, GA / Generally Available, Deprecated, Breaking Change, Security*).

2. **One-Click Refresh with Spinner Animation**
   - Refresh button in the top navigation bar with a rotating spinner animation while syncing.
   - Status badge showing when the feed was last updated (e.g. *Updated just now*, *Updated 2m ago*).
   - In-memory backend caching with on-demand force-refresh (`?refresh=1`).

3. **Select & Tweet Directly to 𝕏 (Twitter)**
   - **Direct Tweet Button** on every individual update card.
   - **Multi-select system**: select one or multiple updates using checkboxes.
   - **Floating Action Bar** appears upon selecting updates with *Tweet Selected*, *Copy Summary*, and *Deselect All*.
   - **Tweet Composer Modal**:
     - 3 style presets: **⚡ Standard**, **🚀 Spotlight**, and **📝 Concise**.
     - Live 280-character counter and visual progress bar (warning/danger thresholds).
     - Direct **Post to 𝕏 / Twitter** web intent integration (`https://twitter.com/intent/tweet?text=...`).
     - One-click copy draft to clipboard with toast notification.

4. **Search, Filtering & Views**
   - Real-time instant search across text, dates, and categories (press `/` to focus search).
   - Filter pills by category with real-time count badges (*All, Features, Announcements, Changes, Security, Issues*).
   - Switch between **Timeline View** (grouped by release date) and **Cards View** (flat grid).
   - Dark / Light mode toggle with automatic system preference detection and local storage persistence.

---

## 📂 Project Structure

```
bigquery_release_notes_app/
├── app.py                     # Flask application & API routes
├── feed_parser.py             # XML Atom feed parser & Tweet generator
├── requirements.txt           # Python dependencies (Flask, requests, pytest)
├── README.md                  # Project documentation
├── templates/
│   └── index.html             # Single-page UI template
├── static/
│   ├── css/
│   │   └── style.css          # Vanilla CSS (responsive, dark/light theme, animations)
│   └── js/
│       └── app.js             # Vanilla JavaScript (feed sync, selection, modal, filters)
└── tests/
    ├── test_app.py            # Integration tests for Flask endpoints
    └── test_feed_parser.py    # Unit tests for XML parsing and tweet generation
```

---

## 🚀 Getting Started

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Run the Application

```bash
python3 app.py
```

The app will start at `http://localhost:5000`.

### 3. Run Unit & Integration Tests

```bash
python3 -m pytest -v
```

---

## 📡 API Endpoints

- **`GET /`**: Renders the web application.
- **`GET /api/feed`**: Returns structured release notes JSON.
  - Query parameters:
    - `refresh=1`: Force refresh from Google Cloud feed (bypasses cache).
    - `category=Feature`: Filter by category.
    - `q=vector`: Search by query term.
- **`POST /api/tweet-compose`**: Composes customizable tweet drafts for one or multiple items.
