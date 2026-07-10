# DevSearch AI

DevSearch AI is a powerful, privacy-first developer productivity tool that acts like a highly intelligent, local search engine for your codebase. 

Imagine you’ve just joined a massive, complex project, or you're returning to an old project after months away. Finding where specific logic lives or understanding how different parts of the code connect can take hours of manual digging. DevSearch AI solves this by indexing your code and giving you instantaneous ways to query it—all while keeping 100% of your code locally on your machine.

## How it Works & Key Features

### 1. Hybrid Search (The Core Engine)
When you type a search query, DevSearch doesn't just do a simple "Ctrl+F" text match. It uses a **Hybrid Search** approach:
* **Exact/Text Match:** It uses SQLite FTS5 (Full-Text Search) to instantly find exact string matches, regex patterns, or filenames.
* **Semantic Search:** It uses local embeddings (via HuggingFace and ChromaDB) to understand the *meaning* of your query. This means if you search for "user login logic", it will find code related to authentication even if the exact words "user login" aren't written in the code.

### 2. Smart Code Understanding (AST Parsing)
DevSearch doesn't treat your code as just raw text. It uses a tool called `tree-sitter` to parse the Abstract Syntax Tree (AST) of your Python, JavaScript, or TypeScript files. This allows the engine to understand the actual structure of your code, so it knows what a "class" is, what a "function" is, and where docstrings live. This enables advanced filters like: *"Show me only the functions related to authentication."*

### 3. Talk to your Codebase (RAG / Q&A)
Instead of just searching, you can actually *ask* your codebase questions. By hooking up to a local LLM (like Llama 3 running via Ollama), you can run a command like:
`devsearch ask "How does the database connection retry mechanism work?"`
DevSearch finds the most relevant code snippets in your project, hands them to the local AI, and generates a human-readable answer grounded purely in your actual code. It even cites the exact files it used to generate the answer.

### 4. Built-in Code Explainer
If you stumble upon a complex file and just want a quick summary, you can run `devsearch explain src/auth.py`. It uses the local LLM to read the file and spit out a concise summary of its purpose, the key classes/functions inside it, and any side effects.

### 5. Image & Diagram Searching (OCR)
Codebases aren't just code—they have architecture diagrams, UI mockups, and screenshots. DevSearch uses EasyOCR and PyTesseract to extract text from images in your repository. If a UI mockup has the word "Checkout Button" in the image itself, DevSearch will index it so you can search for it later!

### 6. Built for Speed and Extensibility
* **Incremental Indexing:** It only re-indexes files that have changed since the last run, so keeping the index up to date takes milliseconds.
* **File Watcher:** You can run `devsearch watch` in the background, and it will silently index files the moment you hit "save" in your editor.
* **REST API:** It includes a `devsearch serve` command that spins up a local FastAPI server, meaning this engine can easily be hooked up to VS Code extensions or custom web dashboards in the future.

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
