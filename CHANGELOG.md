# Changelog

## v1.0.0 (2026-12-04)

First public release. Schema `licensa.inventory.v1`.

- Counts files and physical lines for 39 language labels.
- Flags test candidates by file or directory name, and build files by name.
- Skips hidden entries, symlinks, binary files, other filesystems and vendored directories.
- Hard limits on entries, depth, bytes and time, with `status: partial` when hit.
