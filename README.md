# ZWRT 光猫固件自动编译

基于 [fxfall/ZWRT](https://github.com/fxfall/ZWRT) `master` 分支（NNP 架构主线）的**纯配置编译仓库**：不持有上游源码副本，每次构建实时拉取上游最新提交，按机型并行编译单固件标准版（`std`），产物发布到本仓库 Releases。

## 支持机型

| device_id | 机型 | SoC / subtarget | 产物 |
|---|---|---|---|
| `zte_g7615` | ZTE ZXHN G7615（电信/联通） | ZX279132 / `zte/zx279132` | sysupgrade + initramfs |
| `zte_g7615v2` | ZTE ZXHN G7615V2（电信/联通 FTTR 主网关） | ZX279133 / `zte/zx279133` | sysupgrade + initramfs |
| `zte_f7005tv3` | ZTE ZXHN F7005TV3（电信 10G-EPON 光猫） | ZX279133 / `zte/zx279133` | sysupgrade + initramfs |

机型清单唯一数据源是 [`targets.conf`](targets.conf)，工作流自动生成矩阵。机型顺序固定为 G7615 → G7615V2 → F7005TV3。

## 当前固件

批次 `270102-2133`（Run `53304451269`）：

| 项目 | 版本 / 值 |
|---|---|
| 上游 `fxfall/ZWRT@master` | `7881a42bb6e71e46e6e44636008aa8ec60dc94bf` |
| Lusion 主题 | `f5abbc233cfcb34aa8022466c3096ffc5422dfcb` |
| OpenClash Mihomo(Meta) 内核 | `alpha-gbc76c13` |
| OAF 应用规则库 | `17acf74a571f` |
| 编译时间注入 | `LUSION_BUILD_TIME_INJECTED=true`（三机型） |

| 机型 Release | `*-squashfs-sysupgrade-std.bin` | `*-initramfs-std.itb` | 插件数 |
|---|---:|---:|---:|
| `zte_g7615-270102-2133` | 54,671,653 B | 49,029,708 B | 26 |
| `zte_g7615v2-270102-2133` | 53,494,034 B | 49,618,504 B | 26 |
| `zte_f7005tv3-270102-2133` | 51,210,517 B | 47,501,520 B | 25 |

每个 Release 含 5 个资产：sysupgrade、initramfs、`SHA256SUMS-std.txt`、`packages-<机型>-std.txt`、`build-info-<机型>-std.txt`。三机型共用同一套 25 项插件，G7615 / G7615V2 额外包含 `luci-app-zte-fttr`（FTTR 下行与光拓扑管理）。每机型仅保留最近 1 次 Release。

## 内置插件

唯一数据源是 [`plugins.conf`](plugins.conf) + 机型专属 `plugins-<机型>.conf` + [`packages.extra.conf`](packages.extra.conf)；所有 `luci-app-*` 均在 LuCI 界面可见可配置。

| 类别 | 插件 / 包 | 来源 | 说明 |
|---|---|---|---|
| 基础 | `luci`、`luci-i18n-base-zh-cn`、`luci-i18n-firewall-zh-cn` | 上游 | LuCI 管理界面与中文语言包 |
| 工具 | `luci-app-ttyd`、`curl`、`ca-bundle` | 上游 | 网页终端、下载工具、CA 证书 |
| 主题 | `luci-theme-lusion` | `cheneylaw/luci-theme-lusion` `main` | 玻璃拟态风格，默认主题；首页固件行显示编译时间，保留 bootstrap 兜底与自动降级 |
| 代理 | `luci-app-openclash` | 上游 luci feed（`fxfall/luci`） | LuCI「服务 → OpenClash」，默认关闭、按需启用 |
| 代理内核 | `/etc/openclash/core/clash_meta` | `vernesong/OpenClash` `core/master/core_version` | Mihomo(Meta) 预编译 arm64 内核随固件内置，刷机后离线即可启动 |
| IPTV / 媒体 | `luci-app-zte-iptv` | 上游 `package/zte` | IPTV 组播/桥接管理 |
| IPTV / 媒体 | `xupnpd`、`luci-app-xupnpd` | 上游 packages feed / `Kuron88/luci-app-xupnpd` | 轻量 DLNA/UPnP 媒体服务与 LuCI 管理界面（端口 4044） |
| IPTV / 媒体 | `luci-app-udpxy` | 上游 luci feed | 组播转 HTTP 单播 |
| ZTE 功能 | `luci-app-zte-pon` | 上游 `package/zte` | ZX279133 原生 PON v3.0 光链路/光功率管理 |
| ZTE 功能 | `luci-app-zte-sqm` | 上游 `package/zte` | NPU 硬件 SQM v6.1 限速（依赖 `sqm-npu-policy`） |
| ZTE 功能 | `luci-app-zte-oc` | 上游 `package/zte` | NPU / CCI / NPPT 频率调节，默认 `enabled=0`，改频带 20 秒确认/回滚 |
| ZTE 功能 | `luci-app-fwupdate` | 上游 `package/utils` | 固件在线升级 |
| ZTE 功能（G7615 / G7615V2） | `luci-app-zte-fttr`、`zte-fttrd` | 上游 `package/zte` | FTTR 下行与光拓扑管理，含外部 FPGA 比特流导入界面；固件不预置 bitstream，G7615 开机后在 LuCI「FTTR」页面上传单个 `.bin` 或三合一 `.tar.gz` 自动匹配激活，未导入时保持 FPGA 复位并关断 1490nm 激光，安全待机；G7615V2 为 ZX279201 ASIC，无外挂 FPGA；F7005TV3 不含 FTTR/FPGA |
| Mesh 主控 | `zmeshd`、`luci-app-zmesh` | 上游 `package/fxfall/zmesh` | ZTE 平台 Wi-Fi Mesh 主控，LuCI「网络 → Mesh Network」；首次启动由 `91_zmesh_default_off` 默认关闭，需时手动启用；替代上游板级 `prplmesh` / `prplmesh-helper`（强制关闭） |
| 运维 | `luci-app-lumen` | 上游 `package/fxfall/luci-app-lumen` | DDNS / 证书 / 反代 / 端口转发 / 备份一体面板 |
| 去广告 | `adguardhome`、`luci-app-adguardhome` | 本仓库 `packages/adguardhome` + 固定 feeds `fxfall/luci` | AdGuard Home 官方 v1.0.3 arm64 预编译二进制 + LuCI「服务 → AdGuard Home」；UCI 默认 `enabled=0`，启用时接管 DNS 53 端口 |
| 流量监控 / 家庭网络 / 运维 | `luci-app-nlbwmon`、`luci-app-arpbind`、`luci-app-autoreboot`、`luci-app-filemanager` | 上游 | 流量图表、IP/MAC 绑定、定时重启、网页文件管理 |

## 内置资源与本地补丁

- **SQM OAF 应用规则库**：`files/etc/sqm-npu/oaf.db` 构建时合入 `/etc/sqm-npu/oaf.db`（M-OS 26.12.08 ZOAF v2，887 应用 / 1466 条域名规则 / 16 分类，37,796 B，可由上游 `compile-oaf-db.py` 逐字节复现），刷机即启用七层应用识别与 Q0–Q7 队列划分；SHA256 记入 `build-info-*.txt` 的 `OAF_DB_SHA`。
- **AdGuard Home 预编译二进制**：`packages/adguardhome` 由 `make download` 按 SHA256 校验后解包安装到 `/usr/bin/AdGuardHome`，配套 init 脚本、UCI 配置与 sysctl，避免从源码编译 `golang1.27/host`。
- **Lusion 首页编译时间注入**：`scripts/inject-build-time-lusion.py` 在编译期对本轮锁定的主题版本动态打补丁，从 `board.release.description` 读取编译时间显示在首页固件行；主题更新时自动重新适配，锚点失效则告警并记 `LUSION_BUILD_TIME_INJECTED=false`，不中断编译。
- **固件内编译时间**：构建时由 workflow 写入 `files/etc/uci-defaults/99_build_time`，首次启动把编译时间写入 `/etc/openwrt_release` 的 `DISTRIB_DESCRIPTION` 与 `BUILD_TIME` 等字段，并追加 `/etc/banner`；LuCI「状态 → 概览」、Lusion 首页与 SSH 登录提示均可见，保留配置升级会刷新为当前批次。

## 编译策略

- **单固件标准版**：三机型各只产 1 个 `std` 固件，不再区分 full / lite；每机型仅保留最近 1 次 Release 与 tag。
- **定时**：每天 3 次，北京时间 **06:25、14:26、23:26**（UTC cron `25 22 * * *`、`26 6 * * *`、`26 15 * * *`）。
- **源码一致性**：`prepare` 阶段解析本轮唯一上游 commit 与主题 commit，本轮全部构建强制 checkout 同一快照；`upstream_ref` 默认 `master` 跟随最新。
- **外部源自动跟随**：Lusion 与 `Kuron88/luci-app-xupnpd` 在 `packages.extra.conf` 中 `ref=main`，OpenClash Meta 内核按 `core/master/core_version` 动态拉取；每次编译前巡检上游与全网并同步有用更新。
- **并行**：3 项矩阵并行，`fail-fast: false`，单项失败不影响其他项。
- **插件校验**：编译前逐包校验，包名写错约 10 分钟内 `::error::` 退出；`make defconfig` 后按机型对 FTTR 包归属与「无预置 FPGA bitstream」做硬校验。
- **ccache 加速**：缓存按 subtarget（`zx279132` / `zx279133`）共享，上限 3000M，由包最全的代表机型保存。
- **Release 说明**：从下一次固件更新起，Release Notes 自动对比同机型上一版本的插件清单与上游源码提交，生成「本次变更」段落；无变化则写「与上次编译无更改内容」。

## 仓库结构

```
ZWRT-AutoBuild-nnp/
├── .github/workflows/build-firmware.yml   # 唯一构建流程
├── targets.conf                           # 机型矩阵（唯一数据源）
├── plugins.conf                           # 通用插件清单
├── plugins-<机型>.conf                    # 机型专属插件
├── packages.extra.conf                    # 外部包源 + ref
├── packages/adguardhome/                  # AdGuardHome 官方 arm64 预编译包
├── files/etc/sqm-npu/oaf.db               # SQM ZOAF v2 应用特征库
├── scripts/inject-build-time-lusion.py    # Lusion 首页编译时间注入
└── README.md
```

## 如何修改

**加/减插件**：编辑 [`plugins.conf`](plugins.conf)，一行一个包名（不含 `CONFIG_PACKAGE_` 前缀）：

| 写法 | 含义 |
|---|---|
| `包名` | 必需，未生效立即报错 |
| `?包名` | 尽力而为，依赖不满足时跳过但不阻塞构建 |
| `-包名` | 强制关闭（可关闭上游板级 `DEVICE_PACKAGES` 默认包；`make defconfig` 后反向校验，记录在 `build-info-*.txt` 的 `DISABLED_PACKAGES`） |
| `luci-i18n-*` | 由 `CONFIG_LUCI_LANG_zh_Hans=y` 自动生成，无需单独写 |

**机型专属插件**：新建 `plugins-<device_id>.conf`（与 `targets.conf` 一致），自动追加到通用清单之后并一并校验。

**升级外部插件版本**：编辑 [`packages.extra.conf`](packages.extra.conf) 里的 `ref`，提交即可。

**加机型**：在 [`targets.conf`](targets.conf) 加一行 `device_id|中文名|SoC|产物前缀`，`device_id` 必须与上游 `define Device/<名字>` 完全一致。

**固定上游版本**：手动触发时填 `upstream_ref` 为某个 commit（默认 `master`）。

## 手动触发

Actions → `Build ZWRT Firmware` → `Run workflow`：

- `upstream_ref`：上游 ref，默认 `master`
- `release`：是否发布 Release
- `check_only`：只校验配置不编译（约 10 分钟，验证包名用）
- `baseline`：设为 `true` 时 Release 说明只写当前固件介绍，不对比历史；默认 `false`

## 刷机要点

1. 核对文件名里的机型与你的设备一致
2. 备份原厂固件与当前配置（`sysupgrade -b`）
3. `*-squashfs-sysupgrade-std.bin` → 系统内升级（LuCI 或 `sysupgrade`）
4. `*-initramfs-std.itb` → U-Boot 首次刷入 / 救砖（内存引导，不写闪存）
5. 刷后首次登录**立即修改密码**（默认 `192.168.1.1`，root，空密码）

> **G7615V2 电信版与联通版通用**：同一 `zte_g7615v2` 固件 profile，电信版（原厂 `V3.0.0P1N7`）已实机完整五步刷机验证通过，联通版（`V3.0.5P1N25`）分区与引导结构一致。两版仅 `0x01100000` 处分区命名及 U-Boot 版本不同，前 23 MiB 与尾部 1 MiB BBT 只读保护红线、ZWRT 重划的 `kernel 16 MiB + ubi 216 MiB` 完全一致。刷机前务必以本机 `printenv` 与 `mtd list` 实测为准，**严禁刷写 `mtd0`（u-boot）**，建议先用 `initramfs.itb` 内存启动验证。
>
> 刷机有风险。F7005TV3 为无 Wi-Fi 光猫；G7615 上游标注"测试中"，请确认能自行救砖再刷。

## 权限说明

工作流已声明 `permissions: contents: write`，使用 `GITHUB_TOKEN` 创建/删除 Release。若仓库为新建且 Release 报 403，请在 Settings → Actions → General → Workflow permissions 改为 **Read and write permissions**。

本仓库仅存放构建配置，固件按"原样"提供，不对设备损坏或数据丢失负责。
