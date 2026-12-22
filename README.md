# Knowledge Extractor

Inventory material you are authorized to access, save verified files locally,
and resume from a catalog instead of downloading everything again. The
end-to-end workflow uses a signed-in browser and local commands. There is
**no unattended website downloader** in this release.

## Quick start

1. Clone the repository and use Python 3.11 or newer:

   ```powershell
   git clone https://github.com/ta-snarayan/knowledge-extractor.git
   cd knowledge-extractor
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

### Prompt to give your agent

Open the cloned folder in your agent and sign into the source in your browser.
Replace the brackets and paste:

> Read `AGENTS.md`. Use `inventory-source` for [official collection URL and
> tabs], then `collect-source-assets` after I confirm the inventory. Use my
> signed-in browser, download only files I’m entitled to, and verify and
> checkpoint each file locally. Ask before accepting any notice I haven’t
> approved. If a limit appears, stop and report when and where to resume.

## Agent skills

The two project skills under `.github/skills/` follow the
[Agent Skills specification](https://agentskills.io/specification):

| Skill | Use it to |
| --- | --- |
| [`/inventory-source`](.github/skills/inventory-source/SKILL.md) | Export and reconcile a new collection, tab, or source without downloading its research assets. |
| [`/collect-source-assets`](.github/skills/collect-source-assets/SKILL.md) | Download an approved batch, recover existing files, or audit and resume a sweep. |

In VS Code with Copilot, open the repository root and check **Chat: Open
Customizations** to see project skills. For an agent that doesn't discover
`.github/skills/`, point it at the appropriate `SKILL.md` or configure its
project skill location as supported by that client. Both workflows can use
Playwright, other browser tools, or desktop computer use; neither requires
an agent plugin or grants access to a browser or account.

Like [Zotero](https://www.zotero.org/support/adding_items_to_zotero), this
workflow separates item metadata from file attachments. Like
[Browsertrix](https://docs.browsertrix.com/user-guide/concepts/), it
explicitly defines collection boundaries.
Unlike a web archive crawler, this project keeps verified native files and a
local catalog. [Playwright download events](https://playwright.dev/docs/downloads)
are useful when the browser tool exposes them; the saved file is what
counts. For driver-specific guidance, use the
[official Playwright CLI skill](https://github.com/microsoft/playwright-cli/tree/main/skills/playwright-cli)
rather than adding another workflow skill here. These are references, not
additional dependencies.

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

## Contributing

The [test workflow](.github/workflows/tests.yml) runs the offline suite on
Windows and Linux without a browser session. Use synthetic fixtures for
pull requests and keep member content, catalog exports, and auth state out
of issues, pull requests, and logs.
