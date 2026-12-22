# Knowledge Extractor

Inventory material you are authorized to access, save verified files locally,
and resume from a catalog instead of downloading everything again. The
end-to-end workflow uses a signed-in browser and local commands. There is
**no unattended website downloader** in this release.

## Quick start

1. Clone the repository and use Python 3.11 or newer:

   ```powershell
   python -m venv .venv
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   .\.venv\Scripts\python.exe -m unittest discover -s tests
   ```

   On macOS/Linux, substitute `./.venv/bin/python` for the Windows executable.
2. Choose a source: [EPRI runbook](docs/epri.md) for Program 228 or another
   EPRI program; [new-source guide](docs/new-sources.md) for CEATI, other
   sites, and local folders. CEATI does not yet have a coded adapter.
3. Export or inventory the complete listing. Record one row per resolved
   asset, or a placeholder for an unresolved product. Compare distinct
   product IDs to the source total before downloading.
4. Use the site's official download buttons. Check the file on disk, verify
   it, and update the catalog before advancing. Do not count a successful
   button click as a successful download.
5. Audit before resuming and after every batch:

   ```powershell
   .\.venv\Scripts\python.exe -m src.core.audit output\epri
   ```

   Exit `0` means files passed the audit with no active daily cooldown;
   `1` means the audit failed; `2` means an active cooldown remains.
   This is a local command: it does not browse, download, or wait.

## Where things go

| Location | Purpose |
| --- | --- |
| [`AGENTS.md`](AGENTS.md) | Operational instructions for coding and browser agents |
| [`prd.md`](prd.md) | Workflow, catalog schema, and acceptance criteria |
| [`src/core/`](src/core/) | Catalog schema, file verification, naming, audit and cooldown, inventory generation |
| [`src/adapters/`](src/adapters/) | Site-specific discovery or local-folder checks |
| [`tests/`](tests/) | Offline tests; no sign-in or member content needed |
| `output/<source>/_catalog/` | Local catalog, raw exports, status and append-only run log |
| `output/<source>/programs/<program>/<section>/<year>/` | Local verified assets |

On a fresh clone, `output/` is empty or absent. Build or restore your own
catalog and log from an authorized local backup. Do not push downloads,
catalogs, screenshots, auth state, or logs. Preserve these locally across
sessions; otherwise the next run cannot tell what was verified or when a
cooldown ends.

The current Python CLI scaffolds a local-folder write check. The existing EPRI
detail collector and README generator are Program 228-specific; they are not
required for the signed-in browser workflow and do not automate downloads.
