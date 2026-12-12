from __future__ import annotations

import json
import urllib.parse
import urllib.request
import webbrowser


def web_open(url: str) -> str:
    url = str(url or "").strip()
    if not url:
        return "URL is missing."
    if "://" not in url:
        url = "https://" + url
    webbrowser.open(url)
    return f"Opened {url}."


def web_search(query: str) -> str:
    query = str(query or "").strip()
    if not query:
        return "Search query is missing."
    url = "https://www.google.com/search?q=" + urllib.parse.quote_plus(query)
    webbrowser.open(url)
    return f"Opened web search for: {query}"


def web_wikipedia_summary(topic: str, sentences: int = 3) -> str:
    topic = str(topic or "").strip()
    if not topic:
        return "Wikipedia topic is missing."
    slug = urllib.parse.quote(topic.replace(" ", "_"))
    url = f"https://en.wikipedia.org/api/rest_v1/page/summary/{slug}"
    try:
        with urllib.request.urlopen(url, timeout=8) as response:
            data = json.loads(response.read().decode("utf-8"))
        extract = data.get("extract") or "No summary found."
        return extract
    except Exception as exc:
        return f"Could not fetch Wikipedia summary: {exc}. I opened a browser search instead. " + web_search(topic)
