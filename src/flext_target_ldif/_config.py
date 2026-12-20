"""FlextTargetLdifConfig — frozen config singleton for flext-target-ldif (ADR-005 §7).

Model-less: business rules live in ``config/*.yaml`` under the ``TargetLdif:`` key and
are exposed through the open ``config.TargetLdif`` namespace (``extra="allow"``), with
no per-domain model. Access is ``config.TargetLdif.<domain>[<key>...]``.

Copyright (c) 2025 FLEXT Team. All rights reserved.
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

from typing import Annotated

from flext_meltano import FlextMeltanoConfig, m


class FlextTargetLdifConfig(FlextMeltanoConfig):
    """TargetLdif config auto-loaded model-less from ``config/*.yaml``.

    MRO carries ``FlextSettings`` FIRST (ENFORCE-042); the class stays a frozen,
    YAML-validated config singleton.
    """

    TargetLdif: Annotated[
        m.Meltano.MeltanoNamespace,
        m.Field(
            description=(
                "Open namespace exposing ``config/*.yaml`` under ``TargetLdif``."
            ),
        ),
    ] = m.Meltano.MeltanoNamespace()


config: FlextTargetLdifConfig
"""The process-wide frozen config singleton; resolved on first read."""


def __getattr__(name: str) -> FlextTargetLdifConfig:
    """Resolve the config singleton only when it is read.

    Returns:
        The validated process-wide singleton.

    Raises:
        AttributeError: For any other name.

    """
    if name == "config":
        return FlextTargetLdifConfig.fetch_global()
    raise AttributeError(name)


__all__: list[str] = ["FlextTargetLdifConfig", "config"]
