---
layout: default
title: MVP.1 foundation and migration
---

# Server MVP Ã‚Â· foundation

[Documentation home](index.md) Ã‚Â· [Installation audit](mvp-audit.md) Ã‚Â· [Protect and recover an installation](mvp-recovery.md)

This milestone provides an offline configuration checker, a host inventory, a safe way to create an empty data layout, and role instructions. It leaves the working Windows tools available. The preflight itself does not connect to a model or launch a job.

## Run the preflight on a new computer

1. Install Git and Python 3.12 or newer. Clone the repository and enter its root. If using a local change set, confirm it includes the new files before moving to another machine.
2. Run the following in a terminal. On Linux substitute `python3` for `python`. No dependencies, network requests or provider credentials are needed after cloning.

```sh
git clone https://github.com/domenicoamelino/local-coding-desk.git
cd local-coding-desk
python -B apps/server/foundation.py check
python -B apps/server/foundation.py doctor
python -B tests/test_foundation.py
```

3. Use `config/standalone.json` for a dedicated local Ollama host. On the shared UM870 use the guarded profile explicitly. The first example assumes a local /v1 endpoint. The second selects the existing SMARTINIÃ¢â‚¬â„¢s RAM gateway. A model identifier is only a selection, never an instruction to pull or load it.

```sh
python -B apps/server/foundation.py doctor --config config/um870.json
```

4. Look for `profile_valid` and compare the fingerprint across machines. The fingerprint covers the normalized profile and both role templates. A false entry in `on_path` means that command was not discovered on this shell's PATH. It may exist in a container, another user's environment or a different directory. The check neither launches tools nor asserts deployment readiness.
5. For a rehearsal only, choose a **new** private data directory outside the clone with an existing parent. Use a user-only parent on Windows. The following example creates an empty sibling folder. Do not select an existing checkout, a system directory or an active data root.

```sh
python -B apps/server/foundation.py init --data-root ../lcd-trial --config config/standalone.json
```

6. Inspect `foundation.json` and the empty projects, workspaces, runs and state folders. The snapshot pins role hashes and configuration. It contains no credentials. Repeating init at the same path must fail. To repeat a trial, choose another empty location. No active service reads this data in MVP.1.

## Configuration and responsibilities

Keep custom profiles outside Git. Start with a copy of the closest example. Keep the schema version, approval map and all required fields. Only identifiers belong in the model fields. Never include a key, cookie, session history, Git token or password. The checker rejects unrecognized keys and unsafe path segments. Its checks are local validation, not a runtime security boundary.

| Configuration | Purpose |
|---|---|
| expert | Choose a future interactive Codex, OpenAI API or local expert adapter. The default account selection makes no paid calls. |
| developer | One OpenCode Build role. Set its endpoint, exact model tag, context and maximum output. A compatible endpoint still needs a real tool and image compatibility test. |
| capabilities | Inventory of requested tools. An entry does not install a tool or authorize its use. |
| resources | One heavy workload. A proposed 12 GiB minimum must be tested before activation. SMARTINIÃ¢â‚¬â„¢s retains its live policy. |
| storage | Four unique plain directory names below the chosen data root. |
| approvals | Fixed owner controls. Editing a role template cannot grant rights. |

Role sources live in `agents/expert/AGENTS.md` and `agents/developer/AGENTS.md`. These are versioned MVP inputs. The existing browser instructions under `browser-kit/AGENTS.md` remain active for the Windows workflow. A new snapshot is required after changing a role. Store the source revision with future runs so earlier instructions can be reconstructed.

## Intended execution path

The web application will receive the owner's request. The expert prepares a bounded brief for approval. A controller assigns a single isolated workspace to OpenCode Build. The developer runs tests and produces local evidence. The expert reviews only authorized excerpts and returns a decision. A maximum of two correction cycles precedes owner escalation. Progress events, timestamps, scope, model choices, evidence and outcomes stay in one history. A paired laptop receives only a validated source bundle after conflict checks. Git history and pushes remain separate owner decisions.

The controller owns permission enforcement. Agent messages, Markdown files, browser receipts and model outputs never substitute for owner approval. Cloud transfer requires explicit scope. If subscription access fails, stop and report it. Never fall back silently to paid API usage.

## Delivery sequence

See `architecture/components.json` for the component map and intended locations. Unbuilt locations are reservations, not installed services.

| Stage | Acceptance target |
|---|---|
| MVP.1 | Backup, migration inventory, offline profiles and provider feasibility |
| MVP.2 | Isolated development engine on Linux with approved runtimes |
| MVP.3 | [Owner-operated OpenAI Expert](mvp-expert.md), one developer, controller and bounded reviews |
| MVP.4 | [Authenticated WebUI, ChatGPT sign-in, projects and approvals](mvp-web.md) |
| MVP.4B | [Laptop folder transfer and recovery](mvp-folders.md) |
| MVP.4C | [Settings and server storage](mvp-settings.md) |
| MVP.5D | [Failed Build recovery](mvp-failed-build.md) |
| MVP.5C | [Questions, live stages and native drag checks](mvp-traffic.md) |
| MVP.5B | [Live console and sandbox preflight](mvp-traffic.md) |
| MVP.5 | [Agent Traffic, history, timing, evidence, preview and report exports](mvp-traffic.md) |
| MVP.6 | Administration, versioned role editor and capabilities |
| MVP.7 | Shared resource scheduler and optional SMARTINIÃ¢â‚¬â„¢s integration |
| MVP.8 | Paired device delivery, integrity, conflict handling and Git review |
| MVP.9 | Packaging, backup automation and clean-host installation |
| MVP.10 | Owner acceptance on real functional requests |

For approved development jobs follow the separate [MVP.2 engine guide](mvp-engine.md).
