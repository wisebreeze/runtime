# runtime 项目上下文

环境重置时读此文件；只记结论与坑，保持简短。

## 1. 总览

- 本仓库托管 Minecraft PE 的 pairip-free `runtime.so`（由普通版 APK 中的 `libminecraftpe.so` 提取并改名），通过 GitHub Release 分发，不入库二进制。
- Release tag = 纯版本号（如 `1.26.70.3`）；预览版 Release name 追加 `(Preview)`，tag 仍为纯版本号。版本号不含架构后缀。
- 消费端：BreezeLauncher `core/minecraft/PairipRuntimePatch.kt`，按 `releases/tags/<versionCode>` 查询并覆盖 `libminecraftpe.so`。

## 2. 发行版资源结构

**新版本只发布 `runtime.delta.zip`**；存量旧 Release 的 `runtime.zip.NNN` 分片保留不删，供旧版客户端兜底：

| 资源 | 说明 |
|---|---|
| `runtime.delta.zip` | 增量包：仅含差异 ELF 片段（约 2.2 MB），与同版本原版 so 基线配合还原完整 so |
| `runtime.zip.000` / `001` / `002` | 仅存量旧 Release 有；完整 `runtime.so` 的 50 MB 分片，不再上传新分片 |

Release body 必须包含解析用元数据（客户端正则依赖这些行）：

```
runtime.delta.zip MD5: <32hex>
runtime.delta.zip size: <N> bytes
runtime.so size: <N> bytes
runtime.so SHA256: <64hex>
runtime.so baseline SHA256: <64hex>   # 可选，仅持有原版 so 时填写
runtime.delta.zip version: <version>
```

存量带分片的旧 Release 仍保留 `runtime.zip MD5` 与 `runtime.zip 合并后大小/size` 行，供旧版客户端解析。

`runtime.delta.zip` 结构：`manifest.json`（`format: mcpe-so-chunk-patch-v1`、`target` / `result` 的 size 与 sha256、`chunks` 偏移/长度/哈希）+ `chunks/*.bin`。

## 3. 增量流程与阶段边界

- **当前阶段（已落地）**：客户端优先走增量路径 —— 下载 `runtime.delta.zip` → 从该版本原版 APK（`config.arm64_v8a.apk`）提取 `libminecraftpe.so` 作为基线 → 校验基线 size / SHA-256 → 按 `manifest.json` 偏移覆盖 11 个差异 ELF 片段 → 校验产物 SHA-256 == `result.sha256` → 安装。增量缺失、基线校验失败或应用失败时回退完整分片路径。
- **11 处差异 ELF 片段**（两版本已验证一致）：ELF header、Program header table、PH5、`.dynstr`、`.data`、`.dynsym`、`.gnu.version`、`.gnu.version_r`、`.rela.plt`、`.dynamic`、Section header table。
- **后续阶段**：已停止上传新分片，待旧版客户端占比足够低后再清理存量分片、旧 marker 与缓存逻辑。当前保留线上旧分片，不得删除。

## 4. 工具与验证要点

- `tools/extract_runtime_delta.py`：仅凭改版 `runtime.so` 的 ELF 头定位 11 段生成 `runtime.delta.zip`；传 `--original` 可补基线 SHA-256 并验证应用结果。
  - 坑 1：每个 section 块必须延伸到**下一个 section 起点**，否则原版比改版多出的字节（`.dynstr` −32 B、`.rela.plt` −24 B、`.dynamic` −32 B）会残留。
  - 坑 2：Section header table 必须延伸到 **EOF**，否则原版多出的 2 个 `.note.*` 表项（9 字节差异）会漏掉。
- `tools/apply_runtime_delta.py`：以原版 so 为基线应用并校验 SHA-256。
- 发布前逐项确认：delta ZIP MD5/大小、基线 so SHA-256、应用后 so SHA-256 == `result.sha256` == 完整分片解压出的 `runtime.so` 哈希；分片资源保持原样未删除。

## 4.1 自动化 CI（BreezeLauncher 侧）

- 工作流：BreezeLauncher `.github/workflows/runtime-sync.yml`，脚本 `scripts/runtime_sync.py` + `scripts/runtime_delta.py`（与 `tools/extract_runtime_delta.py` 同源逻辑，避免 CI 再 checkout 本仓库）。
- 新版本同步：下载普通版 APK → 提取 `runtime.so` → 仅生成并上传 `runtime.delta.zip` → 追加 delta 元数据到 Release body；不再上传 `runtime.zip.NNN` 分片。
- 历史补缺：`backfill_missing_deltas()` 遍历现有 Release，对缺 `runtime.delta.zip` 的**存量带分片**旧版本从其自身分片重建 `runtime.so`、生成并上传 delta、追加 body；不重建 Release、不动分片、幂等可重跑。云端 Action 执行，不把历史大包下载到本地。
- `workflow_dispatch` 的 `mode` 可选 `full`（默认）/ `backfill-only` / `skip-backfill`。
- `baseline SHA256` 仅在持有同版本原版 so 时填写；CI 仅凭改版 so 生成时 `target.sha256` 为 `null`，客户端跳过基线哈希、仍以 `result.sha256` 校验产物，错配自动回退完整分片。

## 5. Git

- Commit 英文 `type(scope): subject`（feat / fix / docs / chore / ci）。推送前 `git pull --rebase origin main`；强推仅 `--force-with-lease`。GitHub 身份 wisebreeze `<109904206+wisebreeze@users.noreply.github.com>`；token 勿外泄。
