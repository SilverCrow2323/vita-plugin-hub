# Project: VitaPluginHub

## Purpose
Provide an English, offline-first PS Vita / PlayStation TV catalogue and management companion for taiHEN and Adrenaline/PSP plugins.

## Scope and boundaries
The app owns catalogue presentation, upstream provenance, release lookup, guarded asset download, read-only taiHEN/Adrenaline inspection and timestamped configuration backups. Downloaded assets remain review-only. Automatic plugin installation, extraction, execution and removal are out of scope until each plugin has reviewed mappings, dependencies, conflicts, rollback and compatibility evidence.

## Targets
- PS Vita and PlayStation TV.
- Reference device: PS Vita OLED PCH-1000, firmware 3.65 Ensō; SD2Vita plus Sony Memory Card.
- English UI; title ID VPHB00001; source snapshot 0.2.1-rc.1.

## Architecture and dependencies
- Native C/VitaSDK application with libvita2d UI.
- Embedded source archive under .payload, restored by CI before build.
- Offline JSON plugin catalogue and schema.
- GitHub release lookup, HTTPS certificate validation and SHA-256 verification where upstream supplies a digest.
- Python standard-library catalog/VPK validation and host smoke tests.
- VitaSDK toolchain; libvita2d, curl, zlib, zstd and Vita system libraries.

## Safety and data boundaries
- taiHEN, Ensō, YAMT and Adrenaline are separate configuration domains.
- Plugin compatibility and dependency metadata are advisory until reviewed against upstream.
- No third-party plugin binary is treated as installable merely because it appears in the catalogue.
- VPK verification rejects unsafe paths, symlinks, special files, unsupported compression, duplicate JSON keys and over-budget payloads.

## Acceptance criteria
- Catalogue schema and provenance checks pass.
- Host smoke tests and VPK verifier tests pass.
- VitaSDK build produces VPHB00001 with APP_VER 00.21 and a verified package checksum.
- Physical Vita smoke test records firmware, model, install/launch result and read-only inspection behavior.
- Stable release remains blocked until device evidence and manual safety review are complete.

## Release target
VitaPluginHub VPK 0.2.1-rc.1 source snapshot; no stable VPK is declared until VitaSDK and physical-device gates pass.
