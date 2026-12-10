---
title: "阿牛桌面 0.6.2 更新说明"
description: "支持 SSH keyboard-interactive 密码认证、按认证方式显示凭据设置，并修复 macOS 远程桌面设置同步。"
order: 23
---

## SSH 认证与凭据

- SSH 密码登录新增 `keyboard-interactive` 认证支持，修复部分 macOS 等服务器在账户密码正确时仍认证失败的问题。
- 新建和编辑服务器时，按密码或私钥认证方式显示对应输入框及记住凭据选项；凭据保存在系统凭据库中，不写入配置文件。
- 记住凭据时要求先核对并保存 SSH 主机指纹，避免选择「仅本次信任」后下次仍需重新输入密码。

## macOS 远程桌面同步

- 修复 macOS 远程桌面设置同步依赖 GNU 工具及文件长度格式不兼容的问题，同时保留文件锁、原子写入和版本冲突校验。

[下载阿牛桌面 0.6.2](/zh-cn/downloads/) · [在 GitHub 查看完整发布说明](https://github.com/arcnix-org/arcnix/releases/tag/v0.6.2)
