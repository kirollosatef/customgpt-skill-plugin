# User Journeys

## Journey 1: First-Time Setup (Zero to Working RAG)

```
User has: CustomGPT.ai account, API key, Claude Code, a large project
User wants: Semantic search across their entire codebase
```

### Steps:

1. **Install plugin**
   ```
   /plugin marketplace add https://github.com/adorosario/customgpt-skill-plugin
   /plugin install customgpt-ai-rag
   /reload-plugins
   ```

2. **Index the project**
   ```
   /create-agent
   ```
   - Claude resolves API key (prompts if first time → saves to `~/.claude/customgpt-config.json`)
   - Determines folder (git root or current directory)
   - Creates agent on CustomGPT.ai
   - Collects all eligible files (60+ extensions)
   - Uploads each file (progress displayed)
   - Creates `.customgpt-meta.json` in project root

3. **Wait for indexing**
   ```
   /check-status
   ```
   - Shows: pages_found, pages_crawled, pages_indexed
   - Repeat until `pages_indexed == pages_found`
   - Typical time: seconds to minutes depending on project size

4. **Start querying**
   ```
   /query-agent how does authentication work?
   ```
   - Returns AI answer with source file citations
   - Suggests reading specific files for full context

### Time: ~5 minutes for a typical project

---

## Journey 2: Daily Development (Keeping Index Current)

```
User has: Working agent from Journey 1
User wants: Index reflects their latest code changes
```

### Scenario A: One File Changed
```
/reindex-file src/auth/middleware.ts
```
- Finds the document in the knowledge base
- Deletes old version
- Uploads new version
- Done in seconds

### Scenario B: Several Files Changed
```
/index-files src/
```
- Scans `src/` directory
- Uploads all eligible files (additive — doesn't delete old versions)
- `touch` meta file to reset freshness

### Scenario C: Major Refactor
```
/refresh-agent
```
- Confirms with user (destructive operation)
- Deletes all documents
- Re-uploads everything
- Full clean slate

### Decision Tree:
```
How many files changed?
├── 1 file → /reindex-file <path>
├── A few files/directory → /index-files <path>
└── Everything / major refactor → /refresh-agent
```

---

## Journey 3: Knowledge Base Management

```
User has: Working agent with many indexed documents
User wants: Understand and manage what's in the knowledge base
```

### Browse everything:
```
/list-pages
```
Returns: ID | Type | Name | Crawl Status | Index Status

### Check specific file:
```
/check-page middleware.ts
```
Returns: Page ID, type, crawl status, index status, diagnostic guidance

### Remove a document:
```
/delete-page 12345
```
Confirms, then deletes the specific document

### Check overall health:
```
/check-status
```
Returns: Agent metadata + indexing statistics with interpretation

---

## Journey 4: Troubleshooting Failed Indexing

```
User has: Some documents showing "failed" status
User wants: All documents successfully indexed
```

### Steps:

1. **Find failed documents**
   ```
   /list-pages failed
   ```
   Shows only documents with failed status

2. **Retry specific file**
   ```
   /reindex-file path/to/failed-file.py
   ```
   Deletes and re-uploads

3. **If many failures**
   ```
   /refresh-agent
   ```
   Nuclear option — start clean

4. **Verify fix**
   ```
   /check-page path/to/failed-file.py
   ```
   Confirms status is now "ok"

---

## Journey 5: Adding Images with AI Vision

```
User has: Working agent
User wants: Index screenshots, diagrams, or scanned documents with AI processing
```

### Steps:

1. **Index with images**
   ```
   /index-files docs/screenshots/
   ```

2. **When images are detected, Claude asks:**
   > "Found 5 image files (.jpg, .png). Enable AI Vision processing? (yes/no)"

3. **If yes:**
   > "Compress images before processing? (yes/no)"

4. **Uploads with vision parameters:**
   - `is_vision_enabled=true`
   - `ocr_mode=2` (AI Vision mode)
   - `is_vision_compress_image=true/false`

---

## Journey 6: Starting Fresh (Teardown & Recreate)

```
User has: Existing agent they want to completely replace
User wants: Clean slate with a new/different project
```

### Steps:

1. **Delete existing agent**
   ```
   /delete-agent
   ```
   - Shows warning: "This action is permanent and cannot be undone"
   - Requires typing `"delete my-project"` exactly
   - Deletes remote agent + local `.customgpt-meta.json`

2. **Create new agent**
   ```
   /create-agent /path/to/new/project
   ```
   - Fresh start with new project folder

---

## Journey 7: Freshness-Aware Querying

```
User has: Working agent, but some files have been modified since last index
User wants: Query results, but be warned about stale data
```

### What Happens Automatically:

```
/query-agent where are database migrations?
```

Claude responds:
> "Note: 3 file(s) have changed since last index update. Results may not reflect latest changes. Run `/refresh-agent` to re-sync, or continue with current index."

Then shows the query results anyway (non-blocking warning).

### User can choose to:
- Continue with potentially stale results (often fine)
- Run `/reindex-file` for specific changed files
- Run `/refresh-agent` for full re-sync

---

## Journey 8: Multi-Project Setup

```
User has: Multiple projects, each needs its own RAG agent
User wants: Independent search across different codebases
```

### How It Works:
Each project gets its own `.customgpt-meta.json` in its root:

```
/home/user/project-a/.customgpt-meta.json  →  agent_id: 111
/home/user/project-b/.customgpt-meta.json  →  agent_id: 222
```

Walk-up discovery means:
- `cd /home/user/project-a/src && /query-agent` → queries agent 111
- `cd /home/user/project-b/tests && /query-agent` → queries agent 222

No configuration needed — just run `/create-agent` in each project root.
