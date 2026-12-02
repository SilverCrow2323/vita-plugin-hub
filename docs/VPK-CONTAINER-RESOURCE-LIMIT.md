# VPK Container Resource Budget

VitaPluginHub's VPK verifier now checks the archive's physical file size before constructing a ZIP reader or loading its central directory. The default container ceiling is 128 MiB, independent of the existing entry-count, per-entry expanded-size, total expanded-size and compression-ratio limits.

This prevents a malformed or oversized package from forcing unbounded central-directory parsing before the existing ZIP entry checks can run. Callers may lower the ceiling for tests or constrained workflows; they should not raise it without a device memory budget and regression evidence.

The host regression uses a deliberately tiny limit and confirms rejection occurs before ZIP parsing. It does not install a VPK on PS Vita or validate VitaSDK runtime behavior.
