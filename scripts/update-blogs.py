import html
import re
from datetime import datetime
from email.utils import parsedate_to_datetime
from pathlib import Path
from xml.etree import ElementTree

import requests

FEED_URL = "https://iamgovinda.github.io/signal-and-schema/rss.xml"
README_PATH = Path("README.md")
MAX_POSTS = 5
START_MARKER = "<!-- BLOG_START -->"
END_MARKER = "<!-- BLOG_END -->"


def fetch_posts():
    response = requests.get(FEED_URL, timeout=30)
    response.raise_for_status()
    root = ElementTree.fromstring(response.content)
    posts = []

    for item in root.findall("./channel/item")[:MAX_POSTS]:
        title = (item.findtext("title") or "").strip()
        link = (item.findtext("link") or "").strip()
        raw_date = (item.findtext("pubDate") or "").strip()
        description = item.findtext("description") or ""

        if not title or not link:
            continue

        published = parsedate_to_datetime(raw_date) if raw_date else None
        description = html.unescape(re.sub(r"<[^>]+>", " ", description))
        description = " ".join(description.split())
        if len(description) > 220:
            description = description[:217].rsplit(" ", 1)[0] + "..."

        posts.append({
            "title": title,
            "link": link,
            "date": published.strftime("%b %d, %Y") if published else "",
            "description": description,
        })

    if not posts:
        raise RuntimeError(f"No blog posts found in RSS feed: {FEED_URL}")
    return posts


def update_readme(posts):
    content = README_PATH.read_text(encoding="utf-8")
    if content.count(START_MARKER) != 1 or content.count(END_MARKER) != 1:
        raise RuntimeError("README must contain exactly one BLOG_START and BLOG_END marker.")

    lines = []
    for post in posts:
        date = f" — {post['date']}" if post["date"] else ""
        lines.append(f"- [{post['title']}]({post['link']}){date}")
        if post["description"]:
            lines.append(f"  {post['description']}")

    replacement = START_MARKER + "\n" + "\n".join(lines) + "\n" + END_MARKER
    updated = re.sub(
        re.escape(START_MARKER) + r"[\s\S]*?" + re.escape(END_MARKER),
        lambda _: replacement,
        content,
        count=1,
    )
    README_PATH.write_text(updated, encoding="utf-8")
    print(f"Updated README with {len(posts)} posts from Signal & Schema.")


if __name__ == "__main__":
    update_readme(fetch_posts())
