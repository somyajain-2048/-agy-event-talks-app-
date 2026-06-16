import xml.etree.ElementTree as ET
import urllib.request
import re
from flask import Flask, render_template_string, jsonify

app = Flask(__name__)

FEED_URL = "https://docs.cloud.google.com/feeds/bigquery-release-notes.xml"

def fetch_and_parse_feed():
    try:
        # Fetch the XML content
        req = urllib.request.Request(
            FEED_URL, 
            headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
        )
        with urllib.request.urlopen(req, timeout=15) as response:
            xml_data = response.read()
            
        # Parse XML
        root = ET.fromstring(xml_data)
        
        # Atom Namespace
        namespace = {'atom': 'http://www.w3.org/2005/Atom'}
        
        entries = []
        for entry in root.findall('atom:entry', namespace):
            title = entry.find('atom:title', namespace)
            updated = entry.find('atom:updated', namespace)
            link = entry.find('atom:link', namespace)
            content = entry.find('atom:content', namespace)
            
            title_text = title.text.strip() if title is not None else "No Title"
            updated_text = updated.text.strip() if updated is not None else ""
            link_href = link.attrib.get('href', '') if link is not None else ''
            
            # Formatting update date nicely if possible
            # e.g., "2026-06-15T00:00:00-07:00" -> "2026-06-15"
            date_display = updated_text.split('T')[0] if updated_text else title_text
            
            raw_html = content.text if content is not None else ""
            
            # We want to parse the HTML inside the CDATA to extract distinct individual updates.
            # Usually, the structure is like: <h3>Feature</h3> <p>...</p> <h3>Issue</h3> <p>...</p>
            # Let's split or group these update notes to make them individually selectable.
            individual_updates = []
            if raw_html:
                # Find all occurrences of <h3>Type</h3> followed by content up to the next <h3> or end.
                # We can use regex to split or find matches.
                pattern = r'(<h3>(.*?)</h3>(.*?))(?=<h3>|$)'
                matches = re.findall(pattern, raw_html, re.DOTALL)
                
                if matches:
                    for full_match, tag_type, text_content in matches:
                        tag_type = tag_type.strip()
                        # Clean up text content to extract plain text version for tweeting
                        # Strip HTML tags
                        clean_text = re.sub(r'<[^>]+>', '', text_content).strip()
                        clean_text = re.sub(r'\s+', ' ', clean_text)
                        
                        individual_updates.append({
                            'type': tag_type,
                            'html': f"<h3>{tag_type}</h3>{text_content}",
                            'text': f"[{tag_type}] {clean_text}"
                        })
                else:
                    # Fallback if structure is different
                    clean_text = re.sub(r'<[^>]+>', '', raw_html).strip()
                    clean_text = re.sub(r'\s+', ' ', clean_text)
                    individual_updates.append({
                        'type': 'Update',
                        'html': raw_html,
                        'text': clean_text
                    })
            
            entries.append({
                'title': title_text,
                'date': date_display,
                'link': link_href,
                'updates': individual_updates
            })
            
        return {"success": True, "entries": entries}
    except Exception as e:
        return {"success": False, "error": str(e)}

