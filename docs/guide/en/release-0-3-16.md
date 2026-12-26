---
title: "Arcnix 0.3.16 release notes"
description: "Install verified updates in protected Windows folders and see the updated download controls."
order: 16
---

## Windows updates

If an older version shows “Application directory is not writable” when you choose **Restart and install**, download the Windows installer from the [Arcnix 0.3.16 release page](https://github.com/arcnix-org/arcnix/releases/tag/v0.3.16) and run it once over your existing installation. Your servers and settings are preserved.

Starting with 0.3.16, Arcnix checks whether it can write to its installation folder. For a protected folder such as Program Files, it downloads and verifies the official installer. Choose **Restart and install** to start setup and approve the Windows administrator prompt. If you cancel setup, Arcnix reopens the previous version.

## Download controls

**Cancel download** now fits its label in the update dialog and settings page. **Check now** also fits its label, while the progress bar still uses the available width.

[Full changelog on GitHub](https://github.com/arcnix-org/arcnix/blob/v0.3.16/CHANGELOG.md)
