"""Scalar constants for flext-target-ldif.

Copyright (c) 2026 FLEXT Team. All rights reserved.
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from typing import ClassVar


class FlextTargetLdifConstantsValues:
    """Scalar constants mixed into ``c.TargetLdif``."""

    TARGET_NAME: ClassVar[str] = "target-ldif"


__all__: list[str] = ["FlextTargetLdifConstantsValues"]
