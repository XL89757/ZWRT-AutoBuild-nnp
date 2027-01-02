#!/usr/bin/env python3
"""在编译期给当前锁定的 Lusion 首页注入编译时间显示（跟随主题版本自动适配）。

Lusion 首页 heroHtml() 只显示 distribution + version，不显示 release.description；
而 99_build_time 把编译时间写进 /etc/openwrt_release 的 DISTRIB_DESCRIPTION，
procd 的 ubus system board 会把它作为 board.release.description 提供给 LuCI。
本脚本在 fw 变量后追加从 description 提取的编译时间，因此主题升级、固件升级后
都自动跟随最新时间，无需硬编码。

若未来 Lusion 改版导致锚点失效，输出 ::warning:: 并返回非 0 以外的可诊断状态，
由调用方写 LUSION_BUILD_TIME_INJECTED=false 到 build-info，不中断编译。
"""
import os
import re
import sys

MARK = "/* ZWRT_BUILD_TIME_INJECT */"
SNIPPET = (
    "\t" + MARK + "\n"
    "\tvar buildTime = (board.release && board.release.description || '').match(/编译时间\\s*([^，)]+)/);\n"
    "\tif (buildTime) fw += ' · 编译 ' + buildTime[1].trim();"
)


INJECT_BLOCK = (
    "\t" + MARK + "\n"
    "\tvar buildTime = (board.release && board.release.description || '').match(/编译时间\\s*([^，)]+)/);\n"
    "\tif (buildTime) fw += ' · 编译 ' + buildTime[1].trim();\n"
)


def strip_previous(text):
    """精确移除之前注入的块，保证幂等（不误删相邻上游代码）。"""
    return text.replace(INJECT_BLOCK, "", 1)


def find_anchor(text):
    lines = text.splitlines()
    hero_start = -1
    for i, line in enumerate(lines):
        if "function heroHtml" in line:
            hero_start = i
            break
    search_from = hero_start if hero_start >= 0 else 0
    search_to = next((i for i in range(search_from + 1, len(lines)) if lines[i].startswith("function ")), len(lines))

    # 主锚点：heroHtml 内定义 fw 且引用 board.release.version 的行
    for i in range(search_from, search_to):
        if "var fw =" in lines[i] and "board.release" in lines[i]:
            return i, "fw-var"
    # 备用锚点：heroHtml 内任意 var fw = 行
    for i in range(search_from, search_to):
        if "var fw =" in lines[i]:
            return i, "fw-var-fallback"
    # 再兜底：ls-hero-fw 出现前的 var dist 行
    for i in range(search_from, search_to):
        if "var dist =" in lines[i]:
            return i, "dist-var"
    return -1, "none"


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else ""
    if not path or not os.path.isfile(path):
        print("::warning::Lusion 首页 overview.js 不存在，跳过编译时间注入: %s" % path)
        print("LUSION_BUILD_TIME_INJECTED=false")
        return 0

    text = open(path, encoding="utf-8").read()
    text = strip_previous(text)
    idx, kind = find_anchor(text)
    if idx < 0:
        print("::warning::Lusion 首页未找到固件版本锚点（主题可能已改版），跳过编译时间注入")
        print("LUSION_BUILD_TIME_INJECTED=false")
        return 0

    lines = text.splitlines()
    lines.insert(idx + 1, SNIPPET)
    # 确认 hero 区确实使用了 fw
    hero_uses_fw = any("ls-hero-fw" in l and "fw" in l for l in lines)
    out = "\n".join(lines) + ("\n" if text.endswith("\n") else "")
    open(path, "w", encoding="utf-8", newline="\n").write(out)
    print("OK Lusion 首页已注入编译时间显示（锚点 %s，行 %d，hero 使用 fw=%s）" % (kind, idx + 1, hero_uses_fw))
    print("LUSION_BUILD_TIME_INJECTED=%s" % ("true" if hero_uses_fw else "false"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
