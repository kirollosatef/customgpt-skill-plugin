# Design Patterns

## Pattern 1: API Key Resolution (Three-Tier Cascade)

**Location:** `skills/_shared/api-key.md`

**Used by:** All 10 active skills (everything except `/help`)

**Resolution Order:**
1. **Environment variable:** `echo "$CUSTOMGPT_API_KEY"` — if non-empty, use it
2. **`.env` file walk-up:** Starting from `$PWD`, check each parent directory for `.env` containing `CUSTOMGPT_API_KEY=`. Stop at first match. Extract via `grep + cut`.
3. **Config file:** Read `~/.claude/customgpt-config.json`, extract `apiKey` field

**Fallback:** If none found, prompt user to visit https://app.customgpt.ai/profile#api-keys and save to `~/.claude/customgpt-config.json`

**Error Recovery:** If any API call returns HTTP 401, immediately stop and instruct user to update the key.

**Why This Pattern:**
- Env vars for CI/CD and ephemeral environments
- `.env` for project-local development
- Config file for persistent personal use
- Walk-up `.env` search matches how dotenv tools work

---

## Pattern 2: Agent Binding (Walk-Up Meta File)

**File:** `.customgpt-meta.json`

**Structure:**
```json
{
  "agent_id": 12345,
  "agent_name": "my-project",
  "indexed_folder": "/absolute/path/to/project",
  "created_at": "2025-01-01T00:00:00Z"
}
```

**Discovery:** Walk up from `$PWD` toward `/`, checking each directory for `.customgpt-meta.json`. First match wins.

**Lifecycle:**
- **Created by:** `create-agent` (Step 6), `index-files` (Step 2, auto-create)
- **Read by:** All skills that need `agent_id`
- **Touched by:** `index-files`, `refresh-agent`, `reindex-file` (freshness reset)
- **Deleted by:** `delete-agent` (only after API success)

**Why Walk-Up:**
- Works from any subdirectory (e.g., `cd src/auth && /query-agent`)
- Mirrors how `.git/`, `.editorconfig`, `package.json` discovery works
- One project = one agent = one meta file

**Why Gitignored:**
- `indexed_folder` contains absolute, machine-local paths
- `agent_id` is tied to a specific CustomGPT.ai account
- Each developer/machine needs its own binding

---

## Pattern 3: File Eligibility (Canonical Find Command)

**Used by:** `create-agent`, `index-files`, `refresh-agent`, `reindex-file`

**The `find` Command Structure:**
```bash
find "$FOLDER" -type f \
  -not -path "*/.git/*" \
  -not -path "*/node_modules/*" \
  -not -path "*/__pycache__/*" \
  -not -path "*/.next/*" \
  -not -path "*/dist/*" \
  -not -path "*/build/*" \
  -not -path "*/.cache/*" \
  -not -path "*/vendor/*" \
  -not -path "*/coverage/*" \
  -not -path "*/.venv/*" \
  -not -path "*/venv/*" \
  -not -path "*/target/*" \
  -not -path "*/.turbo/*" \
  -not -path "*/.parcel-cache/*" \
  -not -name ".env" \
  -not -name ".env.*" \
  \( -name "*.js" -o -name "*.ts" ... \)
```

**Exclusion Categories:**
| Category | Directories |
|----------|------------|
| Version control | `.git` |
| Dependencies | `node_modules`, `vendor`, `.venv`, `venv` |
| Build output | `dist`, `build`, `target` |
| Caches | `.cache`, `.next`, `.turbo`, `.parcel-cache`, `__pycache__`, `coverage` |
| Secrets | `.env`, `.env.*` |

**Supported Extensions (by category):**
| Category | Extensions |
|----------|-----------|
| Code (28) | `.js`, `.ts`, `.tsx`, `.jsx`, `.mjs`, `.cjs`, `.py`, `.go`, `.rb`, `.java`, `.cs`, `.cpp`, `.c`, `.h`, `.hpp`, `.rs`, `.swift`, `.kt`, `.php`, `.scala`, `.lua`, `.r`, `.R`, `.sh`, `.bash`, `.zsh`, `.fish`, `.ps1` |
| Web (8) | `.html`, `.htm`, `.css`, `.scss`, `.sass`, `.less`, `.svelte`, `.vue` |
| Query/Schema (3) | `.sql`, `.graphql`, `.proto` |
| Config (10) | `.json`, `.jsonc`, `.yaml`, `.yml`, `.toml`, `.xml`, `.ini`, `.cfg`, `.conf`, `.env.example` |
| Docs (12) | `.md`, `.mdx`, `.rst`, `.txt`, `.csv`, `.tsv`, `.pdf`, `.docx`, `.doc`, `.odt`, `.pptx`, `.xlsx` |
| Images (4) | `.jpg`, `.jpeg`, `.png`, `.webp` |

