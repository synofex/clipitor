"""Makes one release for the newest version of Clipitor for Windows that has none yet. Versions in between are told in the same release.

Two rules: the website lists a version only some hours after it came out, and two releases here are at least 6 hours apart."""
import datetime as dt
import json
import subprocess
import tempfile
import urllib.request

LIST = "https://clipitor.com/pub/updates.json"
APART = dt.timedelta(hours=6)
TAG = "app-v"


def number(version: str) -> tuple:
    return tuple(int(x) for x in version.split("."))


def when(text: str) -> dt.datetime:
    return dt.datetime.fromisoformat(text.replace("Z", "+00:00"))


def plan(updates: list, releases: list, now: dt.datetime) -> tuple | None:
    """(version, title, notes) of the release to make now, or None. `releases`: [{"tagName", "publishedAt"}]."""
    ours = [r for r in releases if r["tagName"].startswith(TAG)]
    if any(now - when(r["publishedAt"]) < APART for r in ours):
        return None
    told = max((number(r["tagName"][len(TAG):]) for r in ours), default=(0,))
    fresh = sorted((u for u in updates if u["kind"] == "app" and number(u["version"]) > told), key=lambda u: number(u["version"]), reverse=True)
    if not fresh:
        return None
    text = ["**[Download Clipitor for Windows](https://clipitor.com/download)** (free, needs a free account). "
            "Already have it? The app shows you the update by itself."]
    for u in fresh:
        text.append(f"### {'New in ' + u['version'] if len(fresh) > 1 else 'New in this version'}")
        if u["lead"]:
            text.append(u["lead"])
        text.append("\n".join(f"- **{name}.** {line}" for name, line in u["items"]))
    text.append("---\n\nEvery update by date: https://clipitor.com/updates\n\nThe Windows app is free, but its code is not in this project. "
                'The "Source code" files below are the open source version of Clipitor, which you host yourself.')
    return fresh[0]["version"], fresh[0]["title"], "\n\n".join(x for x in text if x)


def main():
    ask = urllib.request.Request(LIST, headers={"User-Agent": "clipitor-releases"})
    with urllib.request.urlopen(ask, timeout=30) as r:
        updates = json.load(r)["updates"]
    got = subprocess.run(["gh", "release", "list", "--limit", "100", "--json", "tagName,publishedAt"], check=True, capture_output=True, text=True)
    new = plan(updates, json.loads(got.stdout), dt.datetime.now(dt.timezone.utc))
    if not new:
        return print("Nothing to tell yet.")
    version, title, notes = new
    with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False, encoding="utf-8") as f:
        f.write(notes)
    subprocess.run(["gh", "release", "create", TAG + version, "--target", "main", "--title", title, "--notes-file", f.name, "--latest"], check=True)


if __name__ == "__main__":
    main()
