# runtime

## Description

This repository hosts version releases of the runtime native shared library (.so file).

Each version corresponds to a Release. Two download paths are published side by side:

- **Incremental (recommended)**: download `runtime.delta.zip` (~2 MB) and overlay its changed ELF regions onto the stock `runtime.so` from the game APK. No full library download.
- **Full split parts (fallback)**: merge `runtime.zip.NNN` parts to obtain `runtime.zip`, then extract `runtime.so`.

The split parts are kept for compatibility and as a fallback; they are not removed.

## Repository Structure

```
runtime/
├── AGENTS.md                       # Workflow and release conventions (for agents)
├── README.md                       # English documentation
├── README.zh.md                    # Chinese documentation
├── tools/
│   ├── extract_runtime_delta.py    # Build runtime.delta.zip from a modified runtime.so
│   └── apply_runtime_delta.py      # Apply and verify a delta against a stock runtime.so
└── LICENSE
```

The native library files are not stored directly in the repository; they are distributed via Releases.

## Download Guide

### Option A: Incremental delta (recommended)

1. Download `runtime.delta.zip` for the target version from the Release page.
2. Extract `lib/arm64-v8a/libminecraftpe.so` from the same version's original game APK (`config.arm64_v8a.apk`) as the baseline `runtime.so`.
3. Overlay each chunk in `manifest.json` at its absolute `offset` onto the baseline, then verify the result SHA-256 equals `result.sha256`.

Note: the delta is bound to the exact version's stock SO. Verify the baseline SHA-256 against `target.sha256` before applying; a mismatched baseline will produce a broken library. BreezeLauncher performs this automatically and falls back to the full split parts when the delta is unavailable.

### Option B: Full split parts (fallback)

#### 1. Get the split parts

Go to the [Releases page](https://github.com/wisebreeze/runtime/releases), select the target version, and download all `runtime.zip.NNN` part files.

Due to the 100MB single-file limit, `runtime.zip` is split into multiple parts:

| File | Size |
|------|------|
| `runtime.zip.000` | ≤ 50 MB |
| `runtime.zip.001` | ≤ 50 MB |
| `runtime.zip.002` | remaining part |

#### 2. Merge the parts

After downloading all parts, merge them to restore `runtime.zip`:

#### Linux / macOS

```bash
cat runtime.zip.000 runtime.zip.001 runtime.zip.002 > runtime.zip
```

#### Windows (CMD)

```cmd
copy /b runtime.zip.000+runtime.zip.001+runtime.zip.002 runtime.zip
```

#### Windows (PowerShell)

```powershell
Get-Content runtime.zip.000, runtime.zip.001, runtime.zip.002 -AsByteStream | Set-Content runtime.zip -AsByteStream
```

#### 3. Extract

Extract the merged `runtime.zip` to obtain `runtime.so`.

## File Description

| File | Description |
|------|-------------|
| `runtime.so` | Native shared library (AArch64 ELF, ET_DYN type) |
| `runtime.zip` | Archive containing `runtime.so` |
| `runtime.zip.NNN` | Split parts (when zip exceeds 100MB) |
| `runtime.delta.zip` | Incremental overlay: `manifest.json` + changed ELF chunks |

## Versioning

- **Stable release**: Both Tag and Release name are the pure version number, e.g., `1.26.70.3`
- **Preview release**: Tag is the version number; Release name appends `(Preview)`, e.g., `1.27.0.20 (Preview)`
- Version numbers do not include architecture suffixes (e.g., v8a); only the pure version number is used

## Verification

Each Release description contains the following verification details to check file integrity after download:

- File sizes of `runtime.so` and `runtime.zip`
- MD5 checksum of `runtime.zip`
- `runtime.delta.zip` size and MD5, `runtime.so` SHA-256 and baseline SHA-256 (for incremental download)
- Architecture info (AArch64)
- ELF type (ET_DYN)

## License

See the [LICENSE](LICENSE) file for details.