**Design Rule:** All upload skills must use the same find command. Extensions and exclusions must stay in sync.

---

## Pattern 4: Freshness Tracking (Meta File Mtime)

**Mechanism:** The `.customgpt-meta.json` file's modification time (mtime) serves as a freshness sentinel.

**Update (after any upload):**
```bash
touch "${META_FILE_PATH}"
```

**Check (before queries):**
```bash
find "$indexed_folder" -newer "${META_FILE_PATH}" -type f \
  -not -path "*/.git/*" -not -path "*/node_modules/*"
```

**Behavior:**
- If files are newer than meta file → warn user, but continue (non-blocking)
- `query-agent` runs this check automatically
- `refresh-agent` shows the count informally before confirming

**Why Mtime:**
- No external state store needed
- No hash manifests to maintain
- Filesystem does the tracking for free
- Zero additional files or complexity

**Known Limitation:** The freshness check only excludes `.git/` and `node_modules/`, not the other 11 excluded directories. Changes in `dist/`, `build/`, etc. generate false stale warnings.

---

## Pattern 5: Client-Side Pagination (Prose Iteration)

**API Pattern:**
```
GET /api/v1/projects/{id}/pages?page={n}&limit=100&order=asc
```

**Response Key Fields:**
- `data.pages.data[]` — array of items on this page
- `data.pages.last_page` — total number of pages
- `data.pages.total` — total count across all pages

**How Claude Iterates:**
1. Fetch page 1
2. Read `last_page` from response
3. If `last_page > 1`, fetch pages 2 through `last_page`
4. Aggregate results in context window

**Design Rule:** No shell loops. Claude iterates in prose. "Fetch page 2..." as a natural instruction.

**Why No Shell Loops:**
- Reliability: Claude's reasoning handles errors better than bash loops
- Simplicity: No loop variables, no exit conditions in shell
- Flexibility: Claude can stop early (e.g., `check-page` stops on first match)
- Observability: Each curl call is visible in the conversation

---

## Pattern 6: Destructive Operation Safety Gates

**Three tiers of confirmation, escalating with severity:**

| Tier | Confirmation | Used By |
|------|-------------|---------|
| **Low** | Simple yes/no | `delete-page`, `reindex-file` (delete step) |
| **Medium** | Yes/no with explicit count | `refresh-agent` ("will delete ALL {N} documents") |
| **High** | Typed confirmation phrase | `delete-agent` ("type 'delete {agent_name}'") |

**Post-Destruction Safety:**
- `delete-agent` only removes local `.customgpt-meta.json` after API confirms deletion
- HTTP 404 on delete is treated as success (idempotent)
- Other HTTP errors stop the operation (don't remove local state)

---

## Pattern 7: Relative Path Preservation

**Upload curl:**
```bash
curl --form "file=@${ABSOLUTE_PATH};filename=${REL_PATH}" ...
```

Where `REL_PATH = path relative to indexed_folder`.

**Result:** Documents in CustomGPT.ai are named with project-relative paths (e.g., `src/auth/middleware.ts`), not absolute machine paths.

**Benefits:**
- Meaningful names in query citations
- Cross-machine portability
- User-friendly display in `/list-pages`

---

## Pattern 8: Auto-Create Agent Fallback

**Only in:** `index-files`

**Behavior:** If no `.customgpt-meta.json` found during walk-up, automatically create a new agent using git root or `$PWD` as project folder. No confirmation needed.

**Why:** Users often say "index this file" before running `/create-agent`. The auto-create provides a seamless onboarding path.

**Other skills:** Require an existing agent — stop and suggest `/create-agent`.

---

## Pattern 9: URL vs File Document Branching

**Only in:** `reindex-file`

**Logic:**
```
if is_file == true:
    DELETE /pages/{id}  →  POST /sources (re-upload)
else:
    POST /pages/{id}/reindex  (re-crawl URL)
```

**Why:** The CustomGPT.ai API's `/reindex` endpoint only works for URL-based documents. Uploaded files must be deleted and re-uploaded.

---

## Pattern 10: Shared Module Reference

**Only shared module:** `skills/_shared/api-key.md`

**How Skills Reference It:** Each SKILL.md contains a prose instruction like:
> "Follow the API key lookup procedure in `skills/_shared/api-key.md`."

Claude reads that file inline during skill execution.

**Design Rule:** Never copy-paste the API key procedure. Always reference the shared file.
