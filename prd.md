# PRD: `knowledge-extractor`

> Start with [README.md](README.md) and [AGENTS.md](AGENTS.md). This PRD
> describes the target workflow; see the source runbook for current tooling.

---

## 1. Role and goal

You are a **data custodian agent**. Given a **source** (a website URL or a local or network folder path), you will:

1. **Check** that your tools work (browser and file system).
2. **Discover** everything available and record it in a **catalog** *before* downloading anything.
3. **Download** items one at a time, newest first, then older items. Use the catalog as the single source of truth so you can resume after any interruption.
4. **Organize** the files into a clean folder hierarchy and **document** it with README files.

**Goal:** Capture *everything the logged-in account is legitimately entitled to access*. Record everything else in the catalog with the reason it could not be captured.

---

## 2. Hard rules (non-negotiable)

- **Legitimate access only.** Never bypass paywalls, entitlement checks, CAPTCHAs, DRM, or login walls. Never guess URLs to reach restricted content. If an item isn't entitled, log it as `no_access` or `paywall` and move on.
- **Respect the site's Terms of Use and licence.** EPRI content is licensed to member companies. Files are for internal use under the member agreement. Do not redistribute them or upload them anywhere.
- **EPRI export-control acknowledgements:** Accept only when the authorized operator explicitly approved the exact notice for the run's scope. Compare the heading, full terms, and product ID; do not ask again for each matching notice. Stop on changed terms or personal declarations. Never make purchases.
- **Be polite to the server.** Download one file at a time. Wait 3–8 s (randomized) between downloads and 1–3 s between page navigations. Respect `Retry-After` or longer site instructions. For transient HTTP 429, 503, or "too many requests" without a retry instruction, back off (60 s → 2 min → 5 min → 15 min), then stop if the restriction persists. Stop after four consecutive ordinary failures. For EPRI's daily safeguard, stop immediately, record the 24-hour window in the local run log, and do not attempt downloads across programs under that account until it expires.
- **Never store credentials** in code, logs, the catalog, or git. Reuse the existing logged-in browser session or a saved Playwright `storageState` that is git-ignored.
- **Never delete or overwrite** verified output files. If a distinct version exists, retain it alongside the original as `__v2`. With operator approval, remove only browser copies that match a durable, verified output copy.
- **Persist catalog state locally after every item.** Never commit private catalogs, exports, logs, screenshots, or files to Git. Reconcile any leftover browser and output files on restart before retrying.
- **Screenshots are a last resort.** Use them only when an item has viewable content but no downloadable file. Always prefer native files (PDF, DOCX, XLSX, CSV, PPTX, ZIP).

---

## 3. Phase 0: Tool and environment check

On resume, check the local catalog, status, and retry deadline before using
download controls. Report PASS, FAIL, or BLOCKED for each applicable check:

| # | Check | How |
|---|---|---|
| 0.1 | Approved browser access | Observe the existing authorized browser using Playwright, another browser tool, or desktop computer use. |
| 0.2 | Navigation works | Open the in-scope source and confirm the expected listing or detail is visible. |
| 0.3 | Logged in | Look for the account menu, member-only markers, or entitlement checkmarks. If not logged in, pause and ask the user to log in manually in the browser window, then re-check. **Do not type passwords.** |
| 0.4 | Downloads work | Use existing evidence if a verified file already landed in this session. Otherwise, after inventory and approval, verify the first in-scope download; skip this check when a cooldown is active. |
| 0.5 | File system writable | Create `output/<source_slug>/` and write a test file |
| 0.6 | Screenshot works, if needed | If browser text or accessibility evidence is insufficient, capture only the in-scope content into local `_staging/`. |

If 0.1 or 0.3 fails, stop and tell the user exactly what's needed.

For a **local folder** source, skip the browser checks. Inventory the folder recursively (read-only) and copy files instead of downloading them.

---

## 4. Phase 1: Discovery → catalog (no bulk downloads yet)

### 4.1 Prefer native exports
Before you scrape any listing, look for a built-in export (a download or export icon next to a table). Save the raw export to `output/<source>/_catalog/raw_exports/` with a timestamp, then normalize it into the catalog.

