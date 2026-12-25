# runtime

## 介绍

本仓库用于托管 runtime 原生共享库（.so 文件）的各版本发布。

每个版本对应一个 Release，提供两种下载方式：

- **增量获取（推荐）**：下载约 2 MB 的 `runtime.delta.zip`，将其中变化的 ELF 片段覆盖到同版本原版 APK 内的 `runtime.so`，无需下载完整库。
- **完整分片（回退）**：合并 `runtime.zip.NNN` 分片得到 `runtime.zip`，解压得到 `runtime.so`。

分片文件保留不动，作为兼容与回退方案。

## 仓库结构

```
runtime/
├── AGENTS.md                       # 工作流程与发布规范（供 Agent 参考）
├── README.md                       # 英文说明
├── README.zh.md                    # 中文说明
├── tools/
│   ├── extract_runtime_delta.py    # 从改版 runtime.so 生成 runtime.delta.zip
│   └── apply_runtime_delta.py      # 以原版 runtime.so 为基线应用并校验增量包
└── LICENSE
```

原生库文件不直接存放在仓库中，而是通过 Release 分发。

## 下载说明

### 方式一：增量获取（推荐）

1. 在目标版本的 Release 页面下载 `runtime.delta.zip`。
2. 从同版本原版游戏 APK（`config.arm64_v8a.apk`）中取出 `lib/arm64-v8a/libminecraftpe.so` 作为基线 `runtime.so`。
3. 按 `manifest.json` 中每个片段的 `offset` 覆盖到基线文件，校验结果 SHA-256 与 `result.sha256` 一致。

增量包与特定版本的原版 SO 绑定，应用前须核对基线 SHA-256 与 `target.sha256` 一致；版本不匹配会得到损坏的库。微风启动器会自动完成该流程，并在增量不可用时回退完整分片。

### 方式二：完整分片（回退）

#### 1. 获取分片文件

前往仓库的 [Releases 页面](https://github.com/wisebreeze/runtime/releases)，选择目标版本，下载全部 `runtime.zip.NNN` 分片文件。

由于单文件 100MB 限制，`runtime.zip` 会被切分为多个分片：

| 文件 | 大小 |
|------|------|
| `runtime.zip.000` | ≤ 50 MB |
| `runtime.zip.001` | ≤ 50 MB |
| `runtime.zip.002` | 剩余部分 |

#### 2. 合并分片

下载全部分片后，按以下方式合并还原 `runtime.zip`：

##### Linux / macOS

```bash
cat runtime.zip.000 runtime.zip.001 runtime.zip.002 > runtime.zip
```

##### Windows (CMD)

```cmd
copy /b runtime.zip.000+runtime.zip.001+runtime.zip.002 runtime.zip
```

##### Windows (PowerShell)

```powershell
Get-Content runtime.zip.000, runtime.zip.001, runtime.zip.002 -AsByteStream | Set-Content runtime.zip -AsByteStream
```

#### 3. 解压

合并后解压 `runtime.zip` 即可获得 `runtime.so`。

## 文件说明

| 文件 | 说明 |
|------|------|
| `runtime.so` | 原生共享库（AArch64 ELF，ET_DYN 类型） |
| `runtime.zip` | 压缩包，内含 `runtime.so` |
| `runtime.zip.NNN` | 分片文件（当 zip 超过 100MB 时） |
| `runtime.delta.zip` | 增量包，含 `manifest.json` 与变化的 ELF 片段 |

## 版本规范

- **正式版**：Tag 和 Release 名称均为纯版本号，如 `1.26.70.3`
- **预览版**：Tag 为版本号，Release 名称追加 `(Preview)`，如 `1.27.0.20 (Preview)`
- 版本号不含架构后缀（如 v8a 等），仅保留纯版本号

## 校验

每个 Release 描述中包含以下校验信息，下载后可据此验证文件完整性：

- `runtime.so` 和 `runtime.zip` 的文件大小
- `runtime.zip` 的 MD5 值
- `runtime.delta.zip` 大小与 MD5、`runtime.so` 的 SHA-256 与基线 SHA-256（增量获取用）
- 架构信息（AArch64）
- ELF 类型（ET_DYN）

## 许可证

详见 [LICENSE](LICENSE) 文件。
