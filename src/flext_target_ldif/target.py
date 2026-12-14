"""Main Singer Target implementation for LDIF output.

Copyright (c) 2025 FLEXT Team. All rights reserved.
SPDX-License-Identifier: MIT

"""

from __future__ import annotations

from collections.abc import MutableMapping
from pathlib import Path
from typing import TYPE_CHECKING, override

import flext_target_ldif
from flext_target_ldif import FlextTargetLdifSink, t

if TYPE_CHECKING:
    from collections.abc import Callable


class FlextTargetLdif:
    """Singer target for writing data to LDIF format."""

    name: str = "target-ldif"

    @override
    def __init__(
        self,
        settings: t.JsonMapping | None = None,
        validate_config: bool = False,
    ) -> None:
        """Initialize the LDIF target.

        Args:
            settings: Optional target settings merged over the defaults.
            validate_config: Whether to validate the merged configuration.

        """
        defaults: t.JsonMapping = {
            "file_naming_pattern": "{stream_name}_{timestamp}.ldif",
            "dn_template": "uid={uid},ou=users,dc=example,dc=com",
            "output_path": "./output",
        }
        # NOTE (multi-agent): mro-rn88 — persist the merged config on the instance so
        # resolve_sink/validate_config read self._config (was an undefined bare
        # `settings`).
        self._config: t.JsonMapping = {**defaults, **(settings or {})}
        self.sinks: MutableMapping[str, FlextTargetLdifSink] = {}
        if validate_config:
            self.validate_config()
        output_path_raw = self._config.get("output_path", "./output")
        output_path_str = (
            output_path_raw if isinstance(output_path_raw, str) else "./output"
        )
        output_path = Path(output_path_str)
        output_path.mkdir(parents=True, exist_ok=True)

    @property
    def settings(self) -> t.JsonMapping:
        """The merged target configuration mapping."""
        # NOTE (multi-agent): mro-rn88 — public accessor for the merged config that
        # tests read as target.settings[...]; backed by the instance _config.
        return self._config

    @property
    def cli(self) -> Callable[..., int]:
        """The CLI entry point for this target."""
        return flext_target_ldif.main

    @property
    def config_jsonschema(self) -> t.JsonMapping:
        """The JSON schema for configuration."""
        return flext_target_ldif.FlextTargetLdifSettings.model_json_schema()

    @property
    def default_sink_class(self) -> type[FlextTargetLdifSink]:
        """The default sink class for this target."""
        sink_cls: type[FlextTargetLdifSink] = FlextTargetLdifSink
        return sink_cls

    def resolve_sink(
        self, stream_name: str, schema: t.JsonMapping
    ) -> FlextTargetLdifSink:
        """Resolve the cached sink for the given stream, creating it on first use.

        Args:
            stream_name: Name of the Singer stream to drain.
            schema: Singer schema for the stream.

        Returns:
            The sink bound to this target for the stream.

        """
        if stream_name not in self.sinks:
            self.sinks[stream_name] = FlextTargetLdifSink(
                target_config=self._config,
                stream_name=stream_name,
                schema=schema,
            )
        return self.sinks[stream_name]

    def validate_config(self, config: t.JsonMapping | None = None) -> None:
        """Validate the target configuration.

        Args:
            config: Optional configuration mapping to validate; defaults
                to the merged instance configuration.

        Raises:
            ValueError: If an explicit config omits the required output
                file or the settings model rejects the values.

        """
        config_dict = dict(config) if config is not None else dict(self._config)
        if config is not None and "output_file" not in config_dict:
            msg = "Output file is required"
            raise ValueError(msg)
        allowed_fields: set[str] = {
            "output_file",
            "output_path",
            "file_naming_pattern",
            "dn_template",
            "attribute_mapping",
            "ldif_options",
            "schema_validation",
            "line_length",
            "base64_encode",
            "include_timestamps",
        }
        filtered_config: t.MutableJsonMapping = {
            k: v for k, v in config_dict.items() if k in allowed_fields
        }
        if "output_file" not in filtered_config:
            filtered_config["output_file"] = "output.ldif"
        # NOTE (multi-agent): mro-rn88 — wrap under the TargetLdif namespace so the
        # domain
        # validator runs (a flat dict is dropped by extra="ignore").
        flext_target_ldif.FlextTargetLdifSettings.model_validate({
            "TargetLdif": filtered_config
        })


__all__: list[str] = ["FlextTargetLdif"]
