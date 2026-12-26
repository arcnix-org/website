---
title: "Arcnix 0.3.18 release notes"
description: "File transfers automatically recover when a previously saved local folder has been deleted."
order: 18
---

## Local folders in file transfers

If you deleted the portable folder and installed Arcnix elsewhere, opening a server could show “Cannot open local directory”. Arcnix had remembered the old folder as the local side of the transfer.

Arcnix now tries the server’s default local folder, then the last global folder, your home folder and the current working directory. Once it opens a folder and reads its contents, it remembers that location for the next session.

[Download Arcnix 0.3.18](https://github.com/arcnix-org/arcnix/releases/tag/v0.3.18) · [Full changelog](https://github.com/arcnix-org/arcnix/blob/v0.3.18/CHANGELOG.md)
