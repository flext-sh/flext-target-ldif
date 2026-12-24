# AUTO-GENERATED FILE — Regenerate with: make check
"""Flext Target Ldif. Protocols package.

Copyright (c) 2026 FLEXT Team. All rights reserved.
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from flext_core.lazy import install_lazy_exports

if TYPE_CHECKING:
    from flext_target_ldif._protocols.config import FlextTargetLdifProtocolsConfig


_LAZY_IMPORTS: dict[str, str | tuple[str, str]] = {
    "FlextTargetLdifProtocolsConfig": ".config",
}
__all__ = ("FlextTargetLdifProtocolsConfig",)

install_lazy_exports(__name__, globals(), _LAZY_IMPORTS)
