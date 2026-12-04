# Local textbook tutor

A small tutoring bot that answers from textbook PDFs only, runs entirely on your machine through [Ollama](https://ollama.com), and keeps each school's books in a separate index. It is a small prototype of three ideas I wanted to try together, not a finished product:

1. **Per-tenant isolation by construction.** Each school has its own `index.json`. Retrieval only opens that school's file, so there is no shared index with a filter that could be forgotten.
2. **Socratic prompting.** The system prompt tells the model to give one hint from the retrieved excerpt, cite `[Book p.N]`, and ask one guiding question instead of handing over the answer. If the excerpts don't cover the question it says so.
3. **Vision only when needed.** If a student uploads an image (a graph, a diagram), a vision model describes it once, and the cheaper text model does the rest with that description. Text-only questions never touch the vision model.

## Run

Needs Python 3, `pdftotext` (poppler), and Ollama with two models pulled:

```bash
ollama pull qwen3.5:4b     # text
ollama pull qwen3.5:9b     # vision, only used when an image is attached

python3 app.py ingest      # PDFs -> schools/<school>/index.json
python3 app.py             # http://localhost:8000
```

Two sample schools with a one-chapter physics book and a one-chapter biology book are included (`schools/`), plus `student_graph.png` to try the image path. `make_samples.py` regenerates them (needs Pillow and macOS `cupsfilter`). Override models with the `TEXT_MODEL` and `VISION_MODEL` environment variables.

## How it's built

Python standard library HTTP server, no framework. PDFs are split into chunks keyed by chapter and section heading, and retrieval is a hand-written BM25 over that one school's chunks (`search()` in `app.py`).

## Limits

- The sample books are short chapters I wrote, so retrieval quality on real textbooks is untested. BM25 alone will miss paraphrased questions; embeddings would be the next step (see my hybrid search benchmark).
- I have not measured answer quality, latency or cost; no eval set.
- No auth, no student accounts, no persistence of conversations.
