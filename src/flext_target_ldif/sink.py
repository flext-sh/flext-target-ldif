"""LDIF sink of the target-ldif Singer target.

Copyright (c) 2026 FLEXT Team. All rights reserved.
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

from flext_ldif import ldif

from flext_target_ldif import FlextTargetLdifSettings, settings, u

if TYPE_CHECKING:
    from collections.abc import MutableSequence

    from flext_target_ldif import p, t


class FlextTargetLdifSink:
    """Writes the records of one stream to one LDIF file of this run.

    ``flext-ldif`` owns the entry and its text. A new run never opens the file of an
    earlier run: an incremental run carries only new records, and writing over the
    earlier file would lose the others.
    """

    def __init__(
        self,
        *,
        stream_name: str,
        schema: t.JsonMapping,
        key_properties: t.StrSequence,
        target_config: t.JsonMapping,
    ) -> None:
        """Bind the sink to its stream and to the file of this run.

        Args:
            stream_name: Name of the Singer stream.
            schema: Singer schema of the stream.
            key_properties: Key properties of the stream.
            target_config: Flat target configuration; it wins over the settings.

        """
        self.stream_name = stream_name
        self.schema = schema
        self.key_properties = key_properties
        self.settings = FlextTargetLdifSettings.model_validate({
            "TargetLdif": {
                **settings.TargetLdif.model_dump(),
                **target_config,
            },
        }).TargetLdif
        self.path = Path(self.settings.output_path) / (
            self.settings.file_naming_pattern.format(
                stream_name="".join(
                    char if char.isalnum() or char in "-_" else "_"
                    for char in stream_name
                ),
                timestamp=u.now().strftime("%Y%m%dT%H%M%S%f"),
            )
        )
        self._pending: MutableSequence[p.Ldif.Entry] = []
        self._opened = False

    @staticmethod
    def start_drain() -> t.Meltano.MutableContainerValueMapping:
        """Open a drain cycle.

        Returns:
            The drain context passed to ``process_batch``.

        """
        return {}

    def process_record(
        self,
        record: t.Meltano.MutableContainerValueMapping,
        context: t.Meltano.MutableContainerValueMapping,
    ) -> None:
        """Turn one record into an entry and keep it until the next drain.

        Args:
            record: Singer record payload.
            context: Singer record context, unused.

        Raises:
            ValueError: If the record does not make a valid entry.

        """
        _ = context
        payload = u.json_mapping_adapter().validate_python(record)
        try:
            dn = self.settings.dn_template.format(**payload)
        except KeyError as exc:
            msg = f"a record of {self.stream_name} has no {exc} for its DN"
            raise ValueError(msg) from exc
        entry = ldif.create_entry(
            dn,
            {
                self.settings.attribute_mapping.get(name, name): (
                    [str(item) for item in value]
                    if isinstance(value, list)
                    else [str(value)]
                )
                for name, value in payload.items()
                if name != "dn" and value is not None
            },
        )
        if entry.failure:
            raise ValueError(entry.error)
        self._pending.append(entry.value)

    def process_batch(self, context: t.Meltano.MutableContainerValueMapping) -> None:
        """Append the pending entries to the file of this run.

        The first batch creates the file and fails if it already exists.

        Args:
            context: Singer batch context, unused.

        Raises:
            ValueError: If the entries have no LDIF text.

        """
        _ = context
        if not self._pending:
            return
        text = ldif.write_to_string(self._pending)
        if text.failure:
            raise ValueError(text.error)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a" if self._opened else "x", encoding="utf-8") as output:
            output.write(text.value if self._opened else f"version: 1\n\n{text.value}")
        self._opened = True

    def mark_drained(self) -> None:
        """Forget the entries already written."""
        self._pending.clear()


__all__: list[str] = ["FlextTargetLdifSink"]
