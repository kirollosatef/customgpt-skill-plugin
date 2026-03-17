# Skills Reference

## Skills Inventory

| # | Skill | Slash Command | Category | Destructive | API Calls |
|---|-------|--------------|----------|-------------|-----------|
| 1 | help | `/help` | Onboarding | No | None |
| 2 | create-agent | `/create-agent` | Setup | No | POST /projects, POST /sources (N files) |
| 3 | index-files | `/index-files` | Indexing | No | POST /projects (optional), POST /sources (N files) |
| 4 | refresh-agent | `/refresh-agent` | Indexing | Yes (wipes all) | GET /pages, DELETE /pages (N), POST /sources (N) |
| 5 | reindex-file | `/reindex-file` | Indexing | Yes (1 doc) | GET /pages, DELETE /pages/ID, POST /sources |
| 6 | query-agent | `/query-agent` | Querying | No | POST /conversations, POST /messages |
| 7 | check-status | `/check-status` | Monitoring | No | GET /projects/ID, GET /stats |
| 8 | list-pages | `/list-pages` | Monitoring | No | GET /pages (paginated) |
| 9 | check-page | `/check-page` | Monitoring | No | GET /pages (paginated search) |
| 10 | delete-page | `/delete-page` | Management | Yes (1 doc) | GET /pages (optional), DELETE /pages/ID |
| 11 | delete-agent | `/delete-agent` | Management | Yes (nuclear) | DELETE /projects/ID |

---

## Detailed Skill Descriptions

### 1. `/help` — Onboarding & Routing

**Purpose:** Show available skills, prerequisites, and guide users to the right skill.

**Allowed Tools:** `Read` only (no execution)

**Triggers:** "customgpt help", "rag help", "how do I use customgpt", "what customgpt skills are available", "get started with rag", "setup customgpt"

**Argument Hint:** `[topic: setup | index | query | manage]`

**What It Does:**
- Displays prerequisites (account, API key, curl)
- Shows quick-start sequence
- Lists all 11 skills organized by category
- Provides a decision tree for choosing the right skill
- Explains `.customgpt-meta.json` and async indexing
- Privacy statement about file uploads

**API Calls:** None

---

### 2. `/create-agent` — Create New Agent & Upload Folder

**Purpose:** Initialize a new CustomGPT.ai agent for a project and upload all eligible files.

**Allowed Tools:** `Bash`, `Read`

**Triggers:** "create agent", "new agent", "index this repo", "index this project", "build a rag", "set up rag"

**Argument Hint:** `[folder path — defaults to current directory]`

**Step-by-Step Flow:**
1. Resolve API key (via shared procedure)
2. Determine folder (user-provided, git root, or $PWD)
3. Check for existing `.customgpt-meta.json` — warn if already bound
4. `POST /api/v1/projects` — create agent (get `agent_id`)
5. Collect eligible files via `find` command
6. Upload each file via `POST /api/v1/projects/{id}/sources`
7. Write `.customgpt-meta.json` with binding info
8. Report summary and suggest `/check-status`

**Confirmation Required:** Only if overwriting existing meta file

**Notes:**
- Does NOT include image extensions in its find command
- Creates meta file only after successful agent creation

---

### 3. `/index-files` — Incremental File Upload

**Purpose:** Add specific files, a directory, or the current folder to an existing agent. Auto-creates agent if none exists.

**Allowed Tools:** `Bash`, `Read`

**Triggers:** "index", "index this file", "index this folder", "add to the index", "upload to the agent", "add files to rag"

**Argument Hint:** `[file, directory, or leave blank for current folder]`

**Step-by-Step Flow:**
1. Resolve API key
2. Walk up for `.customgpt-meta.json` — auto-create agent if missing
3. Resolve what to index (file, directory, or current folder)
4. Collect files via `find` command
5. **Vision check** — if images found, ask about AI Vision + compression
6. Upload each file (with vision params if applicable)
7. `touch` meta file (freshness reset)
8. Report summary

**Special Behaviors:**
- Auto-creates agent if no meta file found
- Supports AI Vision for images (opt-in per call)
- Allows files outside `indexed_folder`
- Most complex skill (217 lines)

---

### 4. `/refresh-agent` — Full Wipe & Re-Upload

**Purpose:** Delete all documents and re-upload everything from the indexed folder.

**Allowed Tools:** `Bash`, `Read`

**Triggers:** "refresh agent", "reindex", "full refresh", "resync", "rebuild the index", "wipe and reindex"

**Argument Hint:** `[optional: folder path — defaults to indexed_folder]`

**Step-by-Step Flow:**
1. Resolve API key
2. Read meta file (agent_id, indexed_folder)
3. Show count of changed files since last index (informational)
4. **Confirm with user** (yes/no — destructive)
5. Paginate all pages, collect all page IDs
6. Delete each page via `DELETE /pages/{pageId}`
7. Collect eligible files via `find`
8. Upload each file via `POST /sources`
9. `touch` meta file
10. Report summary

**Confirmation Required:** Yes (simple yes/no)

**Heavy API Usage:** Could make 2000+ API calls on large projects (1000 deletes + 1000 uploads)

---

### 5. `/reindex-file` — Single File Update

**Purpose:** Delete and re-upload a single changed file. Handles both uploaded files and URL documents.

**Allowed Tools:** `Bash`, `Read`

**Triggers:** "reindex file", "refresh file", "re-upload file", "update file in agent", "sync this file"

**Argument Hint:** `[filename or path to refresh]`

