promptx.html: the complete PromptX web app (supports Claude's hosted shareable page via `window.claude` and local execution via `server.py`).
server.py: zero-dependency Python local web server and LLM proxy supporting Gemini, Anthropic Claude, OpenAI-compatible APIs, Ollama, and an offline Demo mode.

To run locally:
```bash
python3 code/server.py
```
Then open `http://127.0.0.1:8080/promptx.html` and choose a model provider (enter an API key in the UI or set `GEMINI_API_KEY`, `ANTHROPIC_API_KEY`, or `OPENAI_API_KEY` in your environment, use local Ollama, or select Demo mode).
