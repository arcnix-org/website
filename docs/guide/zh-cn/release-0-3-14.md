---
title: "阿牛桌面 0.3.14 更新说明"
description: "设置下拉框适配明暗主题和键盘操作，修复 Windows 全用户安装后无法启动的问题。"
order: 14
---

## 设置下拉框

刷新间隔、连接超时、终端字体和播放器音量等设置改用 Sapid Select 下拉框，跟随应用或服务器桌面的明暗主题。

可用鼠标选择，或聚焦后按空格展开。方向键移动高亮，Home 和 End 跳到首尾选项，Enter 确认。Escape 关闭列表并保留原值，Tab 移到下一个控件。在设置弹窗内，Escape 会先关闭已展开的下拉列表，再关闭弹窗。

音量为 100% 等长列表首次展开时，现在会将当前选项滚动到可见位置，同时保留选择框焦点和外层页面的滚动位置。

## Windows 启动

Windows 安装包包含全用户安装后无法从 Program Files 启动的修复。WebView2 数据保存在当前用户的 `%LOCALAPPDATA%\Arcnix\WebView2`，不再尝试写入程序旁边的目录。

如果首批 0.3.13 安装后无法打开，请下载 **0.3.14 安装器**并覆盖安装。已有服务器和设置继续保存在 `%APPDATA%\Arcnix\config.json`。使用 `--config` 时，应用继续读取指定的文件。

桌面 WebView 宿主同时升级至 Wry 0.58.2。下载页提供 Windows x64、macOS Apple Silicon 和 Intel、Linux x64 和 ARM64 安装包，以及 SHA-256 校验文件。

[下载阿牛桌面 0.3.14](https://github.com/arcnix-org/arcnix/releases/tag/v0.3.14) · [在 GitHub 查看完整更新记录](https://github.com/arcnix-org/arcnix/blob/v0.3.14/CHANGELOG.md)
