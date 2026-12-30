"""Find candidate URLs. Search snippets are never treated as quotations."""

import csv
import json
import os
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, HTTPRedirectHandler, build_opener


class NoRedirect(HTTPRedirectHandler):
    """Never forward a subscription key to another destination."""
    def redirect_request(self, *args):
        return None


def search(provider, query, limit):
    if not query.strip():
        raise ValueError("Enter a nonempty search query")
    headers = {"Accept": "application/json"}
    if provider == "brave":
        key = os.getenv("BRAVE_SEARCH_API_KEY")
        if not key:
            raise ValueError("Set BRAVE_SEARCH_API_KEY for web search")
        headers["X-Subscription-Token"] = key
        endpoint = "https://api.search.brave.com/res/v1/web/search"
        params = {"q": query, "count": limit, "text_decorations": "false"}
    else:
        endpoint = "https://hn.algolia.com/api/v1/search_by_date"
        params = {"query": query, "hitsPerPage": limit}
    request = Request(endpoint + "?" + urlencode(params), headers=headers)
    with build_opener(NoRedirect).open(request, timeout=15) as response:
        data = json.load(response)
    try:
        if provider == "brave":
            links = [item["url"] for item in data["web"]["results"]]
        else:
            links = ["https://news.ycombinator.com/item?id=" + str(item["objectID"])
                     for item in data["hits"]]
        for link in links:
            parsed = urlsplit(link)
            if (not link.startswith(("https://", "http://")) or not parsed.hostname
                    or parsed.username is not None or any(c.isspace() for c in link)):
                raise ValueError("Invalid link in search response")
    except (KeyError, TypeError, AttributeError):
        raise ValueError("Unexpected search response. No results saved.") from None
    return list(dict.fromkeys(links))[:limit]


def write_candidates(dest, links, fields):
    writer = csv.DictWriter(dest, fieldnames=fields)
    writer.writeheader()
    for link in links:
        writer.writerow({"url": link})
