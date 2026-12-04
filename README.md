# Licensa inventory

A single-file, offline script that counts files and lines per language in a local copy of a codebase. It prints a short JSON report your CTO can read before deciding to share it.

It is the first step of [Licensa](https://licensa.co), which licenses European companies' source code, non-exclusively, to AI labs. Counts are enough to give a first estimate. No code leaves your company at this stage.

## What it never does

- No network access, no upload, no telemetry.
- No execution of your code: no build, no tests, no child process.
- No reading of version-control history.
- No file names, paths, identifiers or code excerpts in the output. Only counts and fixed labels.

These rules are enforced by the [tests](tests/test_inventory.py): the script may only import `json`, `os`, `stat`, `sys` and `time`, a fake secret placed in the scanned code must not appear in the output, and any socket opened during a scan fails the test.

## Run it

Python 3.8 or later, Linux or macOS (CI tests 3.10 to 3.13). No dependency. Use a local copy of the code, not your production checkout.

```sh
curl -LO https://github.com/licensa-co/inventory/releases/latest/download/inventory.py
curl -LO https://github.com/licensa-co/inventory/releases/latest/download/SHA256SUMS
shasum -a 256 -c SHA256SUMS
python3 -I -S inventory.py /absolute/path/to/local/copy > licensa-inventory.json
```

`-I -S` runs Python in isolated mode, without site packages or environment variables.

To check that the release file was built by this repository's CI and not modified since:

```sh
gh attestation verify inventory.py --repo licensa-co/inventory
```

## What you get

```json
{
  "schema": "licensa.inventory.v1",
  "status": "complete",
  "method": "physical_lines_including_blank_and_comments",
  "languages": {
    "java": { "files": 4210, "lines": 1204331 },
    "sql": { "files": 310, "lines": 88410 }
  },
  "totals": { "files": 4520, "lines": 1292741 },
  "test_candidates": { "files": 612, "method": "file_or_directory_name_only" },
  "build_files": { "maven": 3 },
  "history": "not_read",
  "execution": "none",
  "network": "none",
  "skipped": { "excluded_dirs": 12, "hidden": 40, "links_or_special": 0, "too_large": 0,
               "binary": 3, "unreadable_or_changed": 0, "other_files": 815, "depth_limit": 0 },
  "limits": { "entries": 500000, "depth": 40, "bytes_per_file": 16777216,
              "total_bytes": 17179869184, "seconds": 900 },
  "stop_reason": null
}
```

## How it counts

| Item | Rule |
|---|---|
| Languages | By file extension, from a fixed list in the script |
| Lines | Physical lines, blank lines and comments included |
| Tests | Files named `test_*`, `*_test`, `*.spec` and so on, or under a `test`, `tests`, `spec` directory. Name only, content is never read |
| Skipped | Hidden files and directories, symlinks, other filesystems, binary files, files over 16 MB, and vendored or generated directories (`node_modules`, `vendor`, `build`, `dist`, `target` and similar) |
| Limits | 500,000 entries, depth 40, 16 GB read, 15 minutes. If a limit is hit, `status` is `partial` |

## Then

Review the JSON. If you are comfortable with it, submit it on [licensa.co/submit](https://licensa.co/submit/) with the mutual NDA and a short description of your software. Nothing is shared with a buyer without your written approval.

## Development

```sh
python3 -m unittest -v
```

The script has no dependency and must stay that way. See [SECURITY.md](SECURITY.md) to report a problem.

## License

[MIT](LICENSE). Licensa is a trade name of Bikito, Saint-Ouen-sur-Seine, France.
