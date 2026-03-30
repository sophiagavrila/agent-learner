from __future__ import annotations

from dataclasses import dataclass
from urllib.parse import urlparse

import trafilatura


@dataclass
class WebContent:
    """Extracted article content and metadata from a web URL."""

    url: str
    title: str
    author: str
    date: str
    text: str
    source_domain: str


def extract_web_content(url: str) -> WebContent:
    """Extract clean article content from a URL using trafilatura.

    Downloads the page, extracts the main text content with metadata
    (title, author, publication date), and returns a structured result.

    Args:
        url: The web URL to extract content from.

    Returns:
        A WebContent dataclass with the extracted text and metadata.

    Raises:
        RuntimeError: If the page cannot be fetched or no content is extracted.
    """
    downloaded = trafilatura.fetch_url(url)
    if not downloaded:
        raise RuntimeError(f"Failed to fetch URL: {url}")

    # bare_extraction returns a Document object with text + metadata in one pass
    result = trafilatura.bare_extraction(
        downloaded,
        url=url,
        include_comments=False,
        include_tables=True,
        favor_precision=True,
    )

    if result is None or not result.text:
        raise RuntimeError(f"Failed to extract content from: {url}")

    domain = urlparse(url).netloc

    return WebContent(
        url=url,
        title=result.title or "",
        author=result.author or "",
        date=result.date or "",
        text=result.text,
        source_domain=domain,
    )
