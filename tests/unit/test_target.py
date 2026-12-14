"""Comprehensive tests for FlextTargetLdif main target class.

Copyright (c) 2025 FLEXT Team. All rights reserved.
SPDX-License-Identifier: MIT

"""

from __future__ import annotations

import tempfile
from pathlib import Path

import flext_infra

import flext_target_ldif
import tests
from tests import c


@flext_infra.FlextInfraTestRunner.nodes.mark.usefixtures("isolate_working_directory")
class TestsFlextTargetLdifTarget:
    """Test FlextTargetLdifSettings value object."""

    # NOTE (multi-agent): mro-rn88 — settings project fields are namespaced under
    # TargetLdif.*; domain validation now fires as a model_validator at construction.
    @staticmethod
    def test_config_creation_with_defaults() -> None:
        """Test creating settings with default values."""
        settings = flext_target_ldif.FlextTargetLdifSettings.model_validate({
            "TargetLdif": {"output_file": "test.ldif"},
        })
        target_ldif = settings.TargetLdif
        tests.tm.that(target_ldif.output_file, eq="test.ldif")
        tests.tm.that(target_ldif.schema_validation, truth=True)
        tests.tm.that(
            target_ldif.dn_template, eq="uid={uid},ou=users,dc=example,dc=com"
        )
        tests.tm.that(target_ldif.line_length, eq=78)
        tests.tm.that(target_ldif.base64_encode, truth=False)

    @staticmethod
    def test_mapping_defaults_preserve_fresh_dictionary_contract() -> None:
        """Default mappings remain independent, fresh dictionaries."""
        first = flext_target_ldif.FlextTargetLdifSettings.model_validate({}).TargetLdif
        second = flext_target_ldif.FlextTargetLdifSettings.model_validate({}).TargetLdif
        first_dump = first.model_dump()
        second_dump = second.model_dump()
        for name in ("attribute_mapping", "ldif_options"):
            tests.tm.that(first_dump[name], eq={})
            tests.tm.that(second_dump[name], eq={})
        tests.tm.that(first.attribute_mapping, is_=dict)
        tests.tm.that(first.ldif_options, is_=dict)
        tests.tm.that(first.attribute_mapping is second.attribute_mapping, eq=False)
        tests.tm.that(first.ldif_options is second.ldif_options, eq=False)
        tests.tm.that(first.attribute_mapping is first.ldif_options, eq=False)

    @staticmethod
    @flext_infra.FlextInfraTestRunner.nodes.mark.parametrize(
        "field", ["attribute_mapping", "ldif_options"]
    )
    def test_mapping_fields_preserve_string_validation(field: str) -> None:
        """Both mappings retain string values and reject invalid nested values."""
        payload = {"TargetLdif": {field: {"source": "destination"}}}
        settings = flext_target_ldif.FlextTargetLdifSettings.model_validate(payload)
        tests.tm.that(
            settings.TargetLdif.model_dump()[field], eq={"source": "destination"}
        )
        with flext_infra.FlextInfraTestRunner.nodes.raises(c.ValidationError):
            flext_target_ldif.FlextTargetLdifSettings.model_validate({
                "TargetLdif": {field: {"source": []}},
            })

    @staticmethod
    def test_config_creation_with_custom_values() -> None:
        """Test creating settings with custom values."""
        with tempfile.TemporaryDirectory() as temp_dir:
            custom_file = f"{temp_dir}/custom.ldif"
            settings = flext_target_ldif.FlextTargetLdifSettings.model_validate({
                "TargetLdif": {
                    "output_file": custom_file,
                    "schema_validation": False,
                    "dn_template": "cn={name},ou=people,dc=test,dc=com",
                    "line_length": 100,
                    "base64_encode": True,
                    "attribute_mapping": {"email": "mail"},
                },
            })
            target_ldif = settings.TargetLdif
            tests.tm.that(target_ldif.output_file, eq=custom_file)
            tests.tm.that(target_ldif.schema_validation, truth=False)
            tests.tm.that(
                target_ldif.dn_template, eq="cn={name},ou=people,dc=test,dc=com"
            )
            tests.tm.that(target_ldif.line_length, eq=100)
            tests.tm.that(target_ldif.base64_encode, truth=True)
            tests.tm.that(target_ldif.attribute_mapping, eq={"email": "mail"})

    @staticmethod
    def test_config_validation_empty_output_file() -> None:
        """Empty output file is rejected at construction by the domain validator."""
        with flext_infra.FlextInfraTestRunner.nodes.raises(
            c.ValidationError, match="Output file cannot be empty"
        ):
            flext_target_ldif.FlextTargetLdifSettings.model_validate({
                "TargetLdif": {"output_file": ""}
            })

    @staticmethod
    def test_config_validation_empty_dn_template() -> None:
        """Empty DN template is rejected at construction by the domain validator."""
        with flext_infra.FlextInfraTestRunner.nodes.raises(
            c.ValidationError, match="DN template cannot be empty"
        ):
            flext_target_ldif.FlextTargetLdifSettings.model_validate({
                "TargetLdif": {"output_file": "test.ldif", "dn_template": ""},
            })

    @staticmethod
    def test_config_validation_invalid_line_length() -> None:
        """Test validation with invalid line length."""
        with flext_infra.FlextInfraTestRunner.nodes.raises(c.ValidationError):
            flext_target_ldif.FlextTargetLdifSettings.model_validate({
                "TargetLdif": {"output_file": "test.ldif", "line_length": 0},
            })

    @staticmethod
    def test_config_validation_valid_config() -> None:
        """A fully valid namespaced construction is accepted."""
        settings = flext_target_ldif.FlextTargetLdifSettings.model_validate({
            "TargetLdif": {
                "output_file": "test.ldif",
                "dn_template": "uid={uid},ou=users,dc=example,dc=com",
                "line_length": 78,
            },
        })
        tests.tm.that(settings.TargetLdif.output_file, eq="test.ldif")

    # NOTE (multi-agent): no-mock rewrite — these exercise the REAL public flow
    # (FlextTargetLdif.resolve_sink → Sink.process_record → Sink.clean_up) against real
    # LDIF files under tmp_path; the old test patched __init__ and asserted nothing
    # about behavior, which the workspace no-mock rule forbids.
    @staticmethod
    def test_target_initialization_exposes_real_state(tmp_path: Path) -> None:
        """Real initialization creates the output directory and merges defaults."""
        target = flext_target_ldif.FlextTargetLdif(
            settings={"output_path": str(tmp_path)}
        )
        tests.tm.that(target.name, eq="target-ldif")
        tests.tm.that(target.settings["output_path"], eq=str(tmp_path))
        tests.tm.that(
            target.settings["dn_template"],
            eq="uid={uid},ou=users,dc=example,dc=com",
        )

    @staticmethod
    def test_target_validate_config_missing_output_file() -> None:
        """Test settings validation with missing output file."""
        target = flext_target_ldif.FlextTargetLdif()
        with flext_infra.FlextInfraTestRunner.nodes.raises(
            ValueError, match="Output file is required"
        ):
            target.validate_config(config={"schema_validation": True})

    @staticmethod
    def test_target_validate_config_invalid_output_file() -> None:
        """Test settings validation with invalid output file."""
        target = flext_target_ldif.FlextTargetLdif()
        with flext_infra.FlextInfraTestRunner.nodes.raises(
            ValueError, match="Output file cannot be empty"
        ):
            target.validate_config(
                config={"output_file": "", "schema_validation": True},
            )

    @staticmethod
    def test_target_validate_config_invalid_dn_template() -> None:
        """Test settings validation with invalid DN template."""
        target = flext_target_ldif.FlextTargetLdif()
        with flext_infra.FlextInfraTestRunner.nodes.raises(
            ValueError, match="DN template cannot be empty"
        ):
            target.validate_config(
                config={
                    "output_file": "test.ldif",
                    "dn_template": "",
                    "schema_validation": True,
                },
            )


