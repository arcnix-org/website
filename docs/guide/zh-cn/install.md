---
title: "安装与更新"
description: "按操作系统选择安装包，了解便携版和版本更新方式。"
order: 2
---

## Windows x64

首次安装选 **Windows → 下载安装器**。用当前 Windows 账户运行安装器，之后从开始菜单打开 `Arcnix`。需要便携使用时，选**便携版 ZIP**，完整解压到可写目录，再运行 `arcnix.exe`。两种方式都需要 WebView2 Runtime。[下载 Windows 版](/zh-cn/downloads/#windows)

## macOS

在 macOS 13 及以上版本中，配备苹果 M 系列芯片的 Mac 请选择 **Apple Silicon** 安装包，配备英特尔处理器的 Mac 请选择 **Intel** 安装包。打开磁盘映像，将 `Arcnix.app` 拖到「应用程序」，再从「应用程序」启动。当前发布包采用临时签名，尚未经过 Apple 公证。[下载 macOS 版](/zh-cn/downloads/#macos)

## Linux

按本机处理器选择压缩包。运行 `uname -m`，显示 `x86_64` 选 x64，显示 `aarch64` 选 ARM64。在图形桌面中解压，进入解压目录，运行 `./arcnix`。客户端依赖 glibc 2.39 或更高版本、GTK 3 和 WebKitGTK 4.1。Ubuntu 24.04 对应的运行库包名是 `libgtk-3-0t64` 和 `libwebkit2gtk-4.1-0`。[下载 Linux 版](/zh-cn/downloads/#linux)

## 更新已安装的客户端

在 Windows x64 上，打开**设置 → 软件更新**可检查稳定版。从 0.3.16 开始，可写安装目录使用便携 ZIP，受保护目录使用官方安装器。待更新包校验完成、SSH 断开且任务结束后，点击「重启并安装」。更新受保护目录时，Windows 会请求管理员授权。无法在应用内更新时，可使用安装器或便携 ZIP。

如果首批 0.3.13 安装后无法启动，请下载最新版 Windows 安装器并覆盖安装。旧版若提示安装目录不可写，也可手动运行一次最新版安装器完成升级。已有服务器和设置继续保存在 `%APPDATA%\Arcnix\config.json`；WebView2 数据保存在当前用户的 `%LOCALAPPDATA%\Arcnix\WebView2`。

macOS 用户可下载新版 DMG，Linux 用户可按处理器架构下载新版压缩包。官网下载区也提供各包的 SHA-256 校验文件。
