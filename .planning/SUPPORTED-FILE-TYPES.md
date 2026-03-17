# Supported File Types

## Complete Extension List

### Code (28 extensions)

| Extension | Language | Notes |
|-----------|----------|-------|
| `.js` | JavaScript | |
| `.ts` | TypeScript | |
| `.tsx` | TypeScript React | |
| `.jsx` | JavaScript React | |
| `.mjs` | ES Module JavaScript | |
| `.cjs` | CommonJS JavaScript | |
| `.py` | Python | |
| `.go` | Go | |
| `.rb` | Ruby | |
| `.java` | Java | |
| `.cs` | C# | |
| `.cpp` | C++ | |
| `.c` | C | |
| `.h` | C/C++ Header | |
| `.hpp` | C++ Header | |
| `.rs` | Rust | |
| `.swift` | Swift | |
| `.kt` | Kotlin | |
| `.php` | PHP | |
| `.scala` | Scala | |
| `.lua` | Lua | |
| `.r` | R (lowercase) | |
| `.R` | R (uppercase) | |
| `.sh` | Shell Script | |
| `.bash` | Bash Script | |
| `.zsh` | Zsh Script | |
| `.fish` | Fish Shell | |
| `.ps1` | PowerShell | Only in `index-files` |

### Web (8 extensions)

| Extension | Type |
|-----------|------|
| `.html` | HTML |
| `.htm` | HTML (alternate) |
| `.css` | CSS |
| `.scss` | Sass |
| `.sass` | Sass (indented) |
| `.less` | Less |
| `.svelte` | Svelte |
| `.vue` | Vue.js |

### Query / Schema (3 extensions)

| Extension | Type |
|-----------|------|
| `.sql` | SQL |
| `.graphql` | GraphQL |
| `.proto` | Protocol Buffers |

### Config / Data (10 extensions)

| Extension | Type |
|-----------|------|
| `.json` | JSON |
| `.jsonc` | JSON with Comments |
| `.yaml` | YAML |
| `.yml` | YAML (alternate) |
| `.toml` | TOML |
| `.xml` | XML |
| `.ini` | INI |
| `.cfg` | Config |
| `.conf` | Config (alternate) |
| `.env.example` | Example env (safe — actual `.env` is excluded) |

### Documentation (12 extensions)

| Extension | Type |
|-----------|------|
| `.md` | Markdown |
| `.mdx` | MDX (Markdown + JSX) |
| `.rst` | reStructuredText |
| `.txt` | Plain Text |
| `.csv` | CSV |
| `.tsv` | TSV |
| `.pdf` | PDF |
| `.docx` | Word Document |
| `.doc` | Word Document (legacy) |
| `.odt` | OpenDocument Text |
| `.pptx` | PowerPoint |
| `.xlsx` | Excel |

### Images (4 extensions)

| Extension | Type | Notes |
|-----------|------|-------|
| `.jpg` | JPEG | Optional AI Vision processing |
| `.jpeg` | JPEG (alternate) | Optional AI Vision processing |
| `.png` | PNG | Optional AI Vision processing |
| `.webp` | WebP | Optional AI Vision processing |

**Image Notes:**
- Only included in `index-files` and `refresh-agent` find commands
- NOT included in `create-agent` find command (known gap)
- AI Vision is opt-in per upload session
- Vision fields: `is_vision_enabled=true`, `ocr_mode=2`, `is_vision_compress_image=true|false`

---

## Excluded Directories (13)

| Directory | Reason |
|-----------|--------|
| `.git/` | Version control |
| `node_modules/` | npm dependencies |
| `__pycache__/` | Python bytecode cache |
| `.next/` | Next.js build |
| `dist/` | Build output |
| `build/` | Build output |
| `.cache/` | Generic cache |
| `vendor/` | PHP/Go dependencies |
| `coverage/` | Test coverage reports |
| `.venv/` | Python virtual env |
| `venv/` | Python virtual env |
| `target/` | Rust/Maven build |
| `.turbo/` | Turborepo cache |
| `.parcel-cache/` | Parcel bundler cache |

## Excluded Files

| Pattern | Reason |
|---------|--------|
| `.env` | Secrets (API keys, passwords) |
| `.env.*` | Environment-specific secrets |

**Exception:** `.env.example` IS included (safe — contains no actual secrets)

---

## Total: 65 supported extensions across 6 categories
