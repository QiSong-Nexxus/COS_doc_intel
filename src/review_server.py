from __future__ import annotations

import argparse
import json
import mimetypes
import threading
import urllib.parse
import webbrowser
import zipfile
from dataclasses import asdict
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import fitz

from .answering import answer_question
from .outline import parse_outline
from .pipeline import build_index, load_index
from .retrieval import RetrievalConfig, Retriever
from .web_collection import (GoogleSearchCollector, WebCollector,
                             answer_web_search_question)


class ReviewApp:
    def __init__(self, data_dir: Path, outline: Path, output: Path, top_k: int,
                 model: str | None, verify: bool,
                 retrieval_config: RetrievalConfig | None = None,
                 web_collector: WebCollector | None = None,
                 chunk_tokens: int = 400, chunk_overlap: int = 50):
        self.data_dir = data_dir.resolve()
        self.output = output.resolve()
        self.output.mkdir(parents=True, exist_ok=True)
        cache = self.output / "chunks.jsonl"
        self.chunks = load_index(cache) if cache.exists() else build_index(
            data_dir, output, max_tokens=chunk_tokens,
            overlap_tokens=chunk_overlap,
        )[0]
        self.chunk_by_id = {chunk.id: chunk for chunk in self.chunks}
        self.questions = parse_outline(outline)
        self.question_by_id = {question.id: question for question in self.questions}
        # The review UI intentionally uses local keyword retrieval only. Hybrid
        # and semantic modes remain available through the batch CLI.
        self.retriever = Retriever(
            self.chunks, retrieval_config or RetrievalConfig(mode="bm25"),
        )
        self.web_collector = web_collector or GoogleSearchCollector(model=model)
        self.top_k = top_k
        self.model = model
        self.verify = verify
        self.lock = threading.Lock()
        self.answers = self._load_answers()

    def _load_answers(self) -> dict[str, dict]:
        path = self.output / "answers.json"
        if not path.exists():
            path = self.output / "answers.jsonl"
            if not path.exists(): return {}
            records = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
        else:
            records = json.loads(path.read_text(encoding="utf-8"))
        return {item["question_id"]: item for item in records}

    def payload(self) -> dict:
        documents: dict[str, dict] = {}
        for chunk in self.chunks:
            entry = documents.setdefault(chunk.document, {
                "name": chunk.document, "chunks": 0, "pages": set(),
                "sections": set(), "images": set(),
            })
            entry["chunks"] += 1
            entry["pages"].update(chunk.pages)
            if chunk.section:
                entry["sections"].add(chunk.section)
            for image in chunk.images:
                entry["images"].add((image.get("page"), image.get("xref"),
                                     tuple(image.get("coordinates") or [])))
        docs = [{
            "name": value["name"], "chunks": value["chunks"],
            "pages": sorted(value["pages"]),
            "sections": sorted(value["sections"]),
            "image_count": len(value["images"]),
        } for value in documents.values()]
        return {
            "questions": [{**asdict(q), "has_answer": q.id in self.answers} for q in self.questions],
            "documents": sorted(docs, key=lambda item: item["name"].lower()),
            "answers": self.answers,
        }

    def answer(self, question_id: str) -> dict:
        question = self.question_by_id.get(question_id)
        if not question: raise KeyError(f"Unknown question: {question_id}")
        sources = [chunk for chunk, _ in self.retriever.search(question, self.top_k)]
        if question.data_source == "web search":
            result = answer_web_search_question(
                question, sources, collector=self.web_collector, model=self.model,
            ).to_dict()
        else:
            result = answer_question(
                question, sources, model=self.model, verify=self.verify,
            ).to_dict()
        with self.lock:
            self.answers[question_id] = result
            ordered = [self.answers[q.id] for q in self.questions if q.id in self.answers]
            (self.output / "answers.json").write_text(json.dumps(ordered, indent=2, ensure_ascii=False), encoding="utf-8")
            with (self.output / "answers.jsonl").open("w", encoding="utf-8") as handle:
                for item in ordered: handle.write(json.dumps(item, ensure_ascii=False) + "\n")
        return result

    def render_source(self, chunk_id: str, page_number: int) -> bytes:
        chunk = self.chunk_by_id.get(chunk_id)
        if not chunk: raise KeyError("Unknown chunk")
        if page_number not in chunk.pages: raise ValueError("Page does not belong to chunk")
        document = chunk.document
        if "!/" in document:
            archive_name, inner_name = document.split("!/", 1)
            archive_path = (self.data_dir / archive_name).resolve()
            self._require_inside(archive_path)
            with zipfile.ZipFile(archive_path) as archive: data = archive.read(inner_name)
            pdf = fitz.open(stream=data, filetype="pdf")
        else:
            pdf_path = (self.data_dir / document).resolve()
            self._require_inside(pdf_path)
            if pdf_path.suffix.lower() != ".pdf": raise ValueError("This source is not a PDF")
            pdf = fitz.open(pdf_path)
        try:
            page = pdf[page_number - 1]
            for region in chunk.regions:
                if region.page == page_number and region.coordinates:
                    page.draw_rect(fitz.Rect(region.coordinates), color=(1, 0.16, 0.1),
                                   fill=(1, 0.9, 0.2), fill_opacity=0.20, width=2)
            return page.get_pixmap(matrix=fitz.Matrix(1.5, 1.5), alpha=False).tobytes("png")
        finally:
            pdf.close()

    def _require_inside(self, path: Path) -> None:
        if path != self.data_dir and self.data_dir not in path.parents:
            raise PermissionError("Source path is outside the data directory")


