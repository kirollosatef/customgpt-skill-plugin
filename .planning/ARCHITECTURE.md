# Architecture

## System Architecture Diagram

```
+---------------------------------------------------------+
|                    USER (Developer)                      |
|  Types: "/query-agent where is auth?" or natural lang   |
+---------------------------------------------------------+
                          |
                          v
+---------------------------------------------------------+
|              CLAUDE CODE PLUGIN SYSTEM                   |
|                                                         |
|  1. Reads .claude-plugin/plugin.json                    |
|  2. Discovers skills/ directory                         |
|  3. Reads YAML frontmatter from each SKILL.md           |
|  4. Matches user input against triggers[]               |
|  5. Loads full SKILL.md body into Claude's context      |
+---------------------------------------------------------+
                          |
                          v
+---------------------------------------------------------+
|              SKILL EXECUTION LAYER                       |
|              (Claude interprets Markdown)                |
|                                                         |
|  - Reads step-by-step instructions from SKILL.md        |
|  - Manages control flow (conditionals, loops)           |
|  - Calls tools: Bash (for curl), Read (for files)       |
|  - Handles user interaction (confirmations, prompts)    |
|  - Parses JSON responses from API calls                 |
|  - Formats and displays results                         |
+---------------------------------------------------------+
              |                        |
              v                        v
+-------------------------+  +------------------------+
|       BASH TOOL         |  |      READ TOOL         |
|  (curl commands)        |  |  (local file access)   |
|                         |  |                        |
|  - API calls to         |  |  - .customgpt-meta.json|
|    CustomGPT.ai         |  |  - _shared/api-key.md  |
|  - File uploads         |  |  - ~/.claude/config    |
|  - find commands         |  |  - .env files          |
|  - touch/rm/cat         |  |                        |
+-------------------------+  +------------------------+
              |
              v
+---------------------------------------------------------+
|            CUSTOMGPT.AI REST API                         |
|            https://app.customgpt.ai/api/v1/             |
|                                                         |
|  Auth: Authorization: Bearer {API_KEY}                  |
|                                                         |
|  Endpoints:                                             |
|  - POST   /projects              (create agent)         |
|  - GET    /projects/{id}         (agent details)        |
|  - DELETE /projects/{id}         (delete agent)          |
|  - GET    /projects/{id}/stats   (indexing stats)        |
|  - POST   /projects/{id}/sources (upload file)           |
|  - GET    /projects/{id}/pages   (list documents)        |
|  - DELETE /projects/{id}/pages/{pageId}  (remove doc)    |
|  - POST   /projects/{id}/pages/{pageId}/reindex (re-crawl URL) |
|  - POST   /projects/{id}/conversations   (create session)|
|  - POST   /projects/{id}/conversations/{sid}/messages    |
+---------------------------------------------------------+
              |
              v
+---------------------------------------------------------+
|              LOCAL STATE                                 |
|                                                         |
|  Project-level:                                         |
|    .customgpt-meta.json                                 |
|      - agent_id, agent_name, indexed_folder, created_at |
|      - mtime = freshness sentinel                       |
|      - gitignored (machine-local paths)                 |
|                                                         |
|  User-level:                                            |
|    ~/.claude/customgpt-config.json                      |
|      - apiKey field                                     |
|      - never committed, stored locally                  |
+---------------------------------------------------------+
```

## Layer Responsibilities

### Layer 1: Plugin Discovery
- `.claude-plugin/plugin.json` — identity, version, skills directory pointer
- `.claude-plugin/marketplace.json` — registry metadata for installation
- Claude Code scans `skills/*/SKILL.md` for frontmatter

### Layer 2: Skill Dispatch
- YAML frontmatter `triggers[]` matches natural language input
- Slash commands `/skill-name` provide direct invocation
- `allowed-tools` gates available capabilities per skill

### Layer 3: Skill Execution
- Claude reads Markdown body as executable instructions
- Step-by-step prose with embedded `curl` code blocks
- No shell scripting — Claude handles iteration, conditionals, error handling
- Cross-skill references via prose (e.g., "run `/check-status`")