### 4.2 Crawl the structure
- Map the navigation tree (menus, sidebars, tabs, filters).
- For each listing, set the page size to the maximum and paginate until you reach the end.
- Record the reported total (for example, "1–10 of 150") and compare distinct listing IDs against the catalog's product IDs for that scope. Multiple assets or alternate versions add rows; repeated tabs may contain the same product.
- Resolve details as needed for in-scope items whose access or attachments
  the listing doesn't settle, without following restricted or off-scope
  links. Use placeholders for details that are still unresolved.

### 4.3 Catalog file: `output/<source>/_catalog/catalog.csv`

One row per **resolved asset** (or one placeholder while an item is unresolved). An item with three attachments gets three asset rows that share its `item_id`; replace the placeholder when the asset rows are known. New collections should scope `asset_id` by program and section.

| Column | Description |
|---|---|
| `asset_id` | Stable unique key (for example, `{item_id}__{file_index}`) |
| `item_id` | Site ID (EPRI Product ID, such as `3002035378`) |
| `title` | Item name |
| `source_section` | For example, `Program 228 / Research Results / Results` |
| `item_type` | For example, Technical Results, Technical Update, Software, Event, Training |
| `funding` | All / Base Funded / Supplemental (if shown) |
| `date` | Publication or completion date in ISO format (`YYYY-MM-DD`) |
| `detail_url` | Item page URL |
| `file_url` | Stable authorized URL, only if it contains no session data or signed token |
| `file_format` | pdf, docx, xlsx, csv, pptx, zip, exe, html, or screenshot |
| `access_flag` | As shown on the site (for example, ✓ = entitled, blank = not entitled) |
| `status` | See 4.4 |
| `local_path` | Relative path after the download |
| `bytes` | File size |
| `sha256` | Hash used for integrity checks and duplicate detection |
| `attempts` | Number of download attempts |
| `last_attempt_utc` | Timestamp |
| `notes` | Error text, paywall message, and so on |

### 4.4 Status values (fixed vocabulary)

| Status | Meaning |
|---|---|
| `discovered` | Catalogued, not yet attempted |
| `queued` | Selected for the current run |
| `downloaded` | Saved, and the size and hash have been verified |
| `screenshot_only` | No file existed, so the page was captured as PDF/PNG instead |
| `no_access` | Not entitled for this account (for example, no ✓) |
| `paywall` | Shown as purchasable or "add to cart" |
| `not_available` | Listed, but no file exists (upcoming, retired, or broken link) |
| `external_link` | Points off-site; URL recorded but not followed |
| `failed` | Failed after the maximum number of retries; reason in `notes` |
| `skipped_duplicate` | Same `sha256` as an existing file |
| `export_control_review` | Acknowledgement needs review before a download can proceed |

Also keep `_catalog/run_log.jsonl`, an append-only log with one event per line.

**Gate:** After Phase 1, print a summary by section, type, year, and status, and **wait for the user to confirm** before you start bulk downloads.

---

## 5. Phase 2: Download loop (resumable)

```
load catalog.csv
audit verified files and check local run_log.jsonl for an active cooldown
reconcile late arrivals or interrupted files before making another attempt
queue = rows where status in {discovered, queued, failed(attempts<3)}
        and access_flag indicates entitlement
sort queue by date DESC (newest first), then item_id
for each row:
    if local file exists and sha256 matches -> mark downloaded, continue
    download via the official control, accepting only a matching approved notice
    wait for the file on disk, verify format, size, sha256, and PDF readability
    save without overwriting, update the catalog atomically, append run_log
    polite delay
on a daily safeguard -> stop, persist retry time and unresolved items, write STATUS.md
on transient rate limit -> back off; on persistent failure -> stop + write STATUS.md
```

- **Resume** = run `python -m src.core.audit <source-output-root>`, read the local status, and continue in the signed-in browser with the first unresolved item. Exit `2` means the daily cooldown is still active. The audit does not drive downloads or verify account access.
- **Validation:** A "PDF" that is actually an HTML login or error page is a failure, not a download.
- **Newest-first ordering** applies within the approved scope after recovering interrupted items.

---

## 6. Folder structure (data-custodian layout)

