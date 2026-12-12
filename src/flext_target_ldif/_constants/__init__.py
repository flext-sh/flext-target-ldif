# AUTO-GENERATED FILE — Regenerate with: make check
"""Flext Target Ldif. Constants package.

Copyright (c) 2026 FLEXT Team. All rights reserved.
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from flext_core.lazy import install_lazy_exports

if TYPE_CHECKING:
    from flext_target_ldif._constants.base import FlextTargetLdifConstantsBase
    from flext_target_ldif._constants.values import FlextTargetLdifConstantsValues


_LAZY_IMPORTS: dict[str, str | tuple[str, str]] = {
    "FlextTargetLdifConstantsBase": ".base",
    "FlextTargetLdifConstantsValues": ".values",
}
__all__ = ("FlextTargetLdifConstantsBase", "FlextTargetLdifConstantsValues")

install_lazy_exports(__name__, globals(), _LAZY_IMPORTS)
