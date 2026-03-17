# Project Evolution

## Development Timeline

**Total Development Span:** 5 days (March 12-16, 2026)
**Total Commits:** 18
**Author:** authentichamza (all commits)
**Branch:** main only (no feature branches used)

---

## Phase 1: Initial Foundation (March 12, 2026)

### Commits: 4c196cd → 3414828 (4 commits)

**What happened:** The plugin started with 5 core skills and basic infrastructure.

**Initial skills:**
- `create-agent` — Create and index
- `delete-agent` — Delete agent
- `query-agent` — RAG search
- `refresh-agent` — Full re-sync
- `update-folders` — Update indexed folders (later removed)

**Key decisions:**
- Plugin manifest created (`plugin.json`)
- Marketplace registration (`marketplace.json`)
- Plugin renamed from "customgpt-skill-plugin" to "customgpt-ai-rag"
- Skills path fixed in plugin.json

---

## Phase 2: Core Enhancements (March 12, 2026)

### Commits: 72447ad → fd4d04d (4 commits)

**What happened:** Made the plugin more robust with consistent credential handling and the `index-files` skill.

**Key additions:**
- Consistent API key lookup cascade (env var → .env → config file)
- `index-files` skill for explicit file/directory indexing
- Auto-create agent behavior in `index-files`
- Natural language trigger phrases for `index-files`
- Explicitly forbid memory/file fallback

**Design evolution:** Moved from single-path API key handling to three-tier cascade — a major usability improvement.

---

## Phase 3: Architectural Simplification (March 12-13, 2026)

### Commits: b8ec0a1 → aa0f314 (4 commits)

**What happened:** Major refactoring to simplify skills by moving logic from shell to prose.

**Key changes:**
- Removed heredoc/sed patterns — inline shell operations
- **Major refactor (932a36b):** "Simplify all skills — Claude now handles reading/parsing, keep only curl as code"
  - Reduced code significantly
  - Made skills more maintainable
  - Established "prose over shell" principle
- Removed explicit name prefix from `index-files` (let framework auto-prefix)
- Updated triggers for multiple skills

**This was the architectural turning point:** The project shifted from "shell scripts with some prose" to "prose instructions with embedded curl commands."

---

## Phase 4: Feature Expansion (March 13, 2026)

### Commits: 7157487 → 013dca3 (2 commits)

**What happened:** Added three new management skills and AI Vision support.

**New skills:**
- `list-pages` — Show all indexed documents with IDs and status
- `delete-page` — Remove specific documents from knowledge base
- `reindex-file` — Delete and re-upload changed files (handles URL vs file distinction)

**Overhaul:**
- All skills now use YAML frontmatter format
- Consistent metadata across all skills
- Fixed curl parameters
- Removed shell loops (Claude iterates in prose)

**AI Vision (013dca3):**
- Image upload prompts with opt-in vision processing
- Optional image compression
- Fields: `is_vision_enabled=true`, `ocr_mode=2`, `is_vision_compress_image`

---

## Phase 5: Consolidation & Polish (March 15, 2026)

### Commit: 66a23bd (1 commit, but massive — ~926 lines changed across 16 files)

**What happened:** Comprehensive overhaul of every skill plus shared infrastructure.

**Additions:**
- `help` skill — Onboarding, routing, decision tree
- `skills/_shared/api-key.md` — Shared API key procedure (DRY)
- `CLAUDE.md` — Comprehensive project documentation for Claude Code

**Removals:**
- `update-folders` skill (replaced by `index-files` + `refresh-agent`)

**Improvements:**
- Robust frontmatter on all skills (triggers, argument hints, allowed tools)
- All skills reference shared `api-key.md` instead of copy-pasted procedure
- Consistent error handling patterns
- Cross-skill references ("run `/check-status`")

**This commit transformed the plugin from a collection of scripts into a coherent system.**

---

## Phase 6: Cleanup & Publishing (March 15-16, 2026)

### Commits: 99c0a98 → ca72511 (2 commits)

**What happened:** Preparation for public release.

**Changes:**
- `.customgpt-meta.json` removed from git tracking
- `.gitignore` added (excludes `.customgpt-meta.json`)
- Repository owner updated to `adorosario`
- Comprehensive `README.md` added (225 lines):
  - Installation instructions
  - Quick start guide
  - Complete skills reference
  - File type support documentation
  - Privacy and billing information

---

## Commit Log (Chronological)

```
4c196cd  Initial commit
9d70cdb  Update skills and plugin config
22b3b20  Fix skills path in plugin.json
177e3a5  Add marketplace.json for Claude Code plugin registry
3414828  Rename plugin to customgpt-ai-rag; update metadata
72447ad  Add consistent API key lookup across all skills
3af1c07  Add index-files skill for explicit file/directory indexing
6e96237  Add trigger phrases to index-files skill
fa4e534  Auto-create agent in index-files when none exists
fd4d04d  Explicitly forbid memory/file fallback
b8ec0a1  Remove explicit name from index-files skill
c078e96  Remove heredoc/sed pattern; run upload/delete loops inline
932a36b  Simplify all skills; Claude handles reading/parsing
aa0f314  Update triggers for index-files and refresh-agent
7157487  Add list-pages, delete-page, reindex-file skills; overhaul all
013dca3  Add vision prompt for image uploads in index-files skill
66a23bd  Overhaul all skills; add help skill and shared api-key reference
99c0a98  Remove .customgpt-meta.json from tracking; add .gitignore
ca72511  Update repo owner to adorosario; add README
```

---

## Evolution Themes

### 1. Simplification Over Time
The project consistently moved toward simpler implementations:
- Shell scripts → prose instructions
- Copy-pasted logic → shared modules
- Complex loops → Claude iteration
- Many small skills → fewer, more capable skills

### 2. Increasing Consistency
Each phase made the skills more uniform:
- Random metadata → YAML frontmatter
- Different API key handling → shared procedure
- Inconsistent triggers → comprehensive trigger lists
- Ad-hoc error handling → standardized patterns

### 3. Progressive Disclosure
Skills were added in order of user need:
1. First: Create + Query (core loop)
2. Then: Index + Refresh (maintenance)
3. Then: List + Check + Delete (management)
4. Finally: Help (onboarding)

### 4. Safety Escalation
Destructive operations gained increasingly strict safety gates:
- Early: No confirmation required
- Phase 4: Yes/no confirmation
- Phase 5: Typed-phrase confirmation for agent deletion
