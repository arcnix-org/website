---
title: "阿牛桌面 0.3.17 更新说明"
description: "修复升级成功后仍显示旧错误的问题，并改善 macOS 13 上的弹出菜单兼容性。"
order: 17
---

## 更新状态

旧版升级成功后，「关于」可能已显示新版本，更新页却还显示上一次的权限错误，右下角也提示「上次更新未完成」。现在启动时会忽略目标版本等于或低于当前版本的失败记录。检查确认已是最新版后，也会清除错误提示。

## macOS 13 菜单

在尚未支持原生 HTML 弹出层的 macOS 13 WebKit 上，弹出菜单现在有了兼容实现。

[下载阿牛桌面 0.3.17](https://github.com/arcnix-org/arcnix/releases/tag/v0.3.17) · [查看完整更新记录](https://github.com/arcnix-org/arcnix/blob/v0.3.17/CHANGELOG.md)
