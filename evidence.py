"""Archive explicitly selected screenshots and export reviewed requests."""

import hashlib
import json
import os
import re
from datetime import datetime, timezone
from urllib.parse import urlsplit

GUIDES = {
    "bsky.app": ("Bluesky", "Open the post menu and choose Report post.",
                 "https://bsky.social/about/blog/09-04-2024-welcome"),
    "reddit.com": ("Reddit", "Open the post or comment menu and choose Report.",
                   "https://support.reddithelp.com/hc/en-us/articles/360058309512"),
    "x.com": ("X", "Review the post using the X reporting guide.",
              "https://help.x.com/en/safety-and-security/report-a-post"),
    "instagram.com": ("Instagram", "Check the Instagram post reporting guide.",
                      "https://srt.facebook.com/help/instagram/192435014247952"),
    "facebook.com": ("Facebook", "Review this post in Facebook.", ""),
}


def private_open(path, mode="x"):
    return open(path, mode, encoding=None if "b" in mode else "utf-8",
                opener=lambda name, flags: os.open(name, flags, 0o600))


def archive(source, folder):
    if not source.is_file():
        raise ValueError("Select a screenshot file")
    data = source.read_bytes()
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        suffix = ".png"
    elif data.startswith(b"\xff\xd8\xff"):
        suffix = ".jpg"
    else:
        raise ValueError("Expected a PNG or JPEG screenshot")
    name = hashlib.sha256(data).hexdigest() + suffix
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    target = folder / name
    try:
        with private_open(target, "xb") as dest:
            dest.write(data)
    except FileExistsError:
        if target.is_symlink() or not target.is_file() or target.read_bytes() != data:
            raise ValueError("Archive collision or changed screenshot") from None
    return name


def verify(posts, folder):
    checked = 0
    for index, post in enumerate(posts, 1):
        name = post["attachment"]
        if not name:
            continue
        if not re.fullmatch(r"[a-f0-9]{64}\.(png|jpg)", name):
            raise ValueError(f"Row {index} needs an archived filename")
        target = folder / name
        if target.is_symlink() or not target.is_file():
            raise ValueError(f"Missing or unsafe attachment for row {index}")
        if hashlib.sha256(target.read_bytes()).hexdigest() != target.stem:
            raise ValueError(f"Screenshot changed for row {index}")
        checked += 1
    if not checked:
        raise ValueError("No attachments to verify")
    return checked


def annotate(posts):
    seen = {}
    for index, post in enumerate(posts, 1):
        parts = urlsplit(post["url"])
        host = parts.hostname.lower()
        if host.startswith("www."):
            host = host[4:]
        if host == "twitter.com":
            host = "x.com"
        post["platform"] = host
        key = (host, parts.port, parts.path, parts.query, parts.fragment, post["quote"])
        first = seen.setdefault(key, index)
        if first != index:
            post["duplicate_of"] = first


def export(posts, folder):
    reviewed = [(i, p) for i, p in enumerate(posts, 1) if p["quote"] and p["reason"]]
    if not reviewed:
        raise ValueError("Add a quote and reason to at least one matching row")
    folder.mkdir(mode=0o700)
    checklist = []
    for index, post in reviewed:
        host = post["platform"]
        slug = re.sub("[^a-z0-9.-]", "_", host)[:100].strip(".") or "other"
        name, tip, guide = GUIDES.get(host, (host, "Check the site's reporting options.", ""))
        filename = f"{index:03}-{slug}.txt"
        with private_open(folder / filename) as dest:
            print(f"Request for {name} review\n\n{post['url']}", file=dest)
            if post["captured_at"]:
                print("Captured", post["captured_at"], file=dest)
            print("\nQuoted text", file=dest)
            for line in post["quote"].splitlines():
                print("> " + line, file=dest)
            print("\nWhy I dispute this statement", post["reason"], sep="\n", file=dest)
            print("\nPlease review this content and remove it if it violates your rules.", file=dest)
        checklist.append(dict(file=filename, instructions=tip, guide=guide,
                              attachment=post["attachment"], duplicate_of=post.get("duplicate_of")))
    with private_open(folder / "private.json") as dest:
        json.dump(dict(created=datetime.now(timezone.utc).isoformat(),
                       skipped=len(posts)-len(reviewed), drafts=checklist), dest, indent=2)
