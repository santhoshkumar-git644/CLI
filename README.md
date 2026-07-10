# DevSearch AI

DevSearch AI is an intelligent, privacy-first, local search and Q&A engine for your codebase. It enables lightning-fast semantic and exact text search, Retrieval-Augmented Generation (RAG) for codebase Q&A, and even extracts text from images (mockups/diagrams) using built-in OCR.

Everything runs entirely locally on your machine—your code never leaves your computer.

## Key Features
- **Local AI & Semantic Search**: Powered by local embeddings (HuggingFace/ChromaDB) and Ollama for code-grounded Q&A.
- **Lightning-Fast Exact Search**: Uses SQLite FTS5 for instant string matching.
- **Smart Code Parsing**: AST parsing for Python, TypeScript, JavaScript, and more to index classes and functions with context.
- **Image OCR**: Automatically scans UI mockups and diagrams (`.png`, `.jpg`, etc.) using EasyOCR (or Tesseract) so you can search for text contained inside your project's images.
- **Incremental Indexing**: Only re-indexes files that have changed, making updates nearly instantaneous.
- **Privacy First**: Fully offline architecture. No cloud API keys required (unless explicitly configured).

## Prerequisites
- Python 3.11+
- [Ollama](https://ollama.com/) (Required for the `devsearch ask` Q&A feature)
- Required PyTorch binaries (automatically downloaded during first run for OCR and Embeddings)

## Installation

1. **Clone the repository:**
   ```bash
   git clone <repository_url>
   cd devsearch
   ```

2. **Create and activate a virtual environment:**
   ```bash
   python -m venv .venv
   # Windows:
   .\.venv\Scripts\activate
   # macOS/Linux:
   source .venv/bin/activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -e .
   ```

## Quickstart

Build an index for your current project:
```bash
devsearch index build .
```

Search your codebase (matches both exact text and semantic meaning):
```bash
devsearch search "Authentication middleware"
```

Ask a question about your code:
```bash
devsearch ask "How is login handled in this project?"
```

Explain a specific file:
```bash
devsearch explain src/auth.py
```

*(Note: You must have Ollama running locally and the configuration set to `ai_provider = 'ollama'` for Q&A and explanation features to work).*

## Documentation
For detailed commands and configuration, please see [Usage.md](Usage.md).
