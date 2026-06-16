# BigQuery Release Notes Web App & News Tracker

A lightweight, premium Python Flask and HTML/CSS/JavaScript web application to monitor Google Cloud BigQuery Release Notes. Users can fetch live release notes, browse updates by day, select specific announcements, and share them directly on X (formerly Twitter).

The repository also contains a basic latest news scraper log.

## Features

- **Live XML Feed Fetching & Parsing:** Retrieves the raw feed directly from Google Cloud Platform feeds, parses Atom XML nodes, and dynamically segments multiple updates (Features, Issues, and updates) from the CDATA payload.
- **Select & Tweet:** Interactively select any individual update card to trigger a floating "Tweet Selection" button. Clicking this opens a pre-composed Twitter Web Intent with a cleaned text snippet and the source link.
- **Premium Aesthetics:** Dark-themed UI styled with custom Google Fonts (`Outfit` and `Plus Jakarta Sans`), sleek status pill chips, glassmorphic headers, micro-interaction transitions, and fully responsive layouts.
- **Dynamic Controls:** Features a "Refresh Feed" button equipped with a stateful spinner loader to refetch updates asynchronously.

## Project Structure

- `app.py`: The single-file Flask web server serving the backend API endpoint (`/api/notes`) and the styled front-end template.
- `news.txt`: Scraped log of the latest general news updates.
- `news_summary.txt`: A summarized version of the general news events.

## Getting Started

### Prerequisites

You will need a Python installation with `Flask` installed.

To install Flask:
```bash
pip install flask
```

### Running the App

Execute the Flask server:
```bash
python app.py
```

Open your browser and navigate to:
```
http://127.0.0.1:5000
```
