# CustomGPT.ai API Reference

## Base URL

```
https://app.customgpt.ai/api/v1/
```

## Authentication

Every request requires:
```
Authorization: Bearer {API_KEY}
```

API keys are obtained from: https://app.customgpt.ai/profile#api-keys

---

## Endpoints Used by This Plugin

### Agent Management

#### Create Agent
```
POST /api/v1/projects
Content-Type: multipart/form-data

Fields:
  project_name={name}
  file_data_retension=true       # Note: API uses this exact spelling
```
**Response:** `{ data: { id, project_name, ... } }`
**Used by:** `create-agent`, `index-files` (auto-create)

#### Get Agent Details
```
GET /api/v1/projects/{agent_id}
```
**Response:** `{ data: { project_name, is_chat_active, type, created_at, ... } }`
**Used by:** `check-status`

#### Delete Agent
```
DELETE /api/v1/projects/{agent_id}
```
**Response:** HTTP 200 on success
**Used by:** `delete-agent`

#### Get Indexing Statistics
```
GET /api/v1/projects/{agent_id}/stats
```
**Response:**
```json
{
  "data": {
    "pages_found": 150,
    "pages_crawled": 150,
    "pages_indexed": 148,
    "total_words_indexed": 45000,
    "crawl_credits_used": 150,
    "query_credits_used": 12,
    "total_queries": 12,
    "total_storage_credits_used": 75
  }
}
```
**Used by:** `check-status`

---

### Document Management

#### Upload File
```
POST /api/v1/projects/{agent_id}/sources
Content-Type: multipart/form-data

Fields:
  file=@{absolute_path};filename={relative_path}

Optional (images with AI Vision):
  is_vision_enabled=true
  ocr_mode=2                     # AI Vision mode
  is_vision_compress_image=true  # or false
```
**Response:** HTTP 200/201 on success
**Used by:** `create-agent`, `index-files`, `refresh-agent`, `reindex-file`

#### List Documents (Paginated)
```
GET /api/v1/projects/{agent_id}/pages?page={n}&limit=100&order=asc

Optional filters:
  &crawl_status={ok|failed|queued|limited|n/a}
  &index_status={ok|failed|queued|limited|n/a}
```
**Response:**
```json
{
  "data": {
    "pages": {
      "data": [
        {
          "id": 12345,
          "filename": "src/auth/middleware.ts",
          "page_url": null,
          "crawl_status": "ok",
          "index_status": "ok",
          "is_file": true,
          "created_at": "2025-01-01T00:00:00Z"
        }
      ],
      "last_page": 3,
      "total": 250
    }
  }
}
```
**Used by:** `list-pages`, `check-page`, `reindex-file`, `refresh-agent`, `delete-page`

#### Delete Document
```
DELETE /api/v1/projects/{agent_id}/pages/{page_id}
```
**Response:** HTTP 200 on success, HTTP 404 if already gone
**Used by:** `refresh-agent`, `reindex-file`, `delete-page`

#### Reindex URL Document
```
POST /api/v1/projects/{agent_id}/pages/{page_id}/reindex
```
**Response:** `{ data: { updated: true } }`
**Used by:** `reindex-file` (URL documents only — NOT for uploaded files)

---

### Querying (RAG Search)

#### Create Conversation Session
```
POST /api/v1/projects/{agent_id}/conversations
Content-Type: application/x-www-form-urlencoded

Fields:
  name=Claude+Code+Query
```
**Response:** `{ data: { session_id: "abc-123" } }`
**Used by:** `query-agent`

#### Send Question
```
POST /api/v1/projects/{agent_id}/conversations/{session_id}/messages
Content-Type: application/x-www-form-urlencoded

Fields:
  prompt={question}
  stream=false
```
**Response:**
```json
{
  "data": {
    "openai_response": "The auth middleware validates tokens by...",
    "citations": [
      {
        "title": "middleware.ts",
        "url": "src/auth/middleware.ts",
        "page_id": 12345
      }
    ]
  }
}
```
**Used by:** `query-agent`

---

## API Endpoints NOT Used by This Plugin

These endpoints exist in the CustomGPT.ai API but are not exposed through skills:

| Endpoint | Purpose | Potential Use |
|----------|---------|---------------|
| `POST /projects/{id}/replicate` | Clone an agent | Copy to new project |
| `GET/POST /projects/{id}/settings` | Agent configuration | Custom prompts, persona |
| `GET /projects/{id}/settings/personas` | Persona versions | Version management |
| `POST /projects/{id}/chat/completions` | OpenAI-compatible endpoint | Multi-turn conversations |
| `GET /projects/{id}/conversations` | List conversations | Query history |
| `GET /projects/{id}/conversations/{sid}/messages` | Message history | Review past queries |
| `GET /projects/{id}/reports/*` | Analytics (intelligence, traffic, queries) | Usage dashboards |
| `GET/POST /projects/{id}/labels` | Document labeling | Category filtering |
| `GET /projects/{id}/citations/{citationId}` | Citation metadata | Deep source linking |
| `PUT /conversations/{sid}/messages/{pid}/feedback` | Response feedback | Quality tracking |
| `GET/POST /projects/{id}/sources` | Source management | Bulk source operations |
| `GET /limits/usage` | Account usage limits | Quota pre-check |

---

## Error Codes

| HTTP Code | Meaning | Plugin Behavior |
|-----------|---------|----------------|
| 200 | Success | Continue |
| 201 | Created | Continue (file uploads) |
| 400 | Bad Request | Show error, stop |
| 401 | Unauthorized | Route to API key setup |
| 404 | Not Found | Context-dependent (delete = success, get = error) |
| 429 | Rate Limited | Not explicitly handled |
| 500 | Server Error | Show response body, stop |

---

## Content-Type Patterns

| Operation | Content-Type | curl Flag |
|-----------|-------------|-----------|
| File upload | `multipart/form-data` | `--form` |
| Agent create | `multipart/form-data` | `--form` |
| Send question | `application/x-www-form-urlencoded` | `--data-urlencode` |
| Create session | `application/x-www-form-urlencoded` | `--data` |

---

## Pagination Pattern

All paginated endpoints follow the same structure:

```
GET /api/v1/projects/{id}/pages?page=1&limit=100&order=asc
```

Response envelope:
```json
{
  "data": {
    "pages": {
      "data": [...],        // Array of items
      "current_page": 1,
      "last_page": 5,       // Total number of pages
      "total": 487,          // Total number of items
      "per_page": 100
    }
  }
}
```

Skills iterate from `page=1` to `page=last_page`, collecting results.
