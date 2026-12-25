---
layout: default
title: MVP.1 installation audit
---

# Migration inventory and decisions

[Foundation](mvp-foundation.md) · [Recovery](mvp-recovery.md)

This is a point-in-time audit of the UM870 reference installation and its Windows client. It contains no host addresses, archive locations, credentials or customer data. Existing working paths are intentionally kept in place.

## Preserve and reuse

| Existing asset | Disposition |
|---|---|
| Windows global OpenCode 2.6.6 and registered browser kit | Keep available. Reuse scoped browser grants, native dialog handling, baseline comparisons, evidence and owner review. |
| Windows startup watcher and SSH tunnel | Preserve for the Windows workflow. A server job must eventually survive laptop disconnection. |
| Existing Peers launchers, Supervisor and Agent Traffic | Retain in their original positions as historical implementations. Extract useful events and recovery patterns later. Do not start a parallel Peers workflow. |
| Older Windows trials and Linux Plan and Build pilot | Archive privately, leave originals and current service definitions unchanged. Keep rollback separate from the new runtime. |
| Linux OpenCode service, project manager, workspaces, approvals and workflow databases | Keep intact. No automatic import into the new product. Future migration requires explicit selections and before/after verification. |
| SMARTINI’s worker, Open WebUI, Ollama and RAM gateway | External infrastructure dependencies on this host. Keep independent and optional for standalone installations. |
| Uncommitted projects and paired folders | Never clean, overwrite, synchronize or assume that a dirty checkout represents the accepted reference. |

The initial migration archive is an operational backup outside the public repository. Existing experimental sources remain available in Git. The new server has no dependencies on the Peers launcher or Windows paths.

## Platform findings

- Windows used Python 3.12.10, Node.js 24.24.0 and OpenCode 2.6.6. The browser package pins Playwright 1.66.1.
- The UM870 reported Python 3.14.4, Git 2.53.0, Docker 29.9.1 and a user-local OpenCode 2.4.5 binary. The remote noninteractive PATH omitted that binary, Node, npm and Codex. PATH discovery is not a full inventory.
- Cached images included Node 24, Python 3.12, PostgreSQL 17 and Playwright 1.56.1. The browser image and package versions differ. Before live use, test a matched browser and package in a new isolated environment. Do not upgrade the running installation in place.
- The 128K Qwen 3.6 35B tag was present. A tag alone does not demonstrate tool, vision, memory or throughput compatibility. Validate actual context, output and image handling separately.
- The worker policy was normal with an 8192 MiB available-memory floor. The gateway admits or rejects requests according to current headroom. It does not reserve projected model memory across competing callers. The proposed 12288 MiB coding headroom and one-heavy-job limit are inactive profile values. The shared profile uses the gateway on loopback port 11435. Never route around the guard to fix a capacity error.
- Keep existing manager sockets and Tailscale routes unchanged. A future endpoint must be allocated after checking listeners, authentication and route ownership. No new port has been assigned.

## Expert feasibility

The first target is an owner-initiated interactive Codex review with ChatGPT sign-in, subject to eligibility and limits. [Codex authentication](https://developers.openai.com/codex/auth/) distinguishes account sign-in from API keys. [Non-interactive execution](https://developers.openai.com/codex/noninteractive/) can use saved CLI authentication. This does not establish that a given subscription supports an unattended server deployment. OpenAI recommends API keys for programmatic workflows. A future unattended expert should use an explicitly enabled, budgeted API adapter unless an appropriate alternative has been verified.

[Subscription allowances and API billing](https://developers.openai.com/codex/pricing/) are separate. No usage projection guarantees a number of features per month. For the API path, require explicit opt-in, a server-side secret outside Git, per-run and monthly limits, and a hard stop when usage cannot be checked. Never copy a laptop's ChatGPT login into the server or expose an expert endpoint on a public interface.

For either route, let local software collect progress, timings and a bounded evidence summary. Require owner consent for each permitted class of cloud transfer. Keep raw logs, credentials, complete repositories and private screenshots local by default. Local image grants never authorize cloud transfer. The expert can ask for a targeted missing artifact. The developer retains implementation and testing responsibility.

MVP.1 tested neither a subscription login nor a paid request. Provider selection in the profile is descriptive. No adapter or paid fallback is active.

## Before the next milestone

Keep engine tests isolated. Resolve the OpenCode and Playwright version gaps before running model-driven tests. Verify network isolation, owner gates and memory admission using disposable fixtures. Check that SMARTINI’s health is unchanged. Deployment, real project changes and charging an API account are outside this milestone.
