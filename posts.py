"""Discover public links, archive screenshots, and review saved posts."""

import argparse
import csv
import json
import sys
from datetime import datetime
from pathlib import Path
from urllib.parse import urlsplit

import discovery
import evidence

FIELDS = ("url", "quote", "captured_at", "reason", "attachment")


def read_posts(path, queries):
    terms = [q.casefold() for q in queries]
    with path.open(encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source, strict=True)
        headers = reader.fieldnames or []
        if "url" not in headers or len(headers) != len(set(headers)):
            raise ValueError("Use unique CSV headers including url")
        for row in reader:
            if None in row or None in row.values():
                raise ValueError(f"Check CSV column count at line {reader.line_num}")
            post = {key: row.get(key, "").strip() for key in FIELDS}
            url = post["url"]
            parts = urlsplit(url)
            if (parts.scheme not in ("http", "https") or not parts.hostname
                    or parts.username is not None or any(c.isspace() for c in url)):
                raise ValueError(f"Expected a public HTTP(S) link at line {reader.line_num}")
            if post["captured_at"]:
                try:
                    stamp = datetime.fromisoformat(post["captured_at"].replace("Z", "+00:00"))
                    if stamp.tzinfo is None:
                        raise ValueError
                except ValueError:
                    raise ValueError(f"Use an ISO timestamp with timezone at line {reader.line_num}")
            if terms and not any(term in post[field].casefold()
                                 for field in ("quote", "url") for term in terms):
                continue
            missing = [key for key in FIELDS if not post[key]]
            yield dict(post, missing=missing, completeness=100 * (len(FIELDS) - len(missing)) // len(FIELDS))


def draft(posts):
    if not posts:
        return "No matching posts."
    lines = ["Draft request for platform review", "",
             "Please review the following posts and remove any content that violates your rules.",
             "I have included my reasons for disputing the quoted statements where available."]
    for number, post in enumerate(posts, 1):
        lines.extend(["", f"{number}. {post['url']}"])
        for key, label in [("captured_at", "Captured"), ("quote", "Quoted text"),
                           ("reason", "Why I dispute it"), ("attachment", "Attachment reference")]:
            if post[key]:
                lines.append(label)
                lines.extend("    " + line for line in post[key].splitlines())
    lines.extend(["", "Private checklist — remove before sending",
                  "Check each quote and link, separate platforms, and attach the referenced files."])
    for number, post in enumerate(posts, 1):
        if "duplicate_of" in post:
            lines.append(f"{number}. Possible duplicate of {post['duplicate_of']}.")
        missing = ", ".join(post["missing"]) or "none"
        lines.append(f"{number}. {post['completeness']}% complete. Missing fields — {missing}")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_mutually_exclusive_group()
    actions.add_argument("--discover", choices=["brave", "hn"], help="Search online for candidate URLs")
    actions.add_argument("--archive", type=Path, metavar="IMAGE", help="Preserve a screenshot")
    actions.add_argument("--verify", type=Path, metavar="DIR", help="Check archived screenshot hashes")
    actions.add_argument("--drafts", type=Path, metavar="DIR", help="Export individual requests")
    parser.add_argument("--limit", type=int, default=10, help="Online result limit (1-20)")
    parser.add_argument("csv", nargs="?", type=Path, help=", ".join(FIELDS))
    parser.add_argument("-q", "--query", action="append", default=[],
                        help="Match text in quote or URL. Repeat for alternatives.")
    parser.add_argument("--json", action="store_true", help="Show structured matches")
    parser.add_argument("-o", "--output", type=Path, help="Create a new file")
    args = parser.parse_args()
    try:
        if args.discover:
            if args.csv or args.json or len(args.query) != 1 or not 1 <= args.limit <= 20:
                parser.error("Discovery requires one -q query, limit 1-20 and no input CSV or --json")
            links = discovery.search(args.discover, args.query[0], args.limit)
            if args.output:
                with evidence.private_open(args.output) as dest:
                    discovery.write_candidates(dest, links, FIELDS)
            else:
                discovery.write_candidates(sys.stdout, links, FIELDS)
            print(f"{len(links)} candidate links. Review before quoting.", file=sys.stderr)
            return
        if args.archive:
            if not args.output or args.csv or args.json or args.query:
                parser.error("Use --archive IMAGE -o DIRECTORY")
            print(evidence.archive(args.archive, args.output))
            return
        if not args.csv:
            parser.error("Provide a CSV file")
        posts = list(read_posts(args.csv, args.query))
        evidence.annotate(posts)
        if args.verify:
            if args.output or args.json:
                parser.error("--verify prints a summary only")
            print(f"Verified {evidence.verify(posts, args.verify)} attachment references.")
            return
        if args.drafts:
            if args.output or args.json:
                parser.error("--drafts takes a new directory instead of -o or --json")
            evidence.export(posts, args.drafts)
            print(f"Review {args.drafts / 'private.json'} before submitting any drafts.")
            return
        output = json.dumps(posts, indent=2, ensure_ascii=False) if args.json else draft(posts)
        if args.output:
            with evidence.private_open(args.output) as dest:
                print(output, file=dest)
        else:
            print(output)
    except (ValueError, OSError, csv.Error) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
