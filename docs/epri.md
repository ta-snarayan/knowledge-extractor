# EPRI: signed-in browser runbook

## Start or resume

1. Choose the program's official URL, for example
   [Program 228](https://www.epri.com/research/programs/113080). The URL ID
   (`113080`) and displayed program number (`228`) are different. For other
   programs, use the URL and name observed in the program selector.
2. Before any download, read `output/epri/_catalog/STATUS.md` and run
   `python -m src.core.audit output/epri` if a catalog exists. An exit of `2`
   means stop until the printed UTC time. Check recent browser downloads
   for known pending IDs before reattempting. Keep the same local catalog
   and log across programs if they use the same EPRI account. A new clone
   cannot know about a prior cooldown unless its local log was restored.
3. Reuse a signed-in browser. If the page says **Log In To Access**, have
   the operator sign in manually and return to a known entitled detail
   page. Verify the live **Download** control; a cached listing checkmark or
   a headless session alone does not prove current access.

## Reconcile the listing

- In **Research Results**, use funding **All**, export the Results table,
  and save the native export under the local `raw_exports/`. Keep any
  observed Access data separately if the export omits that column.
- Set the pager to the largest page size and capture every page. Compare
  unique IDs across the export, listing, and catalog. Classify software and
  other formats rather than assuming every product is a PDF.
- Inventory **Support**, **Upcoming**, **Popular Downloads**, supplemental
  projects and other in-scope sidebar sections separately. Deduplicate by
  product ID across those views and by SHA-256 after verifying assets.
  A blank Access cell is not a download candidate; lack of an Access column
  is unknown, not entitlement.
- Review counts and scope with the operator before starting bulk downloads.
  Keep work scoped to the approved program and use newest first after any
  interrupted item.

## Download and verify

1. Open one pending, entitled detail page and wait for it to settle. Use
   the official control for the desired format. Run one download at a time,
   with 1–3 seconds between navigations and 3–8 seconds between completed
   downloads. Small batches make it easy to reconcile and stop promptly.
2. If EPRI shows an export-control acknowledgement, compare the complete
   heading and obligations against the operator-approved text, and verify
   the displayed product ID. Product title/date/size may vary; the terms
   must not. If the operator authorized this exact acknowledgement for the
   program, accept matching notices without asking each time. This repo
   does not grant permission, establish compliance, or authorize changed
   terms, personal declarations, payments or unknown dialogs.
3. Wait for the progress indicator to finish and the expected file to
   arrive in Downloads. The modal closing or a browser tool not reporting
   a download event proves neither success nor failure. Check the disk
   before retrying to avoid using another attempt.
4. Use `src.core.downloader.validate_file` and `save_verified` to verify
   type, readability (for PDFs), size, and SHA-256; do not bypass encryption
   or DRM. Save without overwriting, record the relative path, byte count,
   digest, attempt and timestamp, and persist the catalog before moving on.
   If the operator asked to clean Downloads, compare the browser file with
   the verified output copy first; remove only the exact duplicate.
5. Run the audit at batch boundaries. For the existing Program 228 Results
   layout, regenerate the inventory with `python -m src.core.readme_gen`.
   Other programs can use the same catalog and audit, but need their own
   inventory rendering until the existing renderer supports them.

Use the signed-in browser workflow for live catalog updates. The legacy
`python -m src.adapters.epri` command assumes specific Program 228 exports
and saved auth. It is not a resume command: re-resolving an item with a
provisional sibling row can replace an already verified catalog entry.

## Stop conditions

| Signal | Action |
| --- | --- |
| **Download Limit Safeguard** asking for 24 hours | Stop downloads immediately. Run `python -m src.core.audit output/epri --record-daily-limit <PRODUCT_ID>` once, using the item where the banner appeared. Record that item, the first unresolved item, and the printed retry time in the local status. Do not record again on routine resume checks. |
| HTTP 429/503 or transient "too many requests" | Respect `Retry-After` or the longer site instruction. Without one, back off per the PRD; stop and record a local handoff if it persists. Do not substitute those short backoffs for the daily safeguard. |
| Sign-out, blank detail, or network errors | Reconcile any files that already landed. Confirm sign-in or verify a previously working page before proceeding; don't turn an interrupted session into a permanent access classification. |
| New notice, paywall, or different file formats | Leave unfamiliar terms and payment controls alone. Record the item and what needs review. |

At resume, audit again, check for late arrivals on disk, and restart with
the oldest outstanding interruption in the status file. Verified catalog
rows do not get downloaded again.
