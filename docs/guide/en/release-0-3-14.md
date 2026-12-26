---
title: "Arcnix 0.3.14 release notes"
description: "Settings dropdowns support light and dark themes, keyboard navigation and a fix for Windows installations that will not start."
order: 14
---

## Settings dropdowns

Settings now use Sapid Select for dropdowns such as refresh intervals, connection timeouts, terminal fonts and player volume. They follow the application or server desktop's light or dark theme.

Use the mouse or open a focused dropdown with Space. The arrow keys move the highlight, Home and End jump to the first and last options, and Enter confirms. Escape closes the list without changing the saved value; Tab moves to the next control. In a settings dialog, Escape closes an open dropdown before closing the dialog.

Long lists now scroll the current option into view when opened, including player volume at 100%. Opening the list preserves the dropdown's focus and the surrounding page's scroll position.

## Windows startup

The Windows package includes the fix for all-users installations that could not start from Program Files. WebView2 data is stored in the current user's `%LOCALAPPDATA%\Arcnix\WebView2` instead of beside the executable.

If an early 0.3.13 installation will not open, download the **0.3.14 installer** and install it over the existing version. Existing servers and settings remain in `%APPDATA%\Arcnix\config.json`. With `--config`, Arcnix continues to read the file you specify.

The desktop WebView host also updates to Wry 0.58.2. Downloads include Windows x64, macOS Apple Silicon and Intel, and Linux x64 and ARM64 packages, with SHA-256 checksums.

[Download Arcnix 0.3.14](https://github.com/arcnix-org/arcnix/releases/tag/v0.3.14) · [Full changelog on GitHub](https://github.com/arcnix-org/arcnix/blob/v0.3.14/CHANGELOG.md)
