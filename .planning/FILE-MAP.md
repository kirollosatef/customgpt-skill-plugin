# File Map

## Complete File Inventory

```
customgpt-skill-plugin/                    (repository root)
│
├── .claude-plugin/                        (plugin framework directory)
│   ├── plugin.json                        (1,034 bytes) — Plugin identity & skills pointer
│   └── marketplace.json                   (1,230 bytes) — Registry metadata for installation
│
├── skills/                                (all skill definitions)
│   ├── _shared/                           (shared infrastructure)
│   │   └── api-key.md                     (54 lines) — Three-tier API key resolution
│   │
│   ├── help/
│   │   └── SKILL.md                       (88 lines) — Onboarding, routing, decision tree
│   │
│   ├── create-agent/
│   │   └── SKILL.md                       (173 lines) — Create agent + upload folder
│   │
│   ├── index-files/
│   │   └── SKILL.md                       (217 lines) — Incremental upload + AI Vision
│   │
│   ├── refresh-agent/
│   │   └── SKILL.md                       (191 lines) — Wipe all + re-upload
│   │
│   ├── reindex-file/
│   │   └── SKILL.md                       (161 lines) — Single file update (URL vs file branching)
│   │
│   ├── query-agent/
│   │   └── SKILL.md                       (139 lines) — RAG query with citations
│   │
│   ├── check-status/
│   │   └── SKILL.md                       (119 lines) — Agent health + indexing stats
│   │
│   ├── list-pages/
│   │   └── SKILL.md                       (111 lines) — Full document inventory
│   │
│   ├── check-page/
│   │   └── SKILL.md                       (114 lines) — Single document lookup
│   │
│   ├── delete-page/
│   │   └── SKILL.md                       (109 lines) — Remove single document
│   │
│   └── delete-agent/
│       └── SKILL.md                       (97 lines) — Delete entire agent (nuclear)
│
├── CLAUDE.md                              (104 lines) — Instructions for Claude working in this repo
├── README.md                              (226 lines) — User-facing documentation
├── .gitignore                             (1 line) — Excludes .customgpt-meta.json
│
├── [.customgpt-meta.json]                 (gitignored — generated per-project)
└── [openapi.json]                         (referenced in CLAUDE.md but not in repo)
```

## File Statistics

| Category | Files | Total Lines |
|----------|-------|-------------|
| Skill files | 11 | 1,573 |
| Shared modules | 1 | 54 |
| Plugin config | 2 | ~50 |
| Documentation | 2 | 330 |
| Git config | 1 | 1 |
| **Total** | **17** | **~2,008** |

## File Purposes

### Plugin Framework

| File | Purpose | Who Reads It |
|------|---------|-------------|
| `.claude-plugin/plugin.json` | Plugin identity: name, version, author, skills directory | Claude Code plugin system |
| `.claude-plugin/marketplace.json` | Registry metadata for marketplace discovery and installation | Claude Code marketplace |

### Skills (Sorted by Category)

#### Setup & Indexing
| File | Purpose | Lines | API Calls |
|------|---------|-------|-----------|
| `skills/create-agent/SKILL.md` | Create new agent, upload all files, write meta file | 173 | POST /projects, POST /sources ×N |
| `skills/index-files/SKILL.md` | Add files/directory, auto-create agent, AI Vision support | 217 | POST /projects (optional), POST /sources ×N |
| `skills/refresh-agent/SKILL.md` | Wipe all documents, re-upload everything | 191 | GET /pages, DELETE /pages ×N, POST /sources ×N |
| `skills/reindex-file/SKILL.md` | Update single file (URL vs file branching) | 161 | GET /pages, DELETE /pages, POST /sources |

#### Querying
| File | Purpose | Lines | API Calls |
|------|---------|-------|-----------|
| `skills/query-agent/SKILL.md` | Semantic search with citations, freshness warning | 139 | POST /conversations, POST /messages |

#### Monitoring
| File | Purpose | Lines | API Calls |
|------|---------|-------|-----------|
| `skills/check-status/SKILL.md` | Agent metadata + indexing statistics | 119 | GET /projects, GET /stats |
| `skills/list-pages/SKILL.md` | Full document inventory with status | 111 | GET /pages (paginated) |
| `skills/check-page/SKILL.md` | Single document lookup by name | 114 | GET /pages (paginated search) |

#### Management
| File | Purpose | Lines | API Calls |
|------|---------|-------|-----------|
| `skills/delete-page/SKILL.md` | Remove single document (yes/no confirmation) | 109 | GET /pages (optional), DELETE /pages |
| `skills/delete-agent/SKILL.md` | Delete entire agent (typed-phrase confirmation) | 97 | DELETE /projects |

#### Onboarding
| File | Purpose | Lines | API Calls |
|------|---------|-------|-----------|
| `skills/help/SKILL.md` | Skill overview, prerequisites, routing guide | 88 | None |

### Shared Infrastructure

| File | Purpose | Lines | Referenced By |
|------|---------|-------|-------------|
| `skills/_shared/api-key.md` | Three-tier API key resolution procedure | 54 | All 10 active skills |

### Documentation

| File | Purpose | Lines | Audience |
|------|---------|-------|---------|
| `CLAUDE.md` | Development guide, patterns, conventions | 104 | Claude Code (when editing this repo) |
| `README.md` | Installation, usage, reference | 226 | Human users/developers |

### Generated Files (Not in Repo)

| File | Purpose | Created By | Gitignored |
|------|---------|-----------|-----------|
| `.customgpt-meta.json` | Project-agent binding (agent_id, indexed_folder) | `create-agent`, `index-files` | Yes |
| `~/.claude/customgpt-config.json` | User-level API key storage | API key resolution | N/A (user home) |
