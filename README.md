# ZWRT 光猫固件自动编译（master 分支 · NNP 架构）

基于 [fxfall/ZWRT](https://github.com/fxfall/ZWRT) 的**纯配置编译仓库**：不持有上游源码副本，每次构建实时拉取上游，按机型矩阵并行编译，产物发布到本仓库 Releases。

**编译固定追踪上游 `master` 分支**（自研开源 NNP 原生 NPU 可编程微码卸载栈；2026-12-31 上游已移除 `nnp` / `next` 等分支，仅保留 `master` 作为唯一主线，后续编译统一以 `master` 为准）。机型、插件清单、编译策略与主仓库完全一致。**每个机型每次编译 2 套固件**（**2027-01-21 00:00 北京时间前临时仅产 lite，详见下方「编译策略」**）：
- **全插件版（full）**：保留全部插件，代理仅 OpenClash；含 Mesh 主控 `zmeshd` + `luci-app-zmesh`（LuCI「网络 → Mesh Network」，首次启动默认关闭保护，需时手动启用）；G7615V2 / G7615 包含 `zte-fttrd` + `luci-app-zte-fttr`（FTTR 下行与光拓扑管理，含外部 FPGA 比特流上传导入界面）；**固件不预置 OEM FPGA bitstream，开机后由用户自行上传导入**（2027-01-02 起）；策略路由新增 `luci-app-prism`（默认 `enabled=0`，与 OpenClash 并存不抢占流量）
- **精简版（lite）**：在全插件版基础上移除 IPTV 全套（`luci-app-zte-iptv`、`xupnpd` / `luci-app-xupnpd` / `luci-app-udpxy`）、`luci-app-lumen` 与 **`zmeshd` / `luci-app-zmesh`**（共 7 项；Mesh 主控与 IPTV 仅 full 保留；剔除项显式写 `# CONFIG_PACKAGE_xxx is not set`，覆盖上游板级默认包）。**FTTR 自 2027-01-01 起在 lite 版同样保留，但仅 G7615 / G7615V2 具备**；**自 2027-01-02 起所有机型均不内置 OEM FPGA bitstream**，G7615 开机后在 LuCI「FTTR」页面自行上传单个 `fpga_firmware*.bin` 或三合一 `.tar.gz` 自动匹配激活（G7615V2 为 ZX279201 ASIC，无外挂 FPGA；F7005TV3 不含 FTTR/FPGA）。工作流在 `make defconfig` 后按机型做包归属硬校验，并断言固件中无预置 `fpga_firmware*.bin`

上游板级 `DEVICE_PACKAGES` 默认携带的 `prplmesh` / `prplmesh-helper` 已通过 `plugins.conf` 强制关闭，由 `zmeshd` 替代（避免两套 IEEE 1905.1 控制面并存）。两套均默认使用 **Lusion 玻璃拟态主题**（每次编译自动同步 [cheneylaw/luci-theme-lusion](https://github.com/cheneylaw/luci-theme-lusion) `main` 最新）。

**每次更新 / 编译前均执行上游与全网巡检**：检查 `fxfall/ZWRT@master` 的提交与关键 PR/Issue，以及主题（Lusion）、代理（OpenClash 插件与 Mihomo(Meta) 内核）、XUPnPD、CPU 调节等外部源与社区动态；有用的更新同步进 `packages.extra.conf` / `plugins*.conf` / 工作流后参与同一轮编译，并在当轮汇报中说明版本变化。Lusion 与 `Kuron88/luci-app-xupnpd` 在 `packages.extra.conf` 中固定 `ref=main`、OpenClash Meta 内核按 `core/master/core_version` 动态拉取，因此默认每轮自动跟随最新；巡检用于发现需刷新版本锁定、值得引入的新包或需规避的上游回归。

## 支持的机型

| device_id | 机型 | SoC | 产物 |
|---|---|---|---|
| `zte_g7615` | ZTE ZXHN G7615（电信/联通） | ZX279132 | sysupgrade + initramfs |
| `zte_g7615v2` | ZTE ZXHN G7615V2（电信/联通 FTTR 主网关，电信版已实机验证） | ZX279133 | sysupgrade + initramfs |
| `zte_f7005tv3` | ZTE ZXHN F7005TV3（电信 10G-EPON 光猫） | ZX279133 | sysupgrade + initramfs |

**F7005TV3 lite 机型精简（2027-01-01 用户约定）**：仅该机型的精简版额外应用 [`plugins-zte_f7005tv3-lite.conf`](plugins-zte_f7005tv3-lite.conf)，在通用精简版基础上只移除 **AdGuard Home 去广告**（`adguardhome` / `luci-app-adguardhome`），其余 16 项插件保持不变（含 Lusion 主题、OpenClash、`luci-app-zte-oc` 频率调节、ZTE PON/SQM 界面、运维工具等）；G7615 / G7615V2 与所有机型的 full 全插件版不受影响（2027-01-21 00:00 恢复 full 后 F7005TV3 full 仍保持原插件集）。

机型清单唯一数据源是 [`targets.conf`](targets.conf)，工作流自动生成矩阵。按上游 `pon-onus.mk` 的 subtarget 条件选择：`zte_g7615` 属 `zte/zx279132`，`zte_g7615v2` 与 `zte_f7005tv3` 属 `zte/zx279133`，产物目录按机型取 `bin/targets/zte/<subtarget>/`。

## 编译策略

- **定时**：每天 3 次，北京时间 **06:25、14:26、23:26**（cron `25 22 * * *`、`26 6 * * *`、`26 15 * * *` UTC；用户长期约定，避开整点/0 分拥堵）
- **临时暂停 full（2027-01-01 用户约定）**：**北京时间 2027-01-21 00:00 前，三个机型全部暂停产出 full 全插件版，只产出 lite 精简版**（每轮 3 项矩阵 / 3 个 Release，每 Release 5 个资产）；**2027-01-21 00:00 起自动恢复全部 3 机型 full + lite**，由工作流按北京时间自动切换，无需手工改回
- **编译顺序（长久有效）**：先编译全部 **lite 精简版**，再编译全部 **full 全插件版**；机型严格按 **G7615 → G7615V2 → F7005TV3** 排序（由 `prepare` 阶段固定矩阵顺序，不依赖 `targets.conf` 行序）
- **并行**：正常 3 机型 × 2 变体共 6 项矩阵（暂停期仅 3 项 lite），最多 3 项并行（即 3 个 lite 先并行启动，随后 3 个 full 启动），单项失败不影响其他项（`fail-fast: false`）
- **源码一致性**：`prepare` 阶段先解析本轮唯一上游 commit，本轮全部构建强制 checkout 该 commit，避免长编译期间上游推进导致同批固件源码不一致
- **实时源码**：固定追踪 `fxfall/ZWRT` 的 `master` 分支，每次 `git clone --depth 1 --branch master` 拉取当次最新 commit 并记录 SHA
- **插件校验**：编译前逐包校验，包名写错约 10 分钟内 `::error::` 退出，不会白等一小时
- **产物**：每机型产出 full / lite 两套 `*-squashfs-sysupgrade.bin` 与 `*-initramfs.itb`（文件名以 `-full` / `-lite` 区分），各附 `SHA256SUMS-full.txt` / `SHA256SUMS-lite.txt`、`packages-<机型>-<变体>.txt`、`build-info-<机型>-<变体>.txt`
- **编译时间说明（2027-01-01 起）**：`build-info-<机型>-<变体>.txt` 记录 `BUILD_STARTED_AT` / `BUILD_FINISHED_AT`（北京时间，精确到秒）、`BUILD_DURATION`（单项完整耗时，含依赖安装、源码下载与打包）、`BUILD_DURATION_SEC` 与 `GITHUB_RUN_ID`；Release Notes 同步展示编译起止时刻与耗时，时间与耗时说明固定为 Asia/Shanghai（UTC+8）。**固件系统内**通过 `files/etc/uci-defaults/99_build_time` 在首次启动时把编译时间写入 `/etc/openwrt_release` 的 `DISTRIB_DESCRIPTION` 并新增 `BUILD_TIME` / `BUILD_STAMP` / `BUILD_DEVICE` / `BUILD_VARIANT` / `BUILD_RUN_ID` 字段，同时在 `/etc/banner` 追加一行——刷机后 LuCI「状态 → 概览」的「固件版本」栏、Lusion 首页顶部固件信息行与 SSH 登录提示均可直接看到编译时间；保留配置升级时会剥离旧时间后缀并刷新为当前批次，不会滞留旧批次时间。**Lusion 首页注入**（`scripts/inject-build-time-lusion.py`）在编译期对本轮锁定的主题版本动态打补丁，从 `board.release.description` 读取编译时间，因此 Lusion 每次更新都会自动重新适配；锚点失效时告警并将 `LUSION_BUILD_TIME_INJECTED=false` 记入 `build-info.txt`，不中断编译
- **Release**：每机型 1 个 Release，正常含 full + lite 两套固件（共 10 个资产；暂停 full 期间每 Release 5 个资产，仅 lite）；tag 格式 `<机型>-<yymmdd-HHMM>`，**每机型自动只保留最近 2 次**，更早的连同 tag 一起删除
- **Artifact**：保留 30 天，便于 Release 之外的临时取用

## 仓库结构

```
ZWRT-AutoBuild-nnp/
├── .github/workflows/build-firmware.yml   # 唯一构建流程
├── targets.conf                           # 机型矩阵（唯一数据源）
├── plugins.conf                           # 全插件版（full）通用插件清单（版本化）
├── plugins-lite.exclude.conf              # 精简版（lite）从 full 中剔除的包名清单
├── plugins-<机型>.conf                    # 机型专属插件（自动合并到通用清单之后）
├── plugins-<机型>-lite.conf               # 机型专属精简版额外清单（仅该机型 lite 合并，当前仅 F7005TV3 移除去广告）
├── packages.extra.conf                    # 外部包源 + ref（版本化）
├── packages/adguardhome/                  # 本地包：AdGuardHome 官方 arm64 预编译二进制 + 上游 init/UCI 配置
├── files/etc/sqm-npu/oaf.db               # SQM ZOAF v2 应用特征库（887 应用，构建时合入 rootfs）
├── CHANGELOG.md                           # 当前固件配置基准（不含历史变更）
└── README.md
```

## 内置插件（完整清单）

全插件版（full）清单的唯一数据源是 [`plugins.conf`](plugins.conf) + 机型专属 `plugins-<机型>.conf` + [`packages.extra.conf`](packages.extra.conf)；精简版（lite）在此基础上按 [`plugins-lite.exclude.conf`](plugins-lite.exclude.conf) 剔除 7 项（IPTV 全套含 `luci-app-zte-iptv`、`luci-app-lumen`、`zmeshd`、`luci-app-zmesh`）。FTTR（`zte-fttrd` + `luci-app-zte-fttr`）自 2027-01-01 起 full / lite 均保留，且仅 G7615 / G7615V2 具备。所有 `luci-app-*` 均带 LuCI 管理界面。当前 full 版内置如下：

| 类别 | 插件 / 包 | 来源 | 说明 |
|---|---|---|---|
| 基础 | `luci` | 上游 | LuCI 管理界面 |
| 基础 | `luci-i18n-base-zh-cn`、`luci-i18n-firewall-zh-cn` | 上游 | 中文界面（由 `CONFIG_LUCI_LANG_zh_Hans` 生成） |
| 工具 | `luci-app-ttyd`、`curl`、`ca-bundle` | 上游 | 网页终端、下载工具、CA 证书 |
| 流量监控 | `luci-app-nlbwmon` | 上游 | 按 IP/端口/接口统计流量并出图（状态 → 流量监控） |
| 家庭网络 | `luci-app-arpbind` | 上游 | IP/MAC 绑定防蹭网（网络 → IP/MAC 绑定） |
| 系统运维 | `luci-app-autoreboot`、`luci-app-filemanager` | 上游 | 定时重启；网页上传/下载文件，便于传 OpenClash 规则与备份配置 |
| 代理 | `luci-app-openclash` | 上游 luci feed（`fxfall/luci`） | OpenClash 代理（LuCI「服务 → OpenClash」，内置，无需外部源） |
| 智能策略路由 | `luci-app-prism` | 上游 `package/fxfall/luci-app-prism` v2.0.0-r32 | Prism 双内核（Mihomo + sing-box）+ NPU direct-TUN（LuCI「服务 → Prism」），默认 `enabled=0`；需时启用，勿与 OpenClash 同时开启 |
| 代理内核 | `/etc/openclash/core/clash_meta` | `vernesong/OpenClash` core 分支 `master/meta/clash-linux-arm64.tar.gz` | Mihomo(Meta) 预编译 arm64 内核随固件内置，版本与 `core_version` 一致，刷机后离线即可启动 |
| IPTV/媒体 | `xupnpd` | 上游 packages feed（源码 `clark15b/xupnpd`） | 轻量 DLNA/UPnP 媒体服务器，配合 `luci-app-zte-iptv` 把 IPTV 组播/单播经 udpxy 转成内网可播放的流；依赖 `liblua + libopenssl` |
| IPTV/媒体 | `luci-app-xupnpd` | `Kuron88/luci-app-xupnpd`（main） | XUPnPD 的 LuCI 管理界面（"服务 → XUPNP IPTV"），可开关服务、编辑 M3U 列表、跳转自带 web 页面（端口 4044） |
| IPTV/媒体 | `luci-app-udpxy` | 上游 luci feed | 组播转 HTTP 单播，与 IPTV / XUPnPD 配套 |
| ZTE 功能（仅 full） | `luci-app-zte-iptv` | 上游 `package/zte` | IPTV 组播/桥接管理（lite 精简版在 `plugins-lite.exclude.conf` 中剔除） |
| ZTE 功能（G7615V2 / G7615 专属，full 与 lite 均含） | `luci-app-zte-fttr`、`zte-fttrd` | 上游 `package/zte` | FTTR 下行与光拓扑管理，含 `zte-fttr-fw-extract` 外部 FPGA 比特流导入界面；**固件自 2027-01-02 起不预置任何 `fpga_firmware*.bin`**，G7615（ZX279132 + 外挂 FPGA）开机后在 LuCI「FTTR」页面上传单个 `.bin` 或三合一 `.tar.gz`（支持 `fpga_firmware.bin` / `fpga_firmware_zg.bin` / `fpga_firmware_zg_5.bin` 三槽位，自动探测型号、4 寄存器活检并持久化至 `/lib/firmware/zte/`；未导入时 FPGA 保持复位并关断 1490nm 激光，安全待机，不影响外网口）。G7615V2 为 ZX279201 ASIC，无外挂 FPGA；F7005TV3 无 FTTR。工作流按 `make defconfig` 结果与文件清单做机型归属硬校验，并断言无预置 bitstream |
| ZTE 功能 | `luci-app-zte-pon` | 上游 `package/zte` | ZX279133 原生 PON v3.0 光链路/光功率管理 |
| ZTE 功能 | `luci-app-zte-sqm` | 上游 `package/zte` | ZX279133/279132 NPU 硬件 SQM v6.1 限速（依赖 `sqm-npu-policy`） |
| SQM 应用规则库 | `/etc/sqm-npu/oaf.db` | 本仓库 `files/etc/sqm-npu/oaf.db`（M-OS 26.12.08，由上游 `compile-oaf-db.py` 编译） | ZOAF v2 外部应用特征库，887 应用 / 1466 条域名规则 / 16 分类；随固件内置，消除「oaf.db 未安装，应用识别回退为端口/协议分类」警告，刷机即启用七层应用识别与 Q0–Q7 队列划分；可在 LuCI「网络 → ZTE SQM → 规则中心」替换或补充 `custom_oaf.cfg` |
| ZTE 功能 | `luci-app-fwupdate` | 上游 `package/utils` | 固件在线升级，配合本仓库 Releases |
| ZTE 功能（full 与 lite 均含） | `luci-app-zte-oc` | 上游 `package/zte` | ZX279133/279132 的 NPU / CCI / NPPT 频率调节（LuCI「系统 → NPU / CCI 频率调节」）；默认 `enabled=0` 不改频，改频带 20 秒确认或自动回滚保护 |
| Mesh 主控（仅 full） | `zmeshd`、`luci-app-zmesh` | 上游 `package/fxfall/zmesh` | ZTE 平台适配的 Wi-Fi Mesh 主控（`TARGET_zte` 默认编入 RoomPON + `zte_oem`，可纳管原厂 ZTE FTTR 从机）；LuCI「网络 → Mesh Network」可见可配置；首次启动由 `91_zmesh_default_off` 默认关闭，不改写现有 Wi-Fi，需时在界面启用；**lite 精简版不含** |
| Mesh 替代说明 | `-prplmesh`、`-prplmesh-helper` | 上游板级 `DEVICE_PACKAGES` | 强制关闭上游板级默认带入的 prplMesh（无 LuCI 界面、默认关闭），由 zmeshd 替代；`make defconfig` 后做反向校验 |
| 运维 | `luci-app-lumen` | 上游 `package/fxfall/luci-app-lumen` | 纯 C11 的 DDNS / 证书 / 反代 / 端口转发 / 备份一体面板 |
| 去广告 | `adguardhome`、`luci-app-adguardhome` | 本仓库 `packages/adguardhome`（官方 v1.0.3 arm64 预编译）+ 固定 feeds `fxfall/luci` | 全屋 DNS 级广告/追踪拦截，带过滤统计、上游 DNS、加密 DNS、客户端名单；LuCI「服务 → AdGuard Home」可见可配置；UCI 默认 `enabled=0`，启用时由 AGH 接管 DNS 53 端口 |

**机型专属插件**（`plugins-<device_id>.conf`，自动合并到通用清单之后）：`zte_g7615v2` 与 `zte_g7615` 各加 `luci-app-zte-fttr`（**full 与 lite 均保留**；配套 `zte-fttrd` 与板级 `kmod-zte-zx279132-fpga` / `kmod-zte-zx279201`）；**自 2027-01-02 起不再注入任何 OEM FPGA bitstream**（`files/g7615-fpga/g7615-fpga-all3.tar.gz` 仅作备份留存，工作流不引用，开机后由用户在 LuCI「FTTR」页面自行上传导入）；`zte_f7005tv3` 无机型专属插件、不含 FTTR/FPGA。

**内置资源**（构建时合入 rootfs，见 `.github/workflows/build-firmware.yml`）：
- SQM OAF 应用规则库 `/etc/sqm-npu/oaf.db`：上游 ZWRT 默认「零内置规则」，未安装时 `sqm-npu-ctl` 会提示「外部规则库 oaf.db 未安装，应用识别回退为端口/协议分类」。本仓库预置 M-OS 26.12.08 的 ZOAF v2 规则库（887 应用 / 1466 条域名规则 / 16 分类，37,796 B），由上游 `package/zte/sqm-npu-policy/scripts/compile-oaf-db.py` 编译并可逐字节复现；构建时校验 ZOAF 头与 CRC32，SHA256 记入 `build-info-*.txt` 的 `OAF_DB_SHA`。
- AdGuard Home 官方 arm64 预编译二进制（`packages/adguardhome`）：`v1.0.3` 的 `AdGuardHome_linux_arm64.tar.gz` 由 `make download` 按 SHA256 校验后解包安装到 `/usr/bin/AdGuardHome`，配套上游 init 脚本、UCI 配置、capabilities 与 sysctl；LuCI 管理界面来自固定 feeds `fxfall/luci` 的 `luci-app-adguardhome`，避免从源码编译 `golang1.27/host`。

**本地补丁**（构建时由 workflow 注入，见 `.github/workflows/build-firmware.yml`）：
- `zte_g7615v2` 电信版（vid=77）DTS 灯位修正（上游 issue [#414](https://github.com/fxfall/ZWRT/issues/414)）：电源灯 `gpio1.6`、无线灯 `gpio1.13`、WPS 灯 `gpio0.6`，依据社区实机验证修正上游沿用联通版导致的电源/无线互换与 WPS 引脚无灯问题。

> 代理/策略路由内置 OpenClash（含 Mihomo(Meta) 内核）与 Prism（v2.0.0-r32），两者默认均为关闭状态，按需在 LuCI 启用，勿同时开启。
> 每次构建的精确包清单见该次 Release 的 `packages-<机型>-full.txt` / `packages-<机型>-lite.txt` 附件。

> 主题：Lusion（默认，随每次编译同步 `cheneylaw/luci-theme-lusion` `main` 最新，同步 commit 记录在 `build-info.txt` 的 `LUSION_SHA`）；保留系统默认 bootstrap 兜底。若该主题仓库消失、不可访问或版本号非法，编译会自动移除主题并降级恢复系统默认主题（bootstrap/argon），不会中断构建。主题首页的编译时间显示由 `scripts/inject-build-time-lusion.py` 在每次同步后自动适配注入，无需手工维护。

## Release 说明与版本变更记录

基准版本的 Release Notes 只写**当前固件介绍**（含完整插件清单、主题、代理与机型兼容性），不含历史变更记录。

**从下一次编译起**，构建流程会自动下载同机型上一版本 Release 的 `packages-<机型>.txt` 与 `build-info.txt`，对比插件增删与上游源码提交，在 Release Notes 中生成「本次变更（相对 <上一版本>）」段落；若无任何变化，则写「与上次编译无更改内容」。

## 如何修改

**加/减插件**：编辑 [`plugins.conf`](plugins.conf)，一行一个包名（不含 `CONFIG_PACKAGE_` 前缀）：

| 写法 | 含义 |
|---|---|
| `包名` | 必需，未生效立即报错 |
| `?包名` | 尽力而为，依赖不满足时跳过但不阻塞构建 |
| `-包名` | 强制关闭（可关闭上游板级 `DEVICE_PACKAGES` 默认包；`make defconfig` 后反向校验，关闭项不会出现在 `packages-*.txt`，而记录在 `build-info-*.txt` 的 `DISABLED_PACKAGES`） |
| `luci-i18n-*` | 由 `CONFIG_LUCI_LANG_zh_Hans=y` 自动生成，无需单独写 |

提交后下次构建生效。校验用 `make defconfig` 的权威结果判定，包名写错或依赖不满足会在约 10 分钟内报 `::error::` 退出。

**机型专属插件**：新建 `plugins-<device_id>.conf`（`device_id` 与 `targets.conf` 一致），写法同上，构建时自动追加到通用清单之后并一并校验。例如 `plugins-zte_g7615v2.conf` 只对 G7615V2 生效。

**机型专属精简版清单**：新建 `plugins-<device_id>-lite.conf`，仅对该机型的 lite 变体在通用与机型专属清单之后合并（full 不读取）。其中 `-包名` 会覆盖通用清单中的 `=y` 并经 `make defconfig` 反向校验，用于单机型精简（当前仅 `plugins-zte_f7005tv3-lite.conf`，移除 AdGuard Home 两项）。

> 无需手工维护变更记录：下次构建起 Release Notes 会自动与上一版本对比生成变更段落。

**升级外部插件版本**：编辑 [`packages.extra.conf`](packages.extra.conf) 里的 `ref`（建议固定 tag/commit 以复现），提交即可。

**加机型**：在 [`targets.conf`](targets.conf) 加一行 `device_id|中文名|SoC|产物前缀`，`device_id` 必须与上游 `define Device/<名字>` 完全一致。写错会在「写入基础配置」步骤报 `机型未生效`。

**固定上游版本**：手动触发时填 `upstream_ref` 为某个 commit（默认 `master` 跟随最新）。

## 手动触发

Actions → `Build ZWRT Firmware` → `Run workflow`：

- `upstream_ref`：上游 ref，默认 `master`
- `release`：是否发布 Release
- `check_only`：只校验配置不编译（约 10 分钟，验证包名用）
- `baseline`：基准版本开关（设为 true 时 Release 说明只写当前固件介绍，不写历史变更记录；默认 false，从下一次编译起自动记录历史变更）

## 刷机要点

1. 核对文件名里的机型与你的设备一致
2. 备份原厂固件与当前配置（`sysupgrade -b`）
3. `*-squashfs-sysupgrade.bin` → 系统内升级（LuCI 或 `sysupgrade`）
4. `*-initramfs.itb` → U-Boot 首次刷入 / 救砖（内存引导，不写闪存）
5. 刷后首次登录**立即修改密码**（默认 `192.168.1.1`，root，空密码）

> 代理/策略路由内置 OpenClash 与 Prism，均默认关闭，按需启用。
>
> OpenClash 的 Mihomo(Meta) 内核已随固件内置于 `/etc/openclash/core/clash_meta`，无需在 LuCI 首次联网下载；后续内核大版本更新可在 LuCI → OpenClash 页面手动检查更新。
>
> **G7615V2 电信版与联通版通用**：同一 `zte_g7615v2` 固件 profile，上游刷机文档明确记载中国电信版（原厂 `V3.0.0P1N7`）已实机完整五步刷机验证通过，中国联通版（`V3.0.5P1N25`）分区与引导结构一致。两版仅原厂 `mtdparts` 中 `0x01100000` 处分区命名（`dbus` / `preplugin`）及 U-Boot 版本不同，前 23 MiB 与尾部 1 MiB BBT 只读保护红线、ZWRT 重划的 `kernel 16 MiB + ubi 216 MiB` 完全一致。刷机前务必以本机 `printenv` 与 `mtd list` 实测为准，**严禁刷写 `mtd0`（u-boot）**，建议先用 `initramfs.itb` 内存启动验证。
>
> 刷机有风险。F7005TV3 为无 Wi-Fi 光猫；G7615 上游标注"测试中"，请确认能自行救砖再刷。

## 权限说明

工作流已声明 `permissions: contents: write`，使用 `GITHUB_TOKEN` 创建/删除 Release。若仓库为新建且 Release 报 403，请在 Settings → Actions → General → Workflow permissions 改为 **Read and write permissions**。

本仓库仅存放构建配置，固件按"原样"提供，不对设备损坏或数据丢失负责。
