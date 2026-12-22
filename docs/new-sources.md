# Other websites and local folders

The reusable workflow is **inventory → catalog → authorized acquisition →
verification → local checkpoint → audit**. Source adapters should interpret
the source, not own the catalog schema, file checks, or naming rules.

## CEATI or another website

1. Open the official site with an authorized account and inspect one
   known accessible item and one restricted item. Find the native export
   and totals, then record which controls actually prove entitlement.
2. Pick a stable source slug (`ceati`, for example) and store its data
   under `output/<source>/`. Keep each collection in its own subtree. Use
   stable product IDs and prefer asset IDs scoped by collection and section
   so two programs can share the same product without a row collision.
3. Define the site's notice, login, and rate-limit behavior from what is
   actually displayed. Do not apply EPRI terms to another site or assume
   its daily limit is 24 hours. Record source-specific stops and retry times
   in the local status/log; the audit's `--record-daily-limit` option is
   only for a site notice that explicitly requests a 24-hour pause.
4. Build a catalog using the [PRD](../prd.md) schema (section 4.3).
   Validate a small batch through official controls before increasing the
   batch size. Use the shared verifier and run
   `python -m src.core.audit output/<source>` on the resulting catalog.
5. For repeat use, add code under `src/adapters/` for listing and detail
   parsing, access classification, and the official download UI. Keep
   authentication, acknowledgements and account-level limits explicit.
   Test with offline sanitized fixtures, never account pages or files.
   Adding an adapter is future work; an arbitrary URL is not automatically
   supported by the current CLI.

## Local or network folder

Use `python -m src.cli extract --source "<folder>" --phase check` to test
readability and an output location. Inventory the source read-only and
copy, never move or delete, the originals. Build a per-source catalog and
use the shared verification and audit commands for supported native file
formats. No browser, notice, or website cooldown is involved. The current
CLI implements the check, not a recursive copy.
