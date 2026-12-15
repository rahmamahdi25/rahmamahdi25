"""Rewrite the RECENT_PRS section of README.md from prs.json (GitHub GraphQL search output)."""
# The docstring above says what the script does: it takes the output of a
# GitHub GraphQL `search` query (saved as prs.json) and rewrites a marked
# section of README.md with a list of pull requests.

import json  # parse prs.json
import re  # find and replace the marked block in the README
from datetime import datetime  # turn GitHub's ISO timestamps into readable dates
from pathlib import Path  # convenient file reading and writing

# Path to the README in the current working directory (nothing is read yet).
README = Path("README.md")

# Two HTML comments that mark where the generated list goes. GitHub doesn't
# show HTML comments when it renders Markdown, so they're invisible anchors.
START, END = "<!-- RECENT_PRS:START -->", "<!-- RECENT_PRS:END -->"

# Map GitHub's PR states to emoji labels.
STATE_BADGE = {"OPEN": "🟢 Open", "MERGED": "🟣 Merged", "CLOSED": "🔴 Closed"}


def excerpt(text, limit=140):
    """Shorten a PR description to one line of at most `limit` characters."""
    # `text or ""` turns None (a PR with no description) into an empty string.
    # .split() with no arguments splits on any whitespace and drops empty
    # pieces; " ".join puts the words back with single spaces. The result is
    # one tidy line, so a newline can't break the Markdown blockquote.
    text = " ".join((text or "").split())

    # Already short enough: return it unchanged.
    if len(text) <= limit:
        return text

    # text[:limit] cuts to `limit` characters, possibly mid-word.
    # .rsplit(" ", 1)[0] splits once at the last space and keeps the left
    # part, which drops the partial word. "…" shows the text was cut.
    return text[:limit].rsplit(" ", 1)[0] + "…"


def render(pr):
    """Turn one PR object from the GraphQL result into a Markdown bullet."""
    # createdAt looks like "2026-12-01T18:22:05Z". Python before 3.11 can't
    # parse the trailing "Z" with fromisoformat, so it's swapped for "+00:00".
    # "%b %-d, %Y" gives e.g. "Dec 1, 2026"; the "-" removes the leading zero.
    # Note: "%-d" works on Linux and macOS but not on Windows.
    date = datetime.fromisoformat(pr["createdAt"].replace("Z", "+00:00")).strftime("%b %-d, %Y")

    # The repository as "owner/repo".
    repo = pr["repository"]["nameWithOwner"]

    # Two lines of Markdown:
    #   1. A bullet with the PR title in bold, linking to the PR. The two
    #      spaces before "\n" are a Markdown hard line break, so the next line
    #      stays inside the same bullet.
    #   2. An indented line: repo name in code formatting (linking to the
    #      repo) · state badge · date. STATE_BADGE.get(...) falls back to the
    #      raw state string if it isn't in the dict.
    # Note: a title containing "]" or "*" can break the link or bold text.
    line = (
        f"- **[{pr['title']}]({pr['url']})**  \n"
        f"  [`{repo}`](https://github.com/{repo}) · {STATE_BADGE.get(pr['state'], pr['state'])} · {date}"
    )

    # pr.get("bodyText") reads the description safely (None if missing).
    summary = excerpt(pr.get("bodyText"))

    # If there's a non-empty summary, add it as an indented blockquote
    # under the bullet.
    if summary:
        line += f"\n  > {summary}"

    return line


# Read prs.json, parse it, and go down to the list of search results:
# ["data"]["search"]["nodes"]. `if n` drops null entries, which GitHub search
# can return for items you can't access or that don't match the query's
# fragment type.
prs = [n for n in json.loads(Path("prs.json").read_text())["data"]["search"]["nodes"] if n]

# Render every PR and join them with newlines. An empty list gives "", which
# is falsy, so `or` uses the italic placeholder instead.
body = "\n".join(render(pr) for pr in prs) or "_No pull requests yet._"

# Read the current README into a string.
readme = README.read_text()

# Regex matching everything from START to END, markers included.
#   re.escape(...)  matches the markers' characters ("!", "-") literally.
#   .*?             non-greedy, so it stops at the first END.
#   re.S (DOTALL)   lets "." match newlines, so the match can span lines.
pattern = re.compile(re.escape(START) + r".*?" + re.escape(END), re.S)

# Replace the whole marked block with fresh markers around the new body and
# write the README back. Everything outside the markers stays the same.
# Notes:
#   - If the markers are missing, sub() changes nothing and the script still
#     finishes without an error.
#   - sub() treats its replacement string as a template, so a backslash in a
#     PR title or description can raise "bad escape" or insert the wrong text.
#     Passing a function avoids that:
#       pattern.sub(lambda _: f"{START}\n{body}\n{END}", readme)
README.write_text(pattern.sub(f"{START}\n{body}\n{END}", readme))
