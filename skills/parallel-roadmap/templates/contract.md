---
name: <contract name>
version: 1
status: draft           # draft | frozen
audience: internal      # internal: only roadmap nodes use it | public: people outside the roadmap see or use it (exports, CLI, config, routes, file formats, game content, UI flows)
approved:               # public only: date the user approved the Design section. plan.py holds the defining node until it is set
defined_by: <node id that freezes it>
---

# Contract: <name>

## Purpose

<What this interface connects, and which nodes use it.>

## Design

<Public contracts only. This is what the user reads before approving, so write it for them, not for the worker.>

- **Usage**: <for an API, the caller's code for the two or three common cases. For content (classes, skills, items, screens), one entry per item: its role and what it does, in a sentence each.>
- **Follows**: <the prior art it matches and where it differs, e.g. "reads the body like WHATWG `Response`: `text()`, `json()`, `arrayBuffer()`, `body` stream".>
- **Why each part**: <one line per parameter, field, option or item saying what needs it. A part with no reason is cut before approval.>
- **Left out**: <what a reader might expect that is not there, and why.>

## Interface

<Exact types, signatures, schema, event names or file format. Code blocks, not prose. Link to the source file once it exists.>

## Behavior

- <Rules both sides must follow: ordering, errors, limits, idempotency.>

## Stub

<Where the stub or fake lives and what it returns, so consumers can build before the real thing exists.>

## Contract tests

<Where the tests are that every implementation must pass.>

## Changes

- v1: initial.
