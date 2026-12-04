"""Refresh both profile stats SVGs using the options in README.md."""

import re
import time
from html import unescape
from pathlib import Path
from urllib.error import URLError
from urllib.request import Request, urlopen
from xml.etree import ElementTree


STATS_API = "https://github-readme-stats-jordan231111.vercel.app/api"
CARD_SOURCE = re.compile(
    r'(?:src|srcset)="\./(assets/github-stats-(?:dark|light)\.svg)\?([^"]+)"'
)
CARD_PATHS = ["assets/github-stats-dark.svg", "assets/github-stats-light.svg"]


def fetch_card(query):
    request = Request(
        f"{STATS_API}?{unescape(query)}",
        headers={"Accept": "image/svg+xml", "Pragma": "no-cache"},
    )
    for retry_delay in (2, 5, None):
        try:
            with urlopen(request, timeout=20) as response:
                if response.headers.get_content_type() != "image/svg+xml":
                    raise ValueError("Vercel returned a response other than an SVG")
                svg = response.read()

            root = ElementTree.fromstring(svg)
            if root.tag != "{http://www.w3.org/2000/svg}svg" or root.find(
                ".//*[@data-testid='main-card-body']"
            ) is None:
                raise ValueError("Vercel returned an SVG without the stats card")

            return b"\n".join(line.rstrip() for line in svg.strip().splitlines()) + b"\n"
        except (URLError, TimeoutError, ValueError, ElementTree.ParseError):
            if retry_delay is None:
                raise
            time.sleep(retry_delay)


def main():
    readme = Path("README.md").read_text(encoding="utf-8")
    sources = CARD_SOURCE.findall(readme)
    if sorted(path for path, _ in sources) != CARD_PATHS:
        raise ValueError("Expected one dark and one light stats image in README.md")

    # Fetch and validate both cards before replacing the published copies.
    cards = {Path(path): fetch_card(query) for path, query in sources}
    for path, svg in cards.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(svg)


if __name__ == "__main__":
    main()
