---
name: inventory-source
description: Reconciles listings, native exports, and access evidence into the Knowledge Extractor catalog. Use for a new source, EPRI program, CEATI collection, tab, or folder, or when asked what is available, missing, or in scope. Does not download research assets.
---

# Inventory a source

**Input:** the official source URL or local folder, the collection and sections
in scope, and any saved export or catalog. **Output:** a local catalog and a
scope report that separates product listings from resolved files.

Read [AGENTS.md](../../../AGENTS.md), the [PRD](../../../prd.md), and either
the [EPRI runbook](../../../docs/epri.md) or the
[new-source guide](../../../docs/new-sources.md).

1. **Check previous work.** If a local catalog exists, check its status and
   run log, then run `python -m src.core.audit <source-output-root>`. Keep
   verified rows intact and report audit failures before updating them. If
   a cooldown is active, use saved evidence; don't initiate any downloads,
   including new listing exports.
2. **Pick an approved way to observe the source.** Prefer a supplied native
   export. For live web listings, use the authorized signed-in browser with
   Playwright or another browser tool if it can see the existing tab. Use
   desktop computer use for a session or UI that only exists in the desktop
   browser. Stay with the selected UI tool; have the operator sign in
   manually if needed. For a local folder, inventory it read-only without
   using a browser.
3. **Capture the inventory.** Prefer the site's official metadata export;
   save it under the local `_catalog/raw_exports/` with a timestamp. Record
   the filters, table totals, pagination, and access markers (which may
   be missing from the export). If there's no export, read every page of the
   in-scope listing. Use observed product IDs and stable URLs without
   credentials or session tokens. If the listing doesn't expose a stable
   identifier or a total, report that limitation rather than claiming exact
   coverage.
4. **Reconcile and checkpoint.** Compare sets of product IDs in the same
   scope, not the raw row counts. Track overlapping tabs and supplemental
   material separately; count a repeated ID once per relevant collection.
   Keep one row per resolved asset or an unresolved placeholder until the
   detail is known. Don't treat missing access information as entitlement,
   an unknown file as unavailable, or a listed file as downloaded. Follow the
   catalog schema and don't overwrite verified rows during a refresh.
5. **Hand off.** Report source totals and distinct catalogued IDs, gaps or
   overlapping tabs, verified products and files (if any), and unresolved
   access or attachment questions. Update the local status. Stop at the
   inventory unless acquisition is also authorized for this scope; use
   [collect-source-assets](../collect-source-assets/SKILL.md) for that step.

For example, 120 listing IDs can map to 122 catalog rows if two products have
alternate versions. If there are 18 validated files for 16 IDs, report both
counts; don't call the remaining listing rows downloaded.
