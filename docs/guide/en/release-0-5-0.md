---
title: "Arcnix 0.5.0 release notes"
description: "Manage SSH port forwarding and host keys, download files from the built-in browser and handle file transfers in bulk."
order: 20
---

## SSH connections

- Open **Port forwarding** in the server workbench to manage local, remote and dynamic SOCKS5 forwarding. Rules are saved per server and can start automatically when you connect.
- If a server’s SSH host key changes, verify the new fingerprint before accepting it. You can also remove saved trust records that are no longer in use.

## Downloads and file transfers

- The built-in browser can download files to your computer’s Downloads folder. Starting a download no longer triggers a false SSH tunnel error.
- Use the toolbar in the upload or download details for the selected server to pause or resume eligible transfers, retry failed items or clear completed entries.

[Download Arcnix 0.5.0](/downloads/) · [Full release notes on GitHub](https://github.com/arcnix-org/arcnix/releases/tag/v0.5.0)