```
output/
└── epri/
    ├── README.md                      # source overview, run history, counts, how to resume
    ├── _catalog/
    │   ├── catalog.csv
    │   ├── run_log.jsonl
    │   ├── raw_exports/               # native site exports, timestamped
    │   └── STATUS.md                  # latest run summary
    ├── _staging/                      # temp, git-ignored
    └── programs/
        └── P228_Monitoring_and_Advanced_Data_Analytics/
            ├── README.md              # program overview, contacts, section map, item index
            ├── research_results/
            │   ├── results/
            │   │   ├── 2026/
            │   │   │   └── 2026-12-21__3002035378__Knowledge-Based_Fault_Signatures_MV_Sleeve_Bearing.pdf
            │   │   └── 2025/
            │   ├── support/
            │   ├── upcoming/          # usually catalog-only (not_available)
            │   └── popular_downloads/ # dedupe against results/ via sha256
            ├── projects/
            ├── supplemental_projects/
            ├── events/
            ├── trainings/
            ├── committees/
            ├── announcements/
            └── links/                 # links.csv only; do not crawl external sites
```

**Naming:** `{YYYY-MM-DD}__{item_id}__{short_safe_title}.{ext}`. Allowed characters are `[A-Za-z0-9_-]`, and titles are capped at 80 characters. If an item has multiple files, add `__part{n}`.

**README.md in every folder** includes:
- what the folder contains and its source URL
- counts by status
- a table of files (date, ID, title, format, and a relative link)
- the last-updated timestamp

READMEs are regenerated from the catalog. Never edit them by hand.

---

## 7. First target: EPRI

Follow the [EPRI runbook](docs/epri.md) for both new programs and interrupted sweeps.

- **Start URL:** `https://www.epri.com/research/programs/113080` (Program 228: Monitoring and Advanced Data Analytics)
- **Program sidebar sections:** Program Home, Overview, Projects, Research Results, Supplemental Projects, Events, Trainings, Contacts, Committees, Announcements, Links
- **Research Results** (`.../113080/results`):
  - Tabs: **Results**, **Support**, **Upcoming**, **Popular Downloads**
  - Filters: **All**, **Base Funded**, **Supplemental**. Use **All**.
  - Columns: Access, Product ID, Type, Name, CAT, IMP. TYPE, Comp. Status
  - The pager showed "1–10 of 150" (expected Results count at the time of the screenshot; re-verify). Set the rows-per-page selector to its maximum.
  - **There is a download/export icon next to the search box.** Try it first to get the catalog (see 4.1).
  - **Access ✓** means entitled. **Blank** means log the item as `no_access`; do not attempt the download.
- **Scope order:** Program 228 first. After the user approves, extend to other programs the account can access (`/research/programs/<id>`). Each program gets its own `P<number>_<name>/` folder.
- **Item detail pages:** Expect a product page with a download button. Capture the abstract or summary into `catalog.csv` (`notes`) or a sidecar `{item_id}.meta.json`.
- **Do not crawl:** the cart or checkout, account settings, external links, or event registration forms.

---

## 8. Generalization (any source)

Keep the core separate from site-specific logic:

```
knowledge-extractor/
├── prd.md
├── src/
│   ├── core/          # catalog.py, downloader.py, organizer.py, readme_gen.py, ratelimit.py
│   ├── adapters/
│   │   ├── base.py    # current interface: source check
│   │   ├── epri.py
│   │   └── local_folder.py
│   └── cli.py         # current local-folder write check
├── output/            # git-ignored
├── .auth/             # storageState, git-ignored
└── .gitignore
```

See the [new-source guide](docs/new-sources.md) for CEATI, other websites,
and local folders. The shared audit, catalog schema, and verifier are
site-independent; automated discovery and site-specific download adapters
are not available for arbitrary websites.

---

## 9. Acceptance criteria

- [ ] Phase 0 report is produced, and the run stops cleanly if the tools are unavailable or the account is not logged in.
- [ ] Catalog product IDs agree with the unique IDs and totals for each listing crawled; file counts are reported separately.
- [ ] Every catalog row has exactly one status from the fixed vocabulary.
- [ ] Killing the process mid-run and restarting it produces no duplicate downloads and loses no progress.
- [ ] Every downloaded file passes size, type, and hash checks; none are HTML error pages.
- [ ] Every folder has an auto-generated README, and the root README shows overall counts and run history.
- [ ] No credentials appear in the repo or the logs, and no restricted content was accessed.

---

## 10. Reporting after each run (`STATUS.md` and the chat)

- Totals by status and by section
- Items downloaded this run (newest 20)
- Failures and their reasons
- Rate-limit events, earliest permitted retry, and first unresolved item
- Recommended next action (resume, extend scope, or needs user)
