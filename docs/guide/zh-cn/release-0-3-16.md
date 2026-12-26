---
title: "阿牛桌面 0.3.16 更新说明"
description: "修复 Windows 受保护目录中的重启安装失败，以及下载进度页面的按钮宽度。"
order: 16
---

## Windows 更新

如果旧版点击「重启并安装」后提示安装目录不可写，请从[阿牛桌面 0.3.16 发布页](https://github.com/arcnix-org/arcnix/releases/tag/v0.3.16)下载 Windows 安装器，手动运行一次，覆盖现有安装。已有服务器和设置会保留。

从 0.3.16 开始，阿牛桌面会在下载前检查安装目录的写入权限。安装在 Program Files 等受保护目录时，会自动选择并校验官方安装器。点击「重启并安装」后，按 Windows 提示授权即可。如果取消安装，原版本会重新打开。

## 下载按钮

更新弹窗和设置页里的「取消下载」现在按文字宽度显示。「立即检查」也采用相同布局，进度条继续占满可用宽度。

[在 GitHub 查看完整更新记录](https://github.com/arcnix-org/arcnix/blob/v0.3.16/CHANGELOG.md)
