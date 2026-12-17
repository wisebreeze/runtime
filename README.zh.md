# runtime

## 介绍

本仓库用于托管 runtime 原生共享库（.so 文件）的各版本发布。

每个版本对应一个 Release，通过分片方式上传以规避平台单文件大小限制。下载后合并分片即可获得完整的 `runtime.zip`，解压得到 `runtime.so`。

## 仓库结构

```
runtime/
├── AGENTS.md        # 工作流程与发布规范（供 Agent 参考）
├── README.md        # 英文说明
├── README.zh.md     # 中文说明
└── LICENSE          # 许可证
```

原生库文件不直接存放在仓库中，而是通过 Release 分发。

## 下载说明

### 1. 获取分片文件

前往仓库的 [Releases 页面](https://gitee.com/wisebreeze/runtime/releases)，选择目标版本，下载全部 `runtime.zip.NNN` 分片文件。

由于单文件 100MB 限制，`runtime.zip` 会被切分为多个分片：

| 文件 | 大小 |
|------|------|
| `runtime.zip.000` | ≤ 50 MB |
| `runtime.zip.001` | ≤ 50 MB |
| `runtime.zip.002` | 剩余部分 |

### 2. 合并分片

下载全部分片后，按以下方式合并还原 `runtime.zip`：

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

### 3. 解压

合并后解压 `runtime.zip` 即可获得 `runtime.so`。

## 文件说明

| 文件 | 说明 |
|------|------|
| `runtime.so` | 原生共享库（AArch64 ELF，ET_DYN 类型） |
| `runtime.zip` | 压缩包，内含 `runtime.so` |
| `runtime.zip.NNN` | 分片文件（当 zip 超过 100MB 时） |

## 版本规范

- **正式版**：Tag 和 Release 名称均为纯版本号，如 `1.26.70.3`
- **预览版**：Tag 为版本号，Release 名称追加 `(Preview)`，如 `1.27.0.20 (Preview)`
- 版本号不含架构后缀（如 v8a 等），仅保留纯版本号

## 校验

每个 Release 描述中包含以下校验信息，下载后可据此验证文件完整性：

- `runtime.so` 和 `runtime.zip` 的文件大小
- `runtime.zip` 的 MD5 值
- 架构信息（AArch64）
- ELF 类型（ET_DYN）

## 许可证

详见 [LICENSE](LICENSE) 文件。
