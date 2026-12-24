# AGENTS.md — flext-target-ldif

Law: `~/.agents/rules/law.md`. Workspace contract: the branch-matched
[FLEXT root](https://github.com/flext-sh/flext/blob/0.12.0-dev/AGENTS.md)
(`../AGENTS.md` inside the workspace). This file holds only this package's facts.

**Package:** `flext_target_ldif` · deps: `flext-core`, `flext-ldif`, `flext-meltano`,
`flext-observability`

## Overview

Singer **target** (loader) writing LDIF output. Thin driver over `flext-meltano`
(ADR-006), delegating serialization to `flext-ldif`.

## Structure

```text
src/flext_target_ldif/
├── api.py            # FlextTargetLdifService(FlextMeltanoTargetServiceBase)
├── target.py         # FlextTargetLdif — config merge, output-dir creation, sink selection
├── writer.py         # LDIF writer (serialization)
├── cli.py errors.py
├── constants.py typings.py protocols.py models.py utilities.py   # AUTO-GENERATED facets
└── _utilities/
```

## Code Map

| Symbol                   | Kind   | Location    | Role                                           |
| ------------------------ | ------ | ----------- | ---------------------------------------------- |
| `FlextTargetLdifService` | class  | `api.py`    | `FlextMeltanoTargetServiceBase`                |
| `FlextTargetLdif`        | class  | `target.py` | config merge + sink selection                  |
| writer                   | module | `writer.py` | LDIF serialization (delegates to `flext-ldif`) |

## Anti-Patterns / Gotchas

- `target.py` persists merged settings in `self._config`; **sink/config code must not
  read an unbound bare `settings`** (a known settings-fallout bug pattern).

## Conventions (specific to this package)

- Config/settings canonical pattern: ADR-005 (SSOT) and ADR-024 (DI config contract).
- Codemod governance (ast-grep + make mod): ADR-014.

## Commands

```bash
make setup
make check
make tests
```
