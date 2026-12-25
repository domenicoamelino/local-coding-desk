---
layout: default
title: Local Coding Desk
---

# Local Coding Desk

## MVP.4 · Browser workspace

[Open the desk and connect ChatGPT](mvp-web.md). Select a registered project and Expert model, approve a local Build and review the browser results. On a configured Windows PC run **scripts/Open Desk.cmd**.

## MVP.3 · OpenAI Expert

[Plan and review with ChatGPT](mvp-expert.md) using an owner-operated PC and the [isolated MVP.2 server engine](mvp-engine.md). Qwen handles development and browser checks. Each cloud handoff and Build requires owner action.

## MVP.1 Â· Server foundation

Start with the [preflight guide](mvp-foundation.md), [migration inventory](mvp-audit.md) and [backup verification](mvp-recovery.md). This milestone validates portable profiles offline. This offline preflight does not start the WebUI or transfer any data.

## Existing Windows tools

### Single-agent OpenCode Build

For the browser workflow start with [installation](browser-testing.md) and [Smart Vision and acceptance checks](visual-validation.md). Launch OpenCode Browser.cmd before making edits. The older Peers workflow below is optional.

### Peers workflow

Build from a Windows PC with a private Gemma server. OpenCode runs a Tech Lead and a Developer. Agent Traffic shows their work and lets you steer a stalled request.

1. [Install OpenCode, connect a server and try a disposable project](setup.md)
2. [Understand the agents, permissions and Supervisor](architecture.md)
3. [Read the operator guide](https://github.com/domenicoamelino/local-coding-desk/blob/main/Peers.md)
4. [Review open issues and the latest engineering handoff](https://github.com/domenicoamelino/local-coding-desk/blob/main/HANDOFF.md)

**Experimental release.** Verify the final files yourself. The Supervisor can display Review required even after a failing check. This website contains documentation only. Open the private URL printed by your Windows launcher to control a session.