**Step-by-Step Flow:**
1. Resolve API key
2. Read meta file
3. Resolve target file (user-provided or prompted)
4. Paginate pages to find matching document (substring match)
5. **Branch based on document type:**
   - **Uploaded file** (`is_file: true`): Confirm → DELETE page → re-upload via POST /sources
   - **URL document** (`is_file: false`): POST /pages/{id}/reindex (re-crawl)
   - **Not found**: Upload as new document
6. `touch` meta file
7. Report and suggest `/check-page` to verify

**Key Design:** URL vs file branching is the most nuanced API interaction in the plugin

---

### 6. `/query-agent` — Semantic Search

**Purpose:** Ask a plain-language question and get an AI answer with source citations.

**Allowed Tools:** `Bash`, `Read`

**Triggers:** "query agent", "ask agent", "search the index", "search my codebase", "search my project", "find across my files"

**Argument Hint:** `[your question about the indexed project]`

**Step-by-Step Flow:**
1. Resolve API key
2. Read meta file
3. **Freshness warning** — find files newer than meta file, warn but continue
4. Get question (provided or prompted)
5. `POST /conversations` — create throwaway session
6. `POST /conversations/{sessionId}/messages` — send question
7. Parse response: `openai_response` (answer) + `citations[]` (sources)
8. Display formatted answer + sources table
9. Suggest reading cited files for full context

**Stateless:** Each invocation creates a fresh session (no multi-turn)

---

### 7. `/check-status` — Agent Health & Progress

**Purpose:** Show agent metadata, chat availability, and indexing statistics.

**Allowed Tools:** `Bash`, `Read`

**Triggers:** "check status", "agent status", "index status", "is the index ready", "indexing progress"

**Argument Hint:** `[optional: agent ID]`

**Step-by-Step Flow:**
1. Resolve API key
2. Read meta file
3. `GET /projects/{id}` — project metadata
4. `GET /projects/{id}/stats` — indexing statistics
5. Display two tables: metadata + stats
6. Interpret status (fully ready, in progress, empty, chat disabled)

**Read-Only:** No modifications, safe to call anytime

---

### 8. `/list-pages` — Document Inventory

**Purpose:** List all indexed documents with IDs, filenames, and crawl/index status.

**Allowed Tools:** `Bash`, `Read`

**Triggers:** "list pages", "list indexed files", "show pages", "what's indexed", "show knowledge base"

**Argument Hint:** `[optional: filter by status — ok | failed | queued]`

**Step-by-Step Flow:**
1. Resolve API key
2. Read meta file
3. Check for status filter (optional)
4. Paginate all pages (`?limit=100&order=asc`)
5. Display as table: ID | Type | Name | Crawl | Index
6. Flag failures and suggest remediation
7. Show summary counts

**Use Before:** `/delete-page` (to find page IDs), `/reindex-file` (to check current state)

---

### 9. `/check-page` — Single Document Lookup

**Purpose:** Check if a specific file or URL is indexed and show its status.

**Allowed Tools:** `Bash`, `Read`

**Triggers:** "check page", "find page", "was indexed", "is this file indexed", "check if crawled"

**Argument Hint:** `[filename or URL to look up]`

**Step-by-Step Flow:**
1. Resolve API key
2. Read meta file
3. Get search term (provided or prompted)
4. Paginate pages, substring match against filename/URL
5. **If found:** Show metadata table + status guidance
6. **If not found:** Suggest `/index-files` to add it
7. Early-exit after 500+ scans without match

---

### 10. `/delete-page` — Remove Single Document

**Purpose:** Permanently remove a document from the knowledge base by page ID or filename.

**Allowed Tools:** `Bash`, `Read`

**Triggers:** "delete page", "remove page", "remove from index", "delete from knowledge base"

**Argument Hint:** `[page ID — run /list-pages to find it]`

**Step-by-Step Flow:**
1. Resolve API key
2. Read meta file
3. Resolve page ID (numeric ID or search by filename)
4. **Confirm deletion** (yes/no with details)
5. `DELETE /pages/{pageId}`
6. Report success and suggest `/index-files` to restore

**HTTP 404 treated as success** (idempotent delete)

---

### 11. `/delete-agent` — Nuclear Option

**Purpose:** Permanently delete the entire agent, all documents, conversations, and local meta file.

**Allowed Tools:** `Bash`, `Read`

**Triggers:** "delete agent", "remove agent", "destroy agent", "teardown agent"

**Argument Hint:** `[optional: agent ID]`

**Step-by-Step Flow:**
1. Resolve API key
2. Read meta file
3. **Typed-phrase confirmation:** User must type `"delete {agent_name}"` exactly
4. `DELETE /projects/{id}`
5. `rm .customgpt-meta.json` (only after API success)
6. Suggest `/create-agent` to start fresh

**Safety:** Meta file only deleted after confirmed API deletion. HTTP 404 asks user about local cleanup.

---

## Skill Relationship Map

```
                    /help (entry point, routing)
                       |
          +------------+------------+
          |            |            |
     /create-agent  /index-files  /query-agent
          |            |            |
          +------+-----+       /check-status
                 |                  |
          /refresh-agent      /list-pages
                 |                  |
          /reindex-file       /check-page
                                    |
                              /delete-page
                                    |
                              /delete-agent
```

## Trigger Phrase Coverage

**Total unique triggers across all skills:** 142

**Most triggers:** `/index-files` (26 triggers) — catches the widest variety of phrasings
**Fewest triggers:** `/delete-agent` (9 triggers) — intentionally narrow to prevent accidental invocation
