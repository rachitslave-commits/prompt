#!/usr/bin/env python3
"""Zero-dependency local web server and LLM proxy for PromptX."""

from __future__ import annotations

import argparse
import http.server
import io
import json
import os
import socketserver
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

CODE_DIR = Path(__file__).resolve().parent
REPO_DIR = CODE_DIR.parent

DEFAULT_MODELS = {
    "gemini": "gemini-2.5-flash",
    "anthropic": "claude-sonnet-4-20250514",
    "openai": "gpt-4o-mini",
    "ollama": "llama3.2",
}


def env_key_status() -> dict[str, bool]:
    """Return boolean availability of server-side API keys without exposing values."""
    return {
        "gemini": bool(os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")),
        "anthropic": bool(os.environ.get("ANTHROPIC_API_KEY")),
        "openai": bool(os.environ.get("OPENAI_API_KEY")),
    }


def detect_ollama() -> list[str]:
    """Return locally installed Ollama model names if Ollama is running, else []."""
    try:
        with urllib.request.urlopen("http://127.0.0.1:11434/api/tags", timeout=0.4) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        return [m.get("name", "") for m in (data.get("models") or []) if m.get("name")]
    except Exception:
        return []


def resolve_api_key(provider: str, provided: str) -> str:
    """Resolve an API key from request input or environment variables."""
    if provided:
        return provided
    if provider == "gemini":
        return os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY") or ""
    if provider == "anthropic":
        return os.environ.get("ANTHROPIC_API_KEY") or ""
    if provider == "openai":
        return os.environ.get("OPENAI_API_KEY") or ""
    return ""


def post_json(url: str, payload: dict, headers: dict[str, str], timeout: int = 90) -> dict:
    """Send a JSON POST request and decode the JSON response."""
    data = json.dumps(payload).encode("utf-8")
    req_headers = {"Content-Type": "application/json", **headers}
    req = urllib.request.Request(url, data=data, headers=req_headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        message = body
        try:
            err_json = json.loads(body)
            err_obj = err_json.get("error")
            if isinstance(err_obj, dict):
                message = err_obj.get("message") or body
            elif isinstance(err_obj, str):
                message = err_obj
        except json.JSONDecodeError:
            pass
        raise RuntimeError(f"Upstream HTTP {exc.code}: {message}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Connection failed: {exc.reason}") from exc


def call_provider(body: dict) -> str:
    """Dispatch a prompt to the requested LLM provider and return response text."""
    provider = str(body.get("provider") or "").strip().lower()
    prompt = str(body.get("prompt") or "")
    model = str(body.get("model") or DEFAULT_MODELS.get(provider, "")).strip()
    base_url = str(body.get("baseUrl") or "").strip().rstrip("/")
    api_key = resolve_api_key(provider, str(body.get("apiKey") or "").strip())

    if not prompt:
        raise ValueError("Missing prompt.")
    if provider not in DEFAULT_MODELS:
        raise ValueError(f"Unsupported provider: {provider}")
    if provider != "ollama" and not api_key:
        raise ValueError(f"No API key provided for {provider}.")

    if provider == "gemini":
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        res = post_json(
            url,
            {"contents": [{"parts": [{"text": prompt}]}]},
            {"x-goog-api-key": api_key},
        )
        candidates = res.get("candidates") or []
        parts = (candidates[0].get("content") or {}).get("parts") or [] if candidates else []
        text = "".join(p.get("text", "") for p in parts).strip()
        if not text:
            raise RuntimeError("Gemini returned an empty response.")
        return text

    if provider == "anthropic":
        res = post_json(
            "https://api.anthropic.com/v1/messages",
            {
                "model": model,
                "max_tokens": 1024,
                "messages": [{"role": "user", "content": prompt}],
            },
            {"x-api-key": api_key, "anthropic-version": "2023-06-01"},
        )
        blocks = res.get("content") or []
        text = "".join(b.get("text", "") for b in blocks if b.get("type") == "text").strip()
        if not text:
            raise RuntimeError("Anthropic returned an empty response.")
        return text

    if provider == "openai":
        endpoint = f"{base_url or 'https://api.openai.com/v1'}/chat/completions"
        res = post_json(
            endpoint,
            {
                "model": model,
                "messages": [{"role": "user", "content": prompt}],
            },
            {"Authorization": f"Bearer {api_key}"},
        )
        choices = res.get("choices") or []
        text = ((choices[0].get("message") or {}).get("content") or "").strip() if choices else ""
        if not text:
            raise RuntimeError("OpenAI-compatible endpoint returned an empty response.")
        return text

    # provider == "ollama"
    endpoint = f"{base_url or 'http://127.0.0.1:11434'}/api/chat"
    res = post_json(
        endpoint,
        {
            "model": model,
            "stream": False,
            "messages": [{"role": "user", "content": prompt}],
        },
        {},
    )
    text = ((res.get("message") or {}).get("content") or "").strip()
    if not text:
        raise RuntimeError("Ollama returned an empty response.")
    return text


class PromptXHandler(http.server.SimpleHTTPRequestHandler):
    """Serve PromptX static files and handle /api/health and /api/ask."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(CODE_DIR), **kwargs)

    def send_json(self, status: int, payload: dict) -> None:
        raw = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self) -> None:
        if self.path == "/":
            self.path = "/promptx.html"
            super().do_GET()
            return
        if self.path in ("/PromptX_Repo_final.zip", "/download"):
            buf = io.BytesIO()
            with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
                for path in sorted(REPO_DIR.rglob("*")):
                    if path.is_dir():
                        continue
                    rel = path.relative_to(REPO_DIR)
                    if any(part.startswith(".") or part == "__pycache__" for part in rel.parts) or path.suffix == ".pyc":
                        continue
                    zf.write(path, Path("PromptX_Repo") / rel)
            raw = buf.getvalue()
            self.send_response(200)
            self.send_header("Content-Type", "application/zip")
            self.send_header("Content-Disposition", 'attachment; filename="PromptX_Repo_final.zip"')
            self.send_header("Content-Length", str(len(raw)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(raw)
            return
        if self.path == "/api/health":
            models = detect_ollama()
            self.send_json(200, {
                "ok": True,
                "envKeys": env_key_status(),
                "ollama": bool(models) or False,
                "ollamaModels": models,
            })
            return
        super().do_GET()

    def do_POST(self) -> None:
        if self.path != "/api/ask":
            self.send_json(404, {"error": "Not found"})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length).decode("utf-8")
            body = json.loads(raw) if raw else {}
            text = call_provider(body)
            self.send_json(200, {"text": text})
        except ValueError as exc:
            self.send_json(400, {"error": str(exc)})
        except Exception as exc:
            self.send_json(502, {"error": str(exc)})


class ReusableTCPServer(socketserver.ThreadingMixIn, http.server.HTTPServer):
    allow_reuse_address = True
    daemon_threads = True


def main() -> None:
    parser = argparse.ArgumentParser(description="Run PromptX local server")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=int(os.environ.get("PORT", "8080")))
    args = parser.parse_args()

    server = ReusableTCPServer((args.host, args.port), PromptXHandler)
    print(f"PromptX running at http://{args.host}:{args.port}/promptx.html", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
