# Project Overview

## What This Is

**customgpt-ai-rag** is a Claude Code plugin that gives Claude Code persistent semantic search over any project — even 10,000+ files — using CustomGPT.ai's RAG (Retrieval-Augmented Generation) engine.

## The Problem It Solves

Claude Code reads files one at a time. For large codebases, this means:
- Context window overflow when trying to understand the full project
- Slow, manual file-by-file exploration
- No way to search across thousands of files semantically
- Re-reading the same files every conversation

**This plugin eliminates all of that.** It indexes an entire project into a CustomGPT.ai knowledge base, then lets Claude ask plain-language questions and get answers with source citations — instantly, across every file, without filling the context window.

## How It Works (High Level)

```
Your Project Files (10,000+)
        |
        | /create-agent (one-time upload)
        v
CustomGPT.ai RAG Engine
  - Chunks documents
  - Creates embeddings
  - Builds vector index
        |
        | /query-agent "how does auth work?"
        v
AI Answer + Source Citations
  "Authentication is handled in src/auth/middleware.ts..."
  Sources: [1] src/auth/middleware.ts [2] src/config/auth.yaml
```

## Key Characteristics

| Property | Value |
|----------|-------|
| **Plugin ID** | `customgpt-ai-rag` |
| **Version** | 2.0.0 |
| **Author** | CustomGPT.ai |
| **License** | MIT |
| **Repository** | https://github.com/adorosario/customgpt-skill-plugin |
| **Category** | Development |
| **Dependencies** | `curl` only (no Node.js, no Python, no build step) |
| **Runtime** | Claude Code reads Markdown instructions and executes `curl` commands |
| **API** | CustomGPT.ai REST API (`https://app.customgpt.ai/api/v1/`) |

## What Makes This Unique

1. **Zero dependencies** — Only `curl`, which is pre-installed on macOS, Linux, and Windows 10+
2. **Skills are Markdown files** — Claude is the runtime; it reads instructions and executes them
3. **No build step** — No compilation, no transpilation, no package manager
4. **Persistent across conversations** — Index once, query forever (until files change)
5. **60+ file types supported** — Code, docs, configs, data, images (with AI Vision)
6. **Natural language triggers** — Say "search my codebase" and the right skill activates

## Target Users

- Developers working on large codebases who use Claude Code
- Teams that need semantic search across thousands of files
- Anyone who wants to ask questions about their project without manually reading files

## Prerequisites

1. **CustomGPT.ai account** — https://app.customgpt.ai
2. **API key** — https://app.customgpt.ai/profile#api-keys
3. **Claude Code** — https://claude.ai/code
4. **`curl`** — Pre-installed on macOS, Linux, Windows 10+

## Installation

```bash
/plugin marketplace add https://github.com/adorosario/customgpt-skill-plugin
/plugin install customgpt-ai-rag
/reload-plugins
```

## Quick Start

```
/create-agent          # Index your project
/check-status          # Wait until indexing completes
/query-agent how does authentication work?  # Search!
```