### Layer 4: API Communication
- All HTTP via `curl` in Bash tool
- Multipart form-data for file uploads
- URL-encoded form data for text-only endpoints
- JSON response parsing done by Claude (no `jq`)

### Layer 5: State Management
- `.customgpt-meta.json` — project-agent binding (walk-up discovery)
- `~/.claude/customgpt-config.json` — API key storage
- `.env` files — alternative API key source (walk-up discovery)
- Meta file mtime — freshness tracking sentinel

## Key Architectural Decisions

### 1. "Claude is the Runtime"
Skills are not code — they are instructions. Claude Code reads them and executes them using its tool capabilities. This eliminates:
- Build steps
- Runtime dependencies
- Package management
- Version compatibility issues

### 2. "Walk-Up Discovery" Pattern
Both `.customgpt-meta.json` and `.env` files are found by walking up the directory tree from `$PWD` to `/`. This mirrors how Git, `.editorconfig`, and other tools work. Users in any subdirectory automatically find the project root's config.

### 3. "Curl-Only" Network Layer
All HTTP communication uses `curl`, which is universally available. No HTTP libraries, no SDKs, no fetch polyfills. Multipart uploads, header authentication, and response handling are all done through curl flags.

### 4. "Prose Over Shell" Control Flow
Claude handles iteration, conditionals, and error branching in its reasoning — not in shell scripts. This means:
- No bash loops for file uploads
- No jq for JSON parsing
- No shell variables for state management
- Claude's context window is the "memory"

### 5. "Shared Include" for Cross-Cutting Concerns
`skills/_shared/api-key.md` is the only shared module. Every skill references it by path rather than copying its content. This is the DRY backbone for credential management.

## Data Flow: Query Lifecycle

```
User: "how does the auth middleware validate tokens?"
  |
  v
Claude Code: matches trigger "search my codebase" → loads query-agent/SKILL.md
  |
  v
Step 1: Resolve API key (shared/api-key.md)
  ├── Check $CUSTOMGPT_API_KEY → not set
  ├── Walk up for .env → found CUSTOMGPT_API_KEY=sk-xxx
  └── $API_KEY = "sk-xxx"
  |
  v
Step 2: Read .customgpt-meta.json (walk up from $PWD)
  └── agent_id=12345, indexed_folder=/home/user/project
  |
  v
Step 3: Freshness check
  ├── find /home/user/project -newer .customgpt-meta.json
  └── "3 files changed since last index" (warning, non-blocking)
  |
  v
Step 4: Create conversation session
  ├── POST /api/v1/projects/12345/conversations
  └── session_id = "abc-123"
  |
  v
Step 5: Send question
  ├── POST /api/v1/projects/12345/conversations/abc-123/messages
  ├── prompt = "how does the auth middleware validate tokens?"
  └── Response: { openai_response: "...", citations: [...] }
  |
  v
Step 6: Display formatted results
  ├── Answer: "The auth middleware validates JWT tokens in..."
  ├── Sources: [1] src/auth/middleware.ts [2] src/config/auth.yaml
  └── Suggestion: "Read these files for full context"
```

## State Diagram: Agent Lifecycle

```
[No Agent] --/create-agent--> [Agent Created, Uploading]
    ^                              |
    |                              v
    |                    [Indexing in Progress]
    |                              |
    |                              v
    |                    [Fully Indexed, Ready]
    |                         /    |    \
    |              /query-agent  /index-files  /reindex-file
    |                   |          |              |
    |                   v          v              v
    |              [Query Results] [Added Files] [File Updated]
    |                                    |
    |                         /refresh-agent
    |                              |
    |                              v
    |                    [Wipe All + Re-Upload]
    |                              |
    |                              v
    |                    [Re-Indexing in Progress]
    |                              |
    |                              v
    |                    [Fully Indexed, Ready]
    |                              |
    |                    /delete-agent
    |                              |
    +------------------------------+
```
