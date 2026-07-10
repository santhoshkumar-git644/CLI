# Usage Guide

DevSearch AI provides a suite of CLI tools to index and search your local codebase. It operates primarily through the `devsearch` command.

## Global Options

- `--help`: View help for any command.
- `--install-completion`: Install shell completion for bash/zsh/fish/powershell.

## Core Commands

### 1. Indexing

Before you can search or ask questions, you must build an index of your project. DevSearch uses incremental indexing, meaning you can safely run the build command repeatedly and it will only process new or modified files.

**Build an index:**
```bash
devsearch index build .
```
You can also specify specific directories:
```bash
devsearch index build ./src ./docs
```

**View index statistics:**
```bash
devsearch index stats
```

**Clear the index completely:**
```bash
devsearch index clear
```

### 2. Searching

DevSearch executes a hybrid search. It checks exact text matches using SQLite FTS5, and semantic meaning using ChromaDB embeddings. It also integrates OCR to search text visible within image files.

**Basic Search:**
```bash
devsearch search "Authentication routing"
```

### 3. Q&A (Retrieval-Augmented Generation)

The `ask` command allows you to ask conversational questions about your codebase. DevSearch pulls the most relevant files/snippets from the index and feeds them into a local LLM to generate an answer.

**Ask a question:**
```bash
devsearch ask "How does the user authentication flow work?"
```

**Important:** To use the `ask` command, you must configure the AI Provider (see Configuration below) to point to Ollama. The default provider (`local`) currently acts as a safety guardrail and does not natively support generative Q&A out of the box.

### 4. Code Explanation

The `explain` command uses the local LLM to concisely explain the functionality of a specific file.

**Explain a file:**
```bash
devsearch explain src/auth.py
```
*(Requires Ollama to be configured as the AI Provider)*

### 4. Configuration

You can manage your DevSearch configuration directly from the CLI or by manually editing `~/.devsearch/config.toml`.

**View the current configuration:**
```bash
devsearch config show
```

**Set a configuration value:**
```bash
# Enable Ollama for Q&A Generation
devsearch config set ai_provider "ollama"
```

## Advanced Features (Roadmap / Phase 4 & 5)
- `devsearch serve`: Starts a local REST API for integrating DevSearch with editors and IDE plugins.
- `devsearch watch`: Runs a continuous background watcher that automatically indexes file changes upon saving.
