---
title: "Arcnix 0.6.2 release notes"
description: "Keyboard-interactive SSH password login, authentication-specific credential settings, and macOS desktop settings sync fixes."
order: 23
---

## SSH authentication

- Added support for `keyboard-interactive` password authentication so servers such as macOS OpenSSH sign in when standard password auth is disabled.
- Server creation and editing now display authentication-specific credential inputs and remember-credential controls for password and private key profiles; saved secrets stay in the system keyring and are never written to the config file.
- Remembering credentials now requires verifying and saving the server's SSH host fingerprint first, preventing unexpected re-prompts after choosing one-time trust.

## macOS remote desktop sync

- Fixed desktop settings synchronization on macOS SSH servers by removing GNU tool assumptions and normalizing BSD byte-length formatting while keeping file locking, atomic writes, and version-conflict checks.

[Download Arcnix 0.6.2](/downloads/) · [Full release notes on GitHub](https://github.com/arcnix-org/arcnix/releases/tag/v0.6.2)
