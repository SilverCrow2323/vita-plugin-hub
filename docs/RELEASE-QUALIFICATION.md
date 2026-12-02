# VitaPluginHub — Release Qualification

## Product boundary

VitaPluginHub is a PS Vita VPK/catalog companion. It verifies source snapshots and the final VPK container; it is not an automatic plugin installer. Catalog entries and discovered plugins must retain explicit provenance, firmware requirements, licensing and install instructions.

## Automated acceptance

- Source snapshot hash and manifest match the reviewed upstream revision.
- VPK archive size, entry count, per-entry size, total expansion and compression ratio remain bounded.
- Archive paths reject traversal, backslashes, Unicode control/format/surrogate characters, duplicate/case-colliding names and special filesystem entries.
- PARAM.SFO structure and exact TITLE/TITLE_ID/APP_VER are verified.
- ICON0 PNG signature, IHDR length, CRC, dimensions and color/bit-depth/method fields are verified.
- plugins.json is valid JSON and cacert.pem contains a PEM certificate.
- The VPK build and independent verification tools pass.

## Vita acceptance

Record Vita model, firmware, VitaShell version, VPK SHA-256, source snapshot SHA-256 and plugin catalog revision. Verify install, LiveArea display, first launch, catalog browsing, detail/source links, offline behavior and clean uninstall. Confirm that no discovery-only or unlicensed binary is silently offered for installation.

## Release blockers

- Any source snapshot mismatch or missing provenance.
- VPK container budget, path, SFO or PNG validation failure.
- Missing certificate or malformed catalog.
- A plugin entry without source/license/firmware evidence.
- Missing physical Vita install and launch evidence.

## Target

Target artifact: VitaPluginHub VPK plus versioned source/catalog snapshot. Existing version remains unchanged. Build verification is not a public release; do not tag or publish until the physical Vita report and source-provenance review pass.
