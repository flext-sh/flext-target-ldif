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
├── sink.py           # FlextTargetLdifSink — one LDIF file per stream and run
├── cli.py
├── constants.py typings.py protocols.py models.py utilities.py   # AUTO-GENERATED facets
└── _utilities/
```

## Code Map

| Symbol                   | Kind   | Location    | Role                                           |
| ------------------------ | ------ | ----------- | ---------------------------------------------- |
| `FlextTargetLdifService` | class  | `api.py`    | `FlextMeltanoTargetServiceBase`                |
| `FlextTargetLdifSink`    | class  | `sink.py`   | record to entry; `flext-ldif` owns the text    |

## Anti-Patterns / Gotchas

- **A run never writes over the file of another run.** The name carries `{timestamp}`; with
  a fixed `file_naming_pattern` the second run fails instead of erasing the first file.
- The sink raises when it cannot store a record. A hidden failure moves the saved
  position, and no later run sends that record again (ADR-006).

## Conventions (specific to this package)

- Config/settings canonical pattern: ADR-005 (SSOT) and ADR-024 (DI config contract).
- Codemod governance (ast-grep + make mod): ADR-014.

## Commands

```bash
make setup
make check
make tests
```
