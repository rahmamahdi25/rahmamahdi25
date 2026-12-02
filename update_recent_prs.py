"""Rewrite the RECENT_PRS section of README.md from prs.json (GitHub GraphQL search output)."""
import json
import re
from datetime import datetime
from pathlib import Path

README = Path("README.md")
START, END = "<!-- RECENT_PRS:START -->", "<!-- RECENT_PRS:END -->"
STATE_BADGE = {"OPEN": "🟢 Open", "MERGED": "🟣 Merged", "CLOSED": "🔴 Closed"}


def excerpt(text, limit=140):
    text = " ".join((text or "").split())
    if len(text) <= limit:
        return text
    return text[:limit].rsplit(" ", 1)[0] + "…"


def render(pr):
    date = datetime.fromisoformat(pr["createdAt"].replace("Z", "+00:00")).strftime("%b %-d, %Y")
    repo = pr["repository"]["nameWithOwner"]
    line = (
        f"- **[{pr['title']}]({pr['url']})**  \n"
        f"  [`{repo}`](https://github.com/{repo}) · {STATE_BADGE.get(pr['state'], pr['state'])} · {date}"
    )
    summary = excerpt(pr.get("bodyText"))
    if summary:
        line += f"\n  > {summary}"
    return line


prs = [n for n in json.loads(Path("prs.json").read_text())["data"]["search"]["nodes"] if n]
body = "\n".join(render(pr) for pr in prs) or "_No pull requests yet._"

readme = README.read_text()
pattern = re.compile(re.escape(START) + r".*?" + re.escape(END), re.S)
README.write_text(pattern.sub(f"{START}\n{body}\n{END}", readme))
