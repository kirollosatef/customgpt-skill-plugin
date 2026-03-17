# Gaps and Opportunities

## Known Issues

### 1. Missing `openapi.json`
**Issue:** `CLAUDE.md` references `openapi.json` as "authoritative reference" but the file does not exist in the repository.
**Impact:** Misleading documentation. Developers looking for the full API spec won't find it locally.
**Fix:** Either add the file or remove the reference from CLAUDE.md.

### 2. Image Extensions Missing from `create-agent`
**Issue:** `create-agent`'s `find` command does NOT include `.jpg`, `.jpeg`, `.png`, `.webp` extensions, but `index-files` and `refresh-agent` do.
**Impact:** Projects created with `/create-agent` silently skip all images on initial upload. Users must run `/index-files` separately to index images.
**Fix:** Add image extensions to `create-agent`'s find command (and add the vision opt-in prompt).

### 3. Inconsistent Freshness Check Exclusions
**Issue:** The freshness check in `query-agent` only excludes `.git/` and `node_modules/`, but the upload skills exclude 13 directories total.
**Impact:** Changes in `dist/`, `build/`, `.cache/`, etc. generate false "stale index" warnings.
**Fix:** Align freshness check exclusions with the full upload exclusion list.

### 4. `file_data_retension` Typo
**Issue:** The API parameter is `file_data_retension=true` (misspelled "retention").
**Impact:** None — this is the actual API parameter name. But it may confuse contributors.
**Note:** Cannot be fixed locally — it's a server-side API parameter.

---

## Architecture Opportunities

### 5. Multi-Turn Conversations
**Current:** Each `/query-agent` creates a throwaway session. No conversational context.
**Opportunity:** Reuse session IDs to enable follow-up questions:
- "What does the auth middleware do?" → answer
- "How does it handle expired tokens?" → follows up with context
**API Support:** The conversations API already supports this. The skill just doesn't reuse sessions.

### 6. Quota Pre-Check Before Large Uploads
**Current:** No check before uploading. Users on small plans discover limits during upload.
**Opportunity:** Call `GET /limits/usage` before `/create-agent` or `/refresh-agent` to warn about potential quota issues.
**API Support:** `GET /api/v1/limits/usage` exists but is unused.

### 7. Analytics Dashboard Skill
**Current:** No visibility into query patterns or usage.
**Opportunity:** New skill `/analytics` that calls:
- `GET /projects/{id}/reports/queries` — what are users asking?
- `GET /projects/{id}/reports/traffic` — usage patterns
- `GET /projects/{id}/reports/intelligence` — customer intelligence
**Value:** Understand which parts of the codebase are most queried.

### 8. Agent Settings Skill
**Current:** No way to customize agent behavior (system prompt, persona, response style).
**Opportunity:** New skill `/configure-agent` to manage:
- Custom system prompts
- Response length and style
- Persona management
**API Support:** Full settings API exists at `/projects/{id}/settings`.

### 9. Agent Cloning Skill
**Current:** No way to duplicate an agent.
**Opportunity:** New skill `/clone-agent` using `POST /projects/{id}/replicate`.
**Use case:** Copy a well-configured agent to a new project, fork a project's knowledge base.

### 10. OpenAI-Compatible Endpoint
**Current:** Plugin uses the native CustomGPT.ai conversation API.
**Opportunity:** Alternative query path using `/projects/{id}/chat/completions` for OpenAI SDK compatibility.
**Value:** Enable integration with other tools that speak OpenAI protocol.

---

## Reliability Improvements

### 11. Rate Limiting Handling
**Current:** No explicit handling for HTTP 429 (rate limited).
**Opportunity:** Add backoff-and-retry logic for bulk operations (`refresh-agent`, `create-agent`).
**Impact:** Large projects with 1000+ files are vulnerable to rate limiting.

### 12. Upload Retry on Failure
**Current:** Failed uploads are reported but not retried.
**Opportunity:** After initial upload loop, retry failed files once before reporting.
**Impact:** Transient network errors during large uploads would self-heal.

### 13. Concurrent Upload Tracking
**Current:** No way to track which files were successfully uploaded vs which need retry.
**Opportunity:** Save upload results to a manifest file for recovery after interruption.

---

## Developer Experience Improvements

### 14. Git Hook Integration
**Opportunity:** Auto-reindex on `git commit` or `git push` via a git hook:
- Post-commit hook calls `/reindex-file` for each changed file
- Keeps index automatically in sync

### 15. Diff-Based Reindexing
**Current:** `/refresh-agent` re-uploads everything, even unchanged files.
**Opportunity:** Compare local files against indexed list, only upload changed/new/deleted.
**Impact:** Dramatically faster for incremental changes on large projects.

### 16. Batch Operations
**Current:** Files uploaded one-by-one via individual curl calls.
**Opportunity:** If API supports batch upload, reduce to fewer HTTP calls.

---

## Documentation Gaps

### 17. No Troubleshooting Guide
**Opportunity:** Common issues and fixes:
- "API key not working" → regenerate at CustomGPT.ai
- "Indexing stuck" → check agent status, retry upload
- "Empty results" → verify indexing complete
- "Wrong agent" → check which `.customgpt-meta.json` is found

### 18. No Contribution Guide
**Opportunity:** How to add new skills, testing procedure, PR conventions.

### 19. No Changelog
**Opportunity:** Track version history for plugin updates.

---

## Priority Matrix

| # | Issue/Opportunity | Impact | Effort | Priority |
|---|-------------------|--------|--------|----------|
| 2 | Image extensions in create-agent | Medium | Low | **High** |
| 3 | Freshness check exclusions | Low | Low | **High** |
| 1 | Missing openapi.json reference | Low | Low | **High** |
| 5 | Multi-turn conversations | High | Medium | **Medium** |
| 6 | Quota pre-check | Medium | Low | **Medium** |
| 11 | Rate limiting handling | Medium | Medium | **Medium** |
| 12 | Upload retry | Medium | Low | **Medium** |
| 15 | Diff-based reindexing | High | High | **Medium** |
| 7 | Analytics skill | Medium | Medium | **Low** |
| 8 | Settings skill | Medium | Medium | **Low** |
| 9 | Clone skill | Low | Low | **Low** |
| 14 | Git hook integration | Medium | High | **Low** |
