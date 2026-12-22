---
name: collect-source-assets
description: Acquires authorized Knowledge Extractor assets through the existing browser and verifies and checkpoints each file locally. Use to download a catalogued batch, recover browser leftovers, resume after a rate limit or interruption, or audit and hand off an existing sweep.
---

# Collect or resume source assets

**Input:** an approved source and collection, the catalog, and a writable
local output root. **Output:** verified local files with durable catalog
entries and a handoff that says exactly where to resume.

Read [AGENTS.md](../../../AGENTS.md), then the appropriate
[EPRI runbook](../../../docs/epri.md) or [new-source guide](../../../docs/new-sources.md).
If the scope is not inventoried, start with
[inventory-source](../inventory-source/SKILL.md).

1. **Do a local preflight.** Read `_catalog/STATUS.md`, `catalog.csv`, and
   `run_log.jsonl`. Run `python -m src.core.audit <source-output-root>`.
   Exit `1` means audit failure; fix or report it before acquiring more.
   Exit `2` means an active cooldown: no downloads or test clicks until the
   deadline, including in other collections under the same account. Check
   the status file for any additional source-specific stop conditions.
   During a pause, skip browser acquisition; only reconcile existing local
   files and report. For a read-only audit, report without altering the
   browser, catalog, or files.
2. **Recover before retrying.** Check the configured browser download folder
   and local staging only for known pending IDs and expected files. Recover
   files with enough evidence to identify the correct item and asset.
   Compare size and SHA-256 with any saved copies, and retain distinct
   versions. Keep unrelated or uncertain files untouched. Choose the first
   unresolved eligible item from the checkpoint, then newest first within
   the approved scope. Skip verified downloads.
3. **Use one authorized UI.** Confirm current access on a known entitled
   detail page in the existing browser. Use Playwright or a browser tool
   for visible controls, or desktop computer use for an existing browser
   that only the desktop tool can reach. Let the operator handle sign-in.
   For local folders, copy from the read-only source. Don't substitute
   hidden endpoints, another account, or a new session to work around a
   restriction.
4. **Acquire one file at a time.** Use the official control and the site's
   pacing rules. If there is an acknowledgement, compare the heading and
   full terms with the operator-approved text, and match the item identity.
   Accept without another prompt only when the operator explicitly approved
   that exact notice for this scope. Pause for changed terms, unresolved
   access, personal declarations, or payment. Stop immediately on a daily
   limit and use the source runbook to record the observed retry window.
5. **Verify the actual file.** If the browser tool exposes a Playwright
   download event, begin waiting before the action that triggers the file,
   then use `saveAs` or the binding's equivalent into local staging before
   the context ends. If the browser manages the file itself, wait for
   completion and check the actual browser download location. A vanished
   dialog or a missing tool event isn't proof either way. Check the disk
   before retrying, and don't advance until the file or failure is
   accounted for.
6. **Persist before advancing.** Use `validate_file` and `save_verified` in
   `src.core.downloader` for supported formats; ensure the destination
   matches the verified bytes. Preserve earlier versions. Update the
   catalog atomically with format, relative path, bytes, SHA-256, and
   attempt metadata, then append the local run log. Mark `downloaded` only
   after verification. Only remove an exact duplicate in Downloads after
   operator approval and confirmation of the durable output and catalog.
7. **Leave a checkpoint.** Rerun the audit and regenerate supported
   indexes. Check for untracked files in the scoped output; the audit
   verifies catalog references but doesn't discover files that aren't
   listed. Report verified files and distinct products, gaps and reasons,
   the last verified item, the first unresolved item, and any retry time
   with its time zone. Keep captures, files, logs, and browser state local.
