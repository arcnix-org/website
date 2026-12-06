---
title: "Arcnix 0.6.0 release notes"
description: "A global AI assistant, server investigations, terminal command history and Linux process actions."
order: 21
---

## AI assistant

Configure the provider, model and endpoint in the main application’s global **Settings → AI assistant**. All servers share this configuration; API keys are stored in your computer’s system keychain. Supported providers include Anthropic, OpenAI, Gemini, DeepSeek and local Ollama, alongside other presets and OpenAI-compatible endpoints.

Describe a task to generate a command, or select terminal text to explain it. Inserted suggestions wait for you to press Enter. **Investigate** reads processes, services, disk usage and recent logs from the connected server and sends the displayed results to your selected provider. Changes are proposed as tasks for you to review and start.

## Terminal and monitoring

- Search saved quick commands and shell history beside the terminal, insert or run a command, and save history entries as quick commands. Timestamped Bash multiline entries keep their conditions and loops together.
- On Linux servers, inspect process details, copy the command line, open the working folder, or end a process with SIGTERM or SIGKILL. Ending requires Python 3.9+ and Linux pidfd support; process identity is rechecked and SSH sessions are protected.
- The built-in browser can temporarily trust one certificate for one host after you inspect its fingerprint. Exceptions last until Arcnix closes.

[Download Arcnix 0.6.0](/downloads/) · [Full release notes on GitHub](https://github.com/arcnix-org/arcnix/releases/tag/v0.6.0)