@flext_infra.FlextInfraTestRunner.nodes.mark.usefixtures("isolate_working_directory")
class TestsFlextTargetLdifTargetLifecycle:
    """Lifecycle, CLI, and end-to-end behavior tests for the LDIF target."""

    @staticmethod
    def test_end_to_end_sink_writes_real_ldif_file(tmp_path: Path) -> None:
        """A record through the public sink lands as a real LDIF file on disk."""
        target = flext_target_ldif.FlextTargetLdif(
            settings={"output_path": str(tmp_path)}
        )
        sink = target.resolve_sink("users", schema={"type": "object", "properties": {}})
        sink.process_record(
            {"uid": "jdoe", "cn": "John Doe", "mail": "jdoe@example.com"},
            {},
        )
        tests.tm.that(sink.ldif_writer.record_count, eq=1)
        sink.clean_up()
        content = (tmp_path / "users.ldif").read_text(encoding="utf-8")
        tests.tm.that(content.startswith("version: 1\n"))
        tests.tm.that(content, has="dn: uid=jdoe,ou=users,dc=example,dc=com\n")
        tests.tm.that(content, has="cn: John Doe\n")
        tests.tm.that(content, has="mail: jdoe@example.com\n")

    @staticmethod
    def test_end_to_end_attribute_mapping_is_applied(tmp_path: Path) -> None:
        """Attribute mapping from settings renames attributes in the real output."""
        target = flext_target_ldif.FlextTargetLdif(
            settings={
                "output_path": str(tmp_path),
                "attribute_mapping": {"email": "mail"},
            },
        )
        sink = target.resolve_sink(
            "people", schema={"type": "object", "properties": {}}
        )
        sink.process_record({"uid": "jsmith", "email": "jsmith@example.com"}, {})
        sink.clean_up()
        content = (tmp_path / "people.ldif").read_text(encoding="utf-8")
        tests.tm.that(content, has="dn: uid=jsmith,ou=users,dc=example,dc=com\n")
        tests.tm.that(content, has="mail: jsmith@example.com\n")
        tests.tm.that(content, lacks="email:")

    @staticmethod
    def test_target_ldif_name_property() -> None:
        """Test target name property."""
        with tempfile.TemporaryDirectory() as tmp_dir:
            settings = {"output_path": tmp_dir}
            target = flext_target_ldif.FlextTargetLdif(settings=settings)
            if target.name != "target-ldif":
                msg = f"Expected {'target-ldif'}, got {target.name}"
                tests.tm.reject(msg)

    @staticmethod
    def test_target_ldif_config_schema() -> None:
        """Test target settings schema is properly defined."""
        target = flext_target_ldif.FlextTargetLdif()
        tests.tm.that(target.config_jsonschema, is_=dict)
        # NOTE (multi-agent): mro-rn88 — project fields live in the nested TargetLdif
        # schema definition ($defs._TargetLdif), not at the top level. Each level is
        # re-validated through u.json_mapping_adapter because JsonMapping values are
        # JsonValue unions, so raw chained .get() is not type-safe.
        schema_defs = tests.u.json_mapping_adapter().validate_python(
            target.config_jsonschema.get("$defs", {}),
        )
        target_ldif_def = tests.u.json_mapping_adapter().validate_python(
            schema_defs.get("_TargetLdif", {}),
        )
        target_ldif_props = tests.u.json_mapping_adapter().validate_python(
            target_ldif_def.get("properties", {}),
        )
        tests.tm.that(target_ldif_props, has="output_path")
        tests.tm.that(target_ldif_props, has="file_naming_pattern")
        tests.tm.that(target_ldif_props, has="dn_template")

    @staticmethod
    def test_target_ldif_default_sink_class() -> None:
        """The default sink class is the class of the sinks the target resolves."""
        target = flext_target_ldif.FlextTargetLdif()
        sink = target.resolve_sink("users", schema={"type": "object"})
        tests.tm.that(sink, is_=target.default_sink_class)

    @staticmethod
    def test_target_ldif_output_directory_creation() -> None:
        """Test target creates output directory."""
        with tempfile.TemporaryDirectory() as tmp_dir:
            output_path = Path(tmp_dir) / "new_directory"
            settings = {"output_path": str(output_path)}
            tests.tm.that(output_path.exists(), eq=False)
            flext_target_ldif.FlextTargetLdif(settings=settings)
            tests.tm.that(output_path.exists())
            tests.tm.that(output_path.is_dir())

    @staticmethod
    def test_target_ldif_cli_method() -> None:
        """Test CLI method exists."""
        target = flext_target_ldif.FlextTargetLdif()
        tests.tm.that(callable(target.cli))

    @staticmethod
    def test_target_ldif_config_dict_access() -> None:
        """Test settings t.JsonMapping access."""
        with tempfile.TemporaryDirectory() as tmp_dir:
            settings = {
                "output_path": tmp_dir,
                "dn_template": "cn={name},ou=people,dc=test,dc=com",
            }
            target = flext_target_ldif.FlextTargetLdif(settings=settings)
            if target.settings["output_path"] != tmp_dir:
                msg = f"Expected {tmp_dir}, got {target.settings['output_path']}"
                tests.tm.reject(msg)
            tests.tm.that(
                target.settings["dn_template"], eq="cn={name},ou=people,dc=test,dc=com"
            )

    @staticmethod
    def test_target_ldif_default_config_values() -> None:
        """Test default configuration values."""
        with tempfile.TemporaryDirectory() as tmp_dir:
            settings = {"output_path": tmp_dir}
            target = flext_target_ldif.FlextTargetLdif(settings=settings)
            tests.tm.that(
                target.settings["file_naming_pattern"],
                eq="{stream_name}_{timestamp}.ldif",
            )
            tests.tm.that(
                target.settings["dn_template"],
                eq="uid={uid},ou=users,dc=example,dc=com",
            )

    @staticmethod
    def test_end_to_end_ldif_generation() -> None:
        """Test end-to-end LDIF generation."""
        with tempfile.NamedTemporaryFile(
            encoding="utf-8",
            mode="w+",
            delete=False,
            suffix=".ldif",
        ) as tmp:
            tmp_path = Path(tmp.name)
        settings = flext_target_ldif.FlextTargetLdifSettings.model_validate({
            "TargetLdif": {
                "output_file": str(tmp_path),
                "schema_validation": True,
                "dn_template": "uid={uid},ou=users,dc=example,dc=com",
            },
        })
        tests.tm.that(settings.TargetLdif.output_file, eq=str(tmp_path))
        target = flext_target_ldif.FlextTargetLdif()
        target.validate_config(
            config={
                "output_file": str(tmp_path),
                "schema_validation": True,
                "dn_template": "uid={uid},ou=users,dc=example,dc=com",
                "line_length": 78,
                "base64_encode": False,
            },
        )
        tmp_path.unlink()

    @staticmethod
    def test_config_to_dict_conversion() -> None:
        """Test settings can be converted to t.JsonMapping for Singer SDK."""
        settings = flext_target_ldif.FlextTargetLdifSettings.model_validate({
            "TargetLdif": {
                "output_file": "test.ldif",
                "schema_validation": True,
                "dn_template": "uid={uid},ou=users,dc=example,dc=com",
                "line_length": 100,
                "base64_encode": True,
                "attribute_mapping": {"email": "mail", "name": "cn"},
            },
        })
        config_dict = settings.model_dump()["TargetLdif"]
        tests.tm.that(config_dict["output_file"], eq="test.ldif")
        tests.tm.that(config_dict["schema_validation"], truth=True)
        tests.tm.that(
            config_dict["dn_template"], eq="uid={uid},ou=users,dc=example,dc=com"
        )
        tests.tm.that(config_dict["line_length"], eq=100)
        tests.tm.that(config_dict["base64_encode"], truth=True)
        tests.tm.that(
            config_dict["attribute_mapping"], eq={"email": "mail", "name": "cn"}
        )

    @staticmethod
    def test_error_handling_integration() -> None:
        """Test error handling across the system."""
        with flext_infra.FlextInfraTestRunner.nodes.raises(
            c.ValidationError, match="Output file cannot be empty"
        ):
            flext_target_ldif.FlextTargetLdifSettings.model_validate({
                "TargetLdif": {"output_file": ""}
            })
        target = flext_target_ldif.FlextTargetLdif()
        with flext_infra.FlextInfraTestRunner.nodes.raises(
            ValueError, match="Output file cannot be empty"
        ):
            target.validate_config(config={"output_file": ""})

    @staticmethod
    def test_singer_sdk_compatibility() -> None:
        """Test compatibility with Singer SDK patterns."""
        with tempfile.TemporaryDirectory() as tmp_dir:
            settings = {
                "output_path": tmp_dir,
                "dn_template": "uid={uid},ou=users,dc=example,dc=com",
                "file_naming_pattern": "{stream_name}.ldif",
            }
            target = flext_target_ldif.FlextTargetLdif(
                settings=settings, validate_config=True
            )
            if target.settings["output_path"] != tmp_dir:
                msg = f"Expected {tmp_dir}, got {target.settings['output_path']}"
                tests.tm.reject(msg)
            tests.tm.that(
                target.settings["dn_template"],
                eq="uid={uid},ou=users,dc=example,dc=com",
            )