# HTML / CSS / JS combined in a Flask render template string
INDEX_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>BigQuery Release Notes Tracker</title>
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;600;800&family=Plus+Jakarta+Sans:wght@300;400;500;700&display=swap" rel="stylesheet">
    
    <style>
        :root {
            --bg-primary: #0b0f19;
            --bg-secondary: #161f30;
            --bg-tertiary: #1f2c45;
            --text-primary: #f3f4f6;
            --text-secondary: #9ca3af;
            --accent-blue: #3b82f6;
            --accent-cyan: #06b6d4;
            --accent-purple: #8b5cf6;
            --card-border: rgba(255, 255, 255, 0.08);
            --gradient-1: linear-gradient(135deg, #3b82f6 0%, #8b5cf6 100%);
            --gradient-text: linear-gradient(135deg, #60a5fa 0%, #a78bfa 100%);
            --transition-smooth: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
        }

        * {
            box-sizing: border-box;
            margin: 0;
            padding: 0;
        }

        body {
            font-family: 'Plus Jakarta Sans', sans-serif;
            background-color: var(--bg-primary);
            color: var(--text-primary);
            min-height: 100vh;
            display: flex;
            flex-direction: column;
            overflow-x: hidden;
        }

        header {
            background-color: rgba(22, 31, 48, 0.85);
            backdrop-filter: blur(12px);
            -webkit-backdrop-filter: blur(12px);
            border-bottom: 1px solid var(--card-border);
            padding: 1.25rem 2rem;
            position: sticky;
            top: 0;
            z-index: 100;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }

        .logo-container {
            display: flex;
            align-items: center;
            gap: 0.75rem;
        }

        .logo-icon {
            width: 2.25rem;
            height: 2.25rem;
            background: var(--gradient-1);
            border-radius: 50%;
            display: flex;
            align-items: center;
            justify-content: center;
            font-weight: 800;
            color: white;
            font-family: 'Outfit', sans-serif;
            box-shadow: 0 0 15px rgba(59, 130, 246, 0.4);
        }

        h1 {
            font-family: 'Outfit', sans-serif;
            font-size: 1.5rem;
            font-weight: 700;
            background: var(--gradient-text);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
        }

        .controls {
            display: flex;
            align-items: center;
            gap: 1rem;
        }

        .btn {
            background-color: var(--bg-tertiary);
            border: 1px solid var(--card-border);
            color: var(--text-primary);
            padding: 0.6rem 1.2rem;
            border-radius: 50px;
            cursor: pointer;
            font-family: inherit;
            font-weight: 600;
            font-size: 0.9rem;
            display: flex;
            align-items: center;
            gap: 0.5rem;
            transition: var(--transition-smooth);
        }

        .btn:hover {
            border-color: var(--accent-blue);
            transform: translateY(-2px);
            box-shadow: 0 4px 12px rgba(59, 130, 246, 0.15);
        }

        .btn-primary {
            background: var(--gradient-1);
            border: none;
            color: white;
        }

        .btn-primary:hover {
            box-shadow: 0 4px 15px rgba(139, 92, 246, 0.4);
        }

        .btn-tweet-floating {
            position: fixed;
            bottom: 2rem;
            right: 2rem;
            z-index: 99;
            padding: 1rem 1.5rem;
            border-radius: 50px;
            box-shadow: 0 8px 24px rgba(6, 182, 212, 0.3);
            display: none; /* Shown dynamically */
            animation: bounceIn 0.5s cubic-bezier(0.175, 0.885, 0.32, 1.275);
            background: linear-gradient(135deg, #1d9bf0 0%, #0077b5 100%);
            border: none;
            color: white;
            font-size: 1rem;
        }

        .btn-tweet-floating:hover {
            transform: scale(1.05) translateY(-3px);
            box-shadow: 0 12px 28px rgba(29, 155, 240, 0.4);
            color: white;
        }

        .spinner {
            width: 1.25rem;
            height: 1.25rem;
            border: 3px solid rgba(255, 255, 255, 0.3);
            border-radius: 50%;
            border-top-color: white;
            animation: spin 1s ease-in-out infinite;
            display: none;
        }

        .spinning {
            animation: spin 1s ease-in-out infinite;
        }

        @keyframes spin {
            to { transform: rotate(360deg); }
        }

        @keyframes bounceIn {
            0% { transform: scale(0.3); opacity: 0; }
            50% { transform: scale(1.05); }
            70% { transform: scale(0.9); }
            100% { transform: scale(1); opacity: 1; }
        }

        main {
            flex: 1;
            max-width: 1000px;
            width: 100%;
            margin: 2rem auto;
            padding: 0 1.5rem;
        }

        .feed-container {
            display: flex;
            flex-direction: column;
            gap: 2rem;
        }

        .day-group {
            background-color: var(--bg-secondary);
            border: 1px solid var(--card-border);
            border-radius: 16px;
            padding: 1.5rem;
            box-shadow: 0 10px 30px rgba(0, 0, 0, 0.2);
            transition: var(--transition-smooth);
        }

        .day-group:hover {
            border-color: rgba(255, 255, 255, 0.15);
        }

        .day-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            border-bottom: 1px solid var(--card-border);
            padding-bottom: 0.75rem;
            margin-bottom: 1.25rem;
        }

        .day-title {
            font-family: 'Outfit', sans-serif;
            font-size: 1.25rem;
            font-weight: 600;
            color: var(--text-primary);
        }

        .day-date {
            font-size: 0.85rem;
            color: var(--text-secondary);
            background-color: var(--bg-tertiary);
            padding: 0.3rem 0.75rem;
            border-radius: 20px;
        }

        .updates-list {
            display: flex;
            flex-direction: column;
            gap: 1rem;
        }

        .update-item {
            background-color: rgba(31, 44, 69, 0.4);
            border: 1.5px solid transparent;
            border-radius: 12px;
            padding: 1.25rem;
            position: relative;
            cursor: pointer;
            transition: var(--transition-smooth);
        }

        .update-item:hover {
            background-color: rgba(31, 44, 69, 0.7);
            border-color: rgba(59, 130, 246, 0.3);
        }

        .update-item.selected {
            background-color: rgba(59, 130, 246, 0.1);
            border-color: var(--accent-blue);
            box-shadow: 0 0 15px rgba(59, 130, 246, 0.2);
        }

        .update-item.selected::after {
            content: "✓ Selected";
            position: absolute;
            top: 1rem;
            right: 1rem;
            background-color: var(--accent-blue);
            color: white;
            font-size: 0.75rem;
            font-weight: 700;
            padding: 0.2rem 0.6rem;
            border-radius: 20px;
        }

        /* Styling inside update markup */
        .update-content h3 {
            font-family: 'Outfit', sans-serif;
            font-size: 0.95rem;
            text-transform: uppercase;
            letter-spacing: 0.05em;
            margin-bottom: 0.5rem;
            display: inline-block;
            padding: 0.15rem 0.5rem;
            border-radius: 4px;
        }

        /* Specific tag styles */
        .update-content h3 {
            background-color: rgba(6, 182, 212, 0.2);
            color: #22d3ee;
        }

        .update-content p {
            color: var(--text-primary);
            line-height: 1.6;
            font-size: 0.95rem;
        }

        .update-content a {
            color: var(--accent-cyan);
            text-decoration: none;
            border-bottom: 1px dashed var(--accent-cyan);
            transition: var(--transition-smooth);
        }

        .update-content a:hover {
            color: var(--accent-blue);
            border-bottom-style: solid;
        }

        /* Toast notifications */
        .toast {
            position: fixed;
            bottom: 2rem;
            left: 50%;
            transform: translateX(-50%) translateY(100px);
            background-color: var(--bg-tertiary);
            border: 1px solid var(--accent-blue);
            color: var(--text-primary);
            padding: 0.8rem 1.5rem;
            border-radius: 8px;
            box-shadow: 0 10px 25px rgba(0,0,0,0.5);
            z-index: 1000;
            opacity: 0;
            transition: transform 0.4s cubic-bezier(0.175, 0.885, 0.32, 1.275), opacity 0.4s;
            pointer-events: none;
        }

        .toast.show {
            transform: translateX(-50%) translateY(0);
            opacity: 1;
        }

        /* Error state styling */
        .error-message {
            background-color: rgba(239, 68, 68, 0.1);
            border: 1px solid rgba(239, 68, 68, 0.3);
            color: #fca5a5;
            padding: 1.5rem;
            border-radius: 12px;
            text-align: center;
            margin-top: 2rem;
        }

        /* Empty state styling */
        .empty-state {
            text-align: center;
            padding: 4rem 2rem;
            color: var(--text-secondary);
        }

        /* Footer */
        footer {
            margin-top: auto;
            text-align: center;
            padding: 2rem;
            color: var(--text-secondary);
            font-size: 0.85rem;
            border-top: 1px solid var(--card-border);
        }
    </style>
</head>
<body>

    <header>
        <div class="logo-container">
            <div class="logo-icon">BQ</div>
            <h1>BigQuery Release Notes</h1>
        </div>
        <div class="controls">
            <button id="refresh-btn" class="btn btn-primary" onclick="loadReleaseNotes()">
                <div id="btn-spinner" class="spinner"></div>
                <span id="btn-text">Refresh Feed</span>
            </button>
        </div>
    </header>

    <main>
        <div id="feed-container" class="feed-container">
            <!-- Dynamically populated release notes go here -->
            <div class="empty-state">
                <p>Loading the latest release notes...</p>
            </div>
        </div>
    </main>

    <!-- Floating Tweet Button -->
    <button id="tweet-btn" class="btn-tweet-floating" onclick="tweetSelected()">
        <svg style="width: 20px; height: 20px; fill: white; vertical-align: middle; margin-right: 8px;" viewBox="0 0 24 24">
            <path d="M18.244 2.25h3.308l-7.227 8.26 8.502 11.24H16.17l-5.214-6.817L4.99 21.75H1.68l7.73-8.835L1.254 2.25H8.08l4.713 6.231zm-1.161 17.52h1.833L7.084 4.126H5.117z"></path>
        </svg>
        Tweet Selection
    </button>

    <!-- Toast Notification -->
    <div id="toast" class="toast"></div>

    <footer>
        <p>BigQuery Release Notes Web App &bull; Powered by Flask &amp; Atom</p>
    </footer>

    <script>
        let selectedText = "";
        let selectedLink = "";

        // Function to load and display release notes
        async function loadReleaseNotes() {
            const refreshBtn = document.getElementById("refresh-btn");
            const spinner = document.getElementById("btn-spinner");
            const btnText = document.getElementById("btn-text");
            const feedContainer = document.getElementById("feed-container");

            // Show loading state
            refreshBtn.disabled = true;
            spinner.style.display = "block";
            btnText.textContent = "Updating...";

            try {
                const response = await fetch('/api/notes');
                const data = await response.json();

                if (data.success) {
                    renderFeed(data.entries);
                    showToast("Feed updated successfully!");
                } else {
                    renderError(data.error || "Failed to parse feed data");
                }
            } catch (err) {
                renderError(err.message || "Network error fetching feed");
            } finally {
                // Restore button state
                refreshBtn.disabled = false;
                spinner.style.display = "none";
                btnText.textContent = "Refresh Feed";
            }
        }

        // Render feed entries to DOM
        function renderFeed(entries) {
            const feedContainer = document.getElementById("feed-container");
            feedContainer.innerHTML = "";
            
            // Clear current selection when feed refreshes
            deselectAll();

            if (!entries || entries.length === 0) {
                feedContainer.innerHTML = '<div class="empty-state"><p>No release notes found.</p></div>';
                return;
            }

            entries.forEach(entry => {
                const dayGroup = document.createElement("div");
                dayGroup.className = "day-group";

                const dayHeader = document.createElement("div");
                dayHeader.className = "day-header";

                const dayTitle = document.createElement("div");
                dayTitle.className = "day-title";
                dayTitle.textContent = entry.title;

                const dayDate = document.createElement("div");
                dayDate.className = "day-date";
                dayDate.textContent = entry.date;

                dayHeader.appendChild(dayTitle);
                dayHeader.appendChild(dayDate);
                dayGroup.appendChild(dayHeader);

                const updatesList = document.createElement("div");
                updatesList.className = "updates-list";

                entry.updates.forEach(update => {
                    const updateItem = document.createElement("div");
                    updateItem.className = "update-item";
                    
                    const updateContent = document.createElement("div");
                    updateContent.className = "update-content";
                    updateContent.innerHTML = update.html;

                    updateItem.appendChild(updateContent);
                    
                    // Handle click/selection
                    updateItem.onclick = function(e) {
                        // If click is on a link, let it handle itself
                        if (e.target.tagName === 'A') return;
                        
                        selectUpdate(updateItem, update.text, entry.link);
                    };

                    updatesList.appendChild(updateItem);
                });

                dayGroup.appendChild(updatesList);
                feedContainer.appendChild(dayGroup);
            });
        }

        // Render error state
        function renderError(message) {
            const feedContainer = document.getElementById("feed-container");
            feedContainer.innerHTML = `
                <div class="error-message">
                    <h3>Error Loading Feed</h3>
                    <p>${message}</p>
                </div>
            `;
            showToast("Failed to retrieve feed: " + message);
        }

        // Handle item selection
        function selectUpdate(element, text, link) {
            const isAlreadySelected = element.classList.contains("selected");
            
            // Remove selection from all items
            deselectAll();

            if (!isAlreadySelected) {
                element.classList.add("selected");
                selectedText = text;
                selectedLink = link;
                document.getElementById("tweet-btn").style.display = "flex";
            }
        }

        // Deselect all items
        function deselectAll() {
            document.querySelectorAll(".update-item").forEach(item => {
                item.classList.remove("selected");
            });
            selectedText = "";
            selectedLink = "";
            document.getElementById("tweet-btn").style.display = "none";
        }

        // Tweet selection
        function tweetSelected() {
            if (!selectedText) return;

            // Shorten text if it exceeds tweet length limits
            let tweetBody = selectedText;
            const linkText = selectedLink ? ` ${selectedLink}` : "";
            const maxLength = 280 - linkText.length - 20; // reserve room for tags/etc.

            if (tweetBody.length > maxLength) {
                tweetBody = tweetBody.substring(0, maxLength - 3) + "...";
            }

            const finalTweet = `${tweetBody}${linkText}`;
            const tweetUrl = `https://twitter.com/intent/tweet?text=${encodeURIComponent(finalTweet)}`;
            
            window.open(tweetUrl, '_blank', 'noopener,noreferrer');
        }

        // Toast feedback handler
        function showToast(message) {
            const toast = document.getElementById("toast");
            toast.textContent = message;
            toast.classList.add("show");
            setTimeout(() => {
                toast.classList.remove("show");
            }, 3000);
        }

        // Initial load
        window.addEventListener("DOMContentLoaded", loadReleaseNotes);
    </script>
</body>
</html>
"""

@app.route('/')
def index():
    return render_template_string(INDEX_TEMPLATE)

@app.route('/api/notes')
def api_notes():
    res = fetch_and_parse_feed()
    return jsonify(res)

if __name__ == '__main__':
    app.run(host='127.0.0.1', port=5000, debug=True)
