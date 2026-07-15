from __future__ import annotations

import hashlib
import io
import re
import urllib.request
from html.parser import HTMLParser
from typing import Callable, Protocol
from urllib.parse import urlparse

from .models import Question, WebSource


class WebCollector(Protocol):
    def collect(self, question: Question) -> list[WebSource]: ...


class _TextExtractor(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts: list[str] = []
        self.title_parts: list[str] = []
        self._ignored = 0
        self._in_title = False

    def handle_starttag(self, tag: str, attrs) -> None:
        if tag in {"script", "style", "noscript"}:
            self._ignored += 1
        elif tag == "title":
            self._in_title = True

    def handle_endtag(self, tag: str) -> None:
        if tag in {"script", "style", "noscript"} and self._ignored:
            self._ignored -= 1
        elif tag == "title":
            self._in_title = False

    def handle_data(self, data: str) -> None:
        if self._ignored:
            return
        value = data.strip()
        if value:
            self.parts.append(value)
            if self._in_title:
                self.title_parts.append(value)


class LinkedWebsiteCollector:
    """Fetch the dedicated web link stored on a web-routed question."""

    def __init__(self, opener: Callable | None = None, timeout: float = 20,
                 max_bytes: int = 5_000_000):
        self._opener = opener or urllib.request.urlopen
        self.timeout = timeout
        self.max_bytes = max_bytes

    def collect(self, question: Question) -> list[WebSource]:
        url = question.web_link.strip()
        parsed = urlparse(url)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            # "sample link" and "N/A" remain safe placeholders until replaced.
            return []
        request = urllib.request.Request(url, headers={
            "User-Agent": "COS-Document-Intelligence/1.0",
        })
        with self._opener(request, timeout=self.timeout) as response:
            data = response.read(self.max_bytes + 1)
            if len(data) > self.max_bytes:
                raise ValueError(f"Web response exceeds {self.max_bytes} bytes: {url}")
            content_type = response.headers.get("Content-Type", "").lower()
            final_url = response.geturl()

        if "application/pdf" in content_type or data.startswith(b"%PDF"):
            from pypdf import PdfReader
            reader = PdfReader(io.BytesIO(data))
            content = "\n".join(page.extract_text() or "" for page in reader.pages)
            title = final_url.rsplit("/", 1)[-1] or "Web PDF"
        else:
            charset_match = re.search(r"charset=([^;\s]+)", content_type)
            charset = charset_match.group(1).strip('"\'') if charset_match else "utf-8"
            html = data.decode(charset, errors="replace")
            parser = _TextExtractor()
            parser.feed(html)
            content = "\n".join(parser.parts)
            title = " ".join(parser.title_parts) or parsed.netloc
        content = re.sub(r"[ \t]+", " ", content).strip()
        if not content:
            raise ValueError(f"No readable content found at {final_url}")
        source_id = "web:" + hashlib.sha1(final_url.encode()).hexdigest()[:16]
        return [WebSource(source_id, title, final_url, content)]


def collect_web_sources(question: Question, collector: WebCollector) -> list[WebSource]:
    """Collect linked evidence only for questions routed to web search."""
    if question.data_source != "web search":
        return []
    return collector.collect(question)
