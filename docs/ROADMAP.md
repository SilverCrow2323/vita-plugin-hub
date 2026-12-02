# Roadmap — VitaPluginHub

## Phase 1 — Catalogue and provenance
- [x] Offline catalogue with distinct taiHEN and Adrenaline/PSP domains.
- [x] Validate required metadata, plugin IDs, provenance, dependencies and schema.
- [ ] Complete upstream-by-upstream license, compatibility and dependency review.

## Phase 2 — Read-only device inspection
- [x] Inspect taiHEN configuration and report missing files.
- [x] Inspect Adrenaline plugin lists.
- [x] Back up available taiHEN and Ensō configuration files.
- [ ] Validate backup restoration and inspection on a physical Vita without applying writes.

## Phase 3 — Guarded downloads and package integrity
- [x] HTTPS release lookup, certificate validation, origin checks, bounded downloads and SHA-256 verification when available.
- [x] VPK identity, SFO, required-file, ZIP path, compression, size and JSON catalogue checks.
- [x] Reject symlinked and special-file VPK inputs and members.
- [ ] Add end-to-end download tests against representative upstream release assets.

## Phase 4 — Installation research
- [ ] Review each plugin's installation domain, target, taiHEN section, dependencies and conflicts.
- [ ] Define backup/rollback and uninstall mapping per plugin.
- [ ] Keep installation disabled until a separate reviewed design and hardware test plan is approved.

## Phase 5 — Release qualification
- [ ] Pass catalog, host, VPK and VitaSDK CI.
- [ ] Test install, launch, navigation and read-only behavior on PS Vita 1000 and PSTV where available.
- [ ] Record artifact SHA-256 and manual compatibility evidence.
- [ ] Assign stable version only after approval; do not infer a release bump from a source-only PR.
