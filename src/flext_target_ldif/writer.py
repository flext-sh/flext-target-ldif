"""LDIF writer for flext-target-ldif.

Copyright (c) 2025 Flext. All rights reserved.
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

import base64
from collections.abc import Mapping, MutableMapping, Sequence
from pathlib import Path
from typing import TYPE_CHECKING, TextIO, override

import flext_target_ldif
from flext_target_ldif import FlextTargetLdifWriterError, c, t

if TYPE_CHECKING:
    from typing import ClassVar, Self

    from flext_target_ldif import p


if TYPE_CHECKING:
    import types


class FlextTargetLdifWriter:
    """Writer for converting data records to LDIF format."""

    _SAFE_EXCEPTIONS: ClassVar[tuple[type[Exception], ...]] = (
        *c.Meltano.SINGER_SAFE_EXCEPTIONS,
        FlextTargetLdifWriterError,
    )

    @override
    def __init__(
        self,
        output_file: Path | str | None = None,
        ldif_options: t.JsonMapping | None = None,
        dn_template: str | None = None,
        attribute_mapping: Mapping[str, str] | None = None,
        schema: Mapping[str, t.JsonValue | Sequence[str]] | None = None,
    ) -> None:
        """Initialize the LDIF writer using flext-ldif infrastructure.

        Args:
            output_file: Path of the LDIF file to write; defaults to the
                canonical output file.
            ldif_options: Writer options (``line_length``,
                ``base64_encode``, ``include_timestamps``).
            dn_template: Format template deriving the DN from each record.
            attribute_mapping: Source field to LDIF attribute mapping.
            schema: Optional Singer schema for the records.

        """
        self.output_file = Path(output_file or c.TargetLdif.DEFAULT_OUTPUT_FILE)
        self.ldif_options = ldif_options or {}
        self.dn_template = dn_template or c.TargetLdif.DEFAULT_DN_TEMPLATE
        self.attribute_mapping = attribute_mapping or {}
        self.schema = schema or {}
        line_length_val = self.ldif_options.get(
            "line_length",
            c.TargetLdif.DEFAULT_LINE_LENGTH,
        )
        if isinstance(line_length_val, int):
            self.line_length: int = line_length_val
        elif isinstance(line_length_val, (str, float)):
            self.line_length = int(line_length_val)
        else:
            self.line_length = c.TargetLdif.DEFAULT_LINE_LENGTH
        base64_val = self.ldif_options.get("base64_encode", False)
        self.base64_encode: bool = bool(base64_val)
        timestamps_val = self.ldif_options.get("include_timestamps", True)
        self.include_timestamps: bool = bool(timestamps_val)
        self._records: list[t.JsonMapping] = []
        self._record_count = 0
        self._ldif_entries: list[Mapping[str, str | Mapping[str, Sequence[str]]]] = []
        self._file_handle: TextIO | None = None

    def __enter__(self) -> Self:
        """Context manager entry.

        Returns:
            The writer with its output file opened.

        """
        self.open()
        return self

    def __exit__(
        self,
        _exc_type: type[BaseException] | None,
        _exc_val: BaseException | None,
        _exc_tb: types.TracebackType | None,
    ) -> None:
        """Context manager exit."""
        self.close()

    @property
    def record_count(self) -> int:
        """The number of records written."""
        return self._record_count

    def close(self) -> p.Result[bool]:
        """Close the output file and write all collected records.

        Returns:
            The outcome of writing the collected records and closing the
            file.

        """

        def _run_close() -> p.Result[bool]:
            self._ldif_entries = []
            for record in self._records:
                entry = self._convert_record_to_entry(record)
                self._ldif_entries.append(entry)
            self._write_entries_to_file()
            if self._file_handle is not None:
                self._file_handle.close()
                self._file_handle = None
            return flext_target_ldif.r[bool].ok(value=True)

        try:
            return _run_close()
        except c.Meltano.SINGER_SAFE_EXCEPTIONS as exc:
            self._file_handle = None
            return flext_target_ldif.e.fail_operation(
                "close LDIF file", exc, result_type=flext_target_ldif.r[bool]
            )

    def open(self) -> p.Result[bool]:
        """Open the output file for writing.

        Returns:
            The outcome of opening the output file.

        """
        try:
            self.output_file.parent.mkdir(parents=True, exist_ok=True)
            self._file_handle = self.output_file.open("w", encoding=c.DEFAULT_ENCODING)
            return flext_target_ldif.r[bool].ok(value=True)
        except c.Meltano.SINGER_SAFE_EXCEPTIONS as exc:
            return flext_target_ldif.e.fail_operation(
                "open LDIF file", exc, result_type=flext_target_ldif.r[bool]
            )

    def write_record(self, record: t.JsonMapping) -> p.Result[bool]:
        """Write a record to the LDIF file buffer.

        Args:
            record: Singer record payload to write.

        Returns:
            The outcome of buffering the record.

        """

        def _run_write_record() -> p.Result[bool]:
            # mro-p68a.9 (codex): validate before opening so rejected records
            # cannot leave an auto-opened output handle behind.
            self.generate_dn(record)
            if self._file_handle is None:
                open_result = self.open()
                if not open_result.success:
                    return flext_target_ldif.e.fail_operation(
                        "write record",
                        open_result.error,
                        result_type=flext_target_ldif.r[bool],
                    )
            self._records.append(dict(record))
            self._record_count += 1
            return flext_target_ldif.r[bool].ok(value=True)

        try:
            return _run_write_record()
        except FlextTargetLdifWriter._SAFE_EXCEPTIONS as exc:
            return flext_target_ldif.e.fail_operation(
                "write record", exc, result_type=flext_target_ldif.r[bool]
            )

    def _convert_record_to_entry(
        self,
        record: t.JsonMapping,
    ) -> Mapping[str, str | Mapping[str, Sequence[str]]]:
        """Convert a single record to LDIF entry format.

        Conversion defects (bad DN field, unmappable attribute) propagate to
        the caller, which reports them as a typed failure.

        Args:
            record: Singer record payload to convert.

        Returns:
            The LDIF entry with its DN and stringified attributes.

        """
        dn = self.generate_dn(record)
        attributes: t.MutableJsonMapping = {}
        for key, value in record.items():
            if key != "dn":
                mapped_key = self.attribute_mapping.get(key, key)
                attributes[mapped_key] = value
        attr_dict: MutableMapping[str, Sequence[str]] = {}
        for key, value in attributes.items():
            if isinstance(value, list):
                attr_dict[key] = [str(v) for v in value]
            else:
                attr_dict[key] = [str(value)]
        return {"dn": dn, "attributes": attr_dict}

    def generate_dn(self, record: t.JsonMapping) -> str:
        """Generate DN from record using template.

        Args:
            record: Singer record payload supplying the DN template fields.

        Returns:
            The DN rendered from the template.

        Raises:
            FlextTargetLdifWriterError: If the record lacks a field
                required by the DN template.

        """
        try:
            return self.dn_template.format(**record)
        except KeyError as e:
            msg: str = f"Missing required field for DN generation: {e}"
            raise FlextTargetLdifWriterError(msg) from e

    @staticmethod
    def needs_base64_encoding(value: str) -> bool:
        """Check if a value needs base64 encoding.

        Args:
            value: Attribute value to inspect.

        Returns:
            Whether the value starts with a reserved character, is not
            ASCII, or contains a line break.

        """
        if value and value[0] in {" ", ":"}:
            return True
        try:
            value.encode("ascii")
        except UnicodeEncodeError:
            return True
        return "\n" in value or "\r" in value

    def write_attribute(self, attr_name: str, value: str) -> None:
        """Write an attribute to the file handle.

        Args:
            attr_name: LDIF attribute name.
            value: Attribute value, base64-encoded when required.

        Raises:
            ValueError: If the file handle is not open.

        """
        if self._file_handle is None:
            msg = "File handle is not open"
            raise ValueError(msg)
        if self.needs_base64_encoding(value):
            encoded = base64.b64encode(value.encode(c.DEFAULT_ENCODING)).decode("ascii")
            self._file_handle.write(f"{attr_name}:: {encoded}\n")
        else:
            self._file_handle.write(f"{attr_name}: {value}\n")

    def _write_entries_to_file(self) -> None:
        """Write LDIF entries to file."""
        with self.output_file.open("w", encoding=c.DEFAULT_ENCODING) as f:
            f.write("version: 1\n")
            if self.include_timestamps:
                f.write(f"# Generated on: {flext_target_ldif.u.now().isoformat()}\n")
            f.write("\n")
            for entry in self._ldif_entries:
                dn_obj = entry.get("dn", "")
                dn_str = str(dn_obj) if dn_obj else ""
                raw_attributes = entry.get("attributes", {})
                attributes_obj: t.AttributeMapping = {}
                if isinstance(raw_attributes, dict):
                    attributes_obj = {
                        key: list(value) if not isinstance(value, str) else value
                        for key, value in raw_attributes.items()
                    }
                f.write(f"dn: {dn_str}\n")
                self._write_entry_attributes(f, attributes_obj)
                f.write("\n")

    def _write_entry_attributes(
        self,
        f: TextIO,
        attributes_obj: t.AttributeMapping,
    ) -> None:
        """Write entry attributes to file."""
        for attr, values in attributes_obj.items():
            if isinstance(values, list):
                for value in values:
                    if self.base64_encode:
                        encoded = base64.b64encode(
                            value.encode(c.DEFAULT_ENCODING),
                        ).decode("ascii")
                        f.write(f"{attr}:: {encoded}\n")
                    else:
                        f.write(f"{attr}: {value}\n")
            elif self.base64_encode:
                encoded = base64.b64encode(
                    str(values).encode(c.DEFAULT_ENCODING),
                ).decode("ascii")
                f.write(f"{attr}:: {encoded}\n")
            else:
                f.write(f"{attr}: {values}\n")

    def write_line(self, line: str) -> None:
        """Write a line to the file handle, wrapping if necessary.

        Args:
            line: Line content to write.

        Raises:
            ValueError: If the file handle is not open.

        """
        if self._file_handle is None:
            msg = "File handle is not open"
            raise ValueError(msg)
        if len(line) <= self.line_length:
            self._file_handle.write(line + "\n")
        else:
            self._file_handle.write(line[: self.line_length] + "\n")
            remaining = line[self.line_length :]
            while remaining:
                chunk = remaining[: self.line_length - 1]
                self._file_handle.write(" " + chunk + "\n")
                remaining = remaining[self.line_length - 1 :]


__all__: Sequence[str] = ("FlextTargetLdifWriter",)
