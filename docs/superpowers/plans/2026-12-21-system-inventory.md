# System Inventory Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Discover installed software and reported Linux identities locally and export only reviewed portable selections.

**Architecture:** Separate descriptive system facts from authorization to modify a host. Query installed records with fixed arguments, normalize into a bounded JSON document and validate again at import. Keep raw data in browser memory.

**Tech Stack:** Python 3.10+ standard library, vanilla JS, unittest, Node and browser checks.

**Spec:** Phase 1 Automatic Application Detection, supplied in Pasted text.txt. The acceptance criteria below include distribution flavors.

## Global Constraints

- Work on feature/system-inventory only. No push, merge or release.
- No sudo, package changes, refresh, network, shell commands from data, identity collection or implicit exports.
- Keep existing profile v1, 512 entries and 64 KiB per file. Preserve translation and host transaction safeguards.
- Support scan, --json, --all, --apps-only, --manager, --export and --help. The static browser imports a user-selected JSON file only.

## Review Focus

- Missing flavor metadata stays unknown even if the desktop resembles a known spin.
- RPM shared by two managers must not imply the wrong package source.
- Manual libraries remain distinct from applications.
- Malformed, timed-out or missing sources cannot erase other successful results.
- Forged portable IDs, oversized inputs and markup must never reach a profile or executable UI.

---

### Task 1. System facts
- [ ] Add tests/test_inventory.py cases for unknown derivatives, VARIANT_ID, ID_LIKE, WSL, containers and absent data. Assert desktop alone never changes the distro.
- [ ] Run python -m unittest discover -s tests -p test_inventory.py and observe missing facts.
- [ ] Add system_info() in distrobridge/host.py returning allowlisted metadata. Integrate with detect in distrobridge/cli.py without expanding transaction permissions.
- [ ] Run focused tests, then commit locally.

### Task 2. Installed records and export
- [ ] Add adapter fixtures in tests/test_inventory.py for apt, pacman, dnf, zypper, apk, flatpak and snap. Check reason, version, arch, duplicate handling, unknowns, bounded reads and partial failures. Add tests/test_scan.py for JSON, CSV, filters, completion and exclusive output.
- [ ] Run discovery for each file and verify missing functionality fails.
- [ ] Implement scan(manager=None) in distrobridge/inventory.py with fixed local queries, trusted resolution, timeouts, strict source-specific matches and evidence-based categories. Add versioned schema and document source errors.
- [ ] Connect scan to distrobridge/cli.py. Keep summary separate from machine output. Reuse profiles.export_parts for selected IDs, test 513 entries and profile round trip.
- [ ] Run the full unittest suite and a read-only Linux smoke test where available. Commit locally.

### Task 3. Static inventory view
- [ ] Write tests in distrobridge-web/planner.test.cjs and browser.mjs for invalid and oversized imports, wrong mappings, selection, profile splitting, offline use and responsive layout. Verify failures.
- [ ] Add inventory validation and profile generation in distrobridge-web/inventory.js. Use the shared catalog index and treat all values as data.
- [ ] Wire page.html, app.js, style.css and build.py. Use the existing Operate interface, show CLI instructions and system facts, search, source and recognition filters, separate unmapped records and accessible selection. No raw persistence, URLs or command execution.
- [ ] Rebuild DistroBridge.html. Test browser light/dark, keyboard, phone and desktop. Read exported selections through profiles.load. Commit locally.

### Task 4. Verification and documentation
- [ ] Update README.md, docs/USAGE.md, docs/LIMITATIONS.md, SECURITY.md and CHANGELOG.md. Explain manual binaries, AppImages, incomplete metadata and local privacy.
- [ ] Run python -m unittest discover -s tests, node --test distrobridge-web/planner.test.cjs, python tools/build.py, python distrobridge-web/build.py, python distrobridge-web/check.py and browser.mjs. Record actual results and any blocked checks.
- [ ] Review git diff and commit local documentation only. No remote operations.