def make_handler(app: ReviewApp, static_dir: Path):
    class Handler(BaseHTTPRequestHandler):
        def _json(self, value, status=HTTPStatus.OK):
            body = json.dumps(value, ensure_ascii=False).encode()
            self.send_response(status); self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)

        def _error(self, exc, status=HTTPStatus.BAD_REQUEST):
            self._json({"error": str(exc)}, status)

        def do_GET(self):
            parsed = urllib.parse.urlparse(self.path)
            params = urllib.parse.parse_qs(parsed.query)
            try:
                if parsed.path == "/api/data": return self._json(app.payload())
                if parsed.path == "/api/source-page":
                    body = app.render_source(params["chunk_id"][0], int(params["page"][0]))
                    self.send_response(HTTPStatus.OK); self.send_header("Content-Type", "image/png")
                    self.send_header("Cache-Control", "no-store"); self.send_header("Content-Length", str(len(body)))
                    self.end_headers(); self.wfile.write(body); return
                name = "index.html" if parsed.path == "/" else parsed.path.lstrip("/")
                path = (static_dir / name).resolve()
                if static_dir.resolve() not in path.parents: raise PermissionError("Invalid path")
                body = path.read_bytes()
                self.send_response(HTTPStatus.OK); self.send_header("Content-Type", mimetypes.guess_type(path)[0] or "application/octet-stream")
                self.send_header("Cache-Control", "no-cache")
                self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)
            except FileNotFoundError: self._error("Not found", HTTPStatus.NOT_FOUND)
            except Exception as exc: self._error(exc)

        def do_POST(self):
            if self.path != "/api/answer": return self._error("Not found", HTTPStatus.NOT_FOUND)
            try:
                length = int(self.headers.get("Content-Length", "0"))
                request = json.loads(self.rfile.read(length) or b"{}")
                self._json(app.answer(request["question_id"]))
            except KeyError as exc: self._error(exc, HTTPStatus.NOT_FOUND)
            except Exception as exc: self._error(exc, HTTPStatus.INTERNAL_SERVER_ERROR)

        def log_message(self, fmt, *args):
            print(f"[review-ui] {fmt % args}")
    return Handler


def main() -> None:
    parser = argparse.ArgumentParser(description="Local UI for reviewing document-intelligence answers.")
    parser.add_argument("--data", default="data/sample_project")
    parser.add_argument("--outline", default="doc/outline_v1.md")
    parser.add_argument("--output", default="output")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--top-k", type=int, default=8)
    parser.add_argument("--chunk-tokens", type=int, default=400)
    parser.add_argument("--chunk-overlap", type=int, default=50)
    parser.add_argument("--model")
    parser.add_argument("--no-verify", action="store_true")
    parser.add_argument("--open", action="store_true", help="Open the UI in the default browser.")
    args = parser.parse_args()
    app = ReviewApp(Path(args.data), Path(args.outline), Path(args.output),
                    args.top_k, args.model, not args.no_verify,
                    chunk_tokens=args.chunk_tokens,
                    chunk_overlap=args.chunk_overlap)
    server = ThreadingHTTPServer((args.host, args.port), make_handler(app, Path(__file__).with_name("review_ui")))
    url = f"http://{args.host}:{args.port}"
    print(f"Review UI: {url} ({len(app.questions)} questions, {len({c.document for c in app.chunks})} documents)")
    if args.open: webbrowser.open(url)
    try: server.serve_forever()
    except KeyboardInterrupt: print("\nReview UI stopped.")


if __name__ == "__main__": main()
