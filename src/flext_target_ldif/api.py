"""FLEXT service orchestrator for target-ldif.

Thin facade over ``meltano.Target`` — all infrastructure from the base via MRO.
The sink factory is declared, never overridden.

Copyright (c) 2025 FLEXT Team. All rights reserved.
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

from typing import Annotated, ClassVar

from flext_meltano import FlextMeltanoTargetServiceBase

from flext_target_ldif import FlextTargetLdifServiceRuntime, c, m, p, t


class FlextTargetLdifService(FlextMeltanoTargetServiceBase):
    """Orchestrator for target-ldif. All behavior from base via MRO."""

    target_name: Annotated[t.NonEmptyStr, m.Field(description="Singer target name")] = (
        c.TargetLdif.TARGET_NAME
    )

    sink_factory: ClassVar[p.Meltano.SinkFactory] = (
        FlextTargetLdifServiceRuntime.create_sink
    )


target_ldif: FlextTargetLdifService
"""The process-wide target_ldif facade singleton; resolved on first read."""


def __getattr__(name: str) -> FlextTargetLdifService:
    """Resolve the target_ldif singleton only when it is read.

    Returns:
        The validated process-wide singleton.

    Raises:
        AttributeError: For any other name.

    """
    if name == "target_ldif":
        return FlextTargetLdifService.fetch_global()
    raise AttributeError(name)


__all__: list[str] = ["FlextTargetLdifService", "target_ldif"]
