# runtime

## Description

This repository hosts version releases of the runtime native shared library (.so file).

Each version corresponds to a Release, uploaded as split parts to work around the platform's single-file size limit. After downloading, merge the parts to obtain the complete `runtime.zip`, then extract to get `runtime.so`.

## Repository Structure

```
runtime/
├── AGENTS.md        # Workflow and release conventions (for agents)
├── README.md        # Chinese documentation
├── README.en.md     # English documentation
└── LICENSE          # License
```

The native library files are not stored directly in the repository; they are distributed via Releases.

## Download Guide

### 1. Get the split parts

Go to the [Releases page](https://gitee.com/wisebreeze/runtime/releases), select the target version, and download all `runtime.zip.NNN` part files.

Due to the 100MB single-file limit, `runtime.zip` is split into multiple parts:

| File | Size |
|------|------|
| `runtime.zip.000` | ≤ 50 MB |
| `runtime.zip.001` | ≤ 50 MB |
| `runtime.zip.002` | remaining part |

### 2. Merge the parts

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

### 3. Extract

Extract the merged `runtime.zip` to obtain `runtime.so`.

## File Description

| File | Description |
|------|-------------|
| `runtime.so` | Native shared library (AArch64 ELF, ET_DYN type) |
| `runtime.zip` | Archive containing `runtime.so` |
| `runtime.zip.NNN` | Split parts (when zip exceeds 100MB) |

## Versioning

- **Stable release**: Both Tag and Release name are the pure version number, e.g., `1.26.70.3`
- **Preview release**: Tag is the version number; Release name appends `(Preview)`, e.g., `1.27.0.20 (Preview)`
- Version numbers do not include architecture suffixes (e.g., v8a); only the pure version number is used

## Verification

Each Release description contains the following verification details to check file integrity after download:

- File sizes of `runtime.so` and `runtime.zip`
- MD5 checksum of `runtime.zip`
- Architecture info (AArch64)
- ELF type (ET_DYN)

## License

See the [LICENSE](LICENSE) file for details.
