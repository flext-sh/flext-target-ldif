"""Behavior of target-ldif through its settings and its console entry point.

Copyright (c) 2025 FLEXT Team. All rights reserved.
SPDX-License-Identifier: MIT

"""

from __future__ import annotations

from typing import TYPE_CHECKING, ClassVar, override

from flext_infra import FlextInfraTestRunner
from flext_tests import FlextTestsSingerTargetContract

from tests import FlextTargetLdifSettings, c, main, tm, u

if TYPE_CHECKING:
    from pathlib import Path

    from tests import p, t

_SCHEMA: t.JsonDict = {
    "type": "SCHEMA",
    "stream": "users",
    "schema": {"type": "object", "properties": {"uid": {"type": "string"}}},
    "key_properties": ["uid"],
}


def _arguments(directory: Path, **config: t.JsonValue) -> t.StrSequence:
    """Write the configuration file of a run.

    Returns:
        The command-line arguments that select it.

    """
    path = directory / "config.json"
    path.write_text(
        u.Cli.json_dumps({"output_path": str(directory), **config}).unwrap(), "utf-8"
    )
    return ["--config", str(path)]


def _run(args: t.StrSequence, *messages: t.JsonDict) -> p.Cli.CommandOutput:
    """Run the command over a users stream.

    Returns:
        What the command wrote and its exit code.

    """
    return u.Tests.cli_in_process(
        main,
        args,
        stdin="\n".join(u.Cli.json_dumps(line).unwrap() for line in messages),
    )


def _user(**record: t.JsonValue) -> t.JsonDict:
    """Build a RECORD of the users stream.

    Returns:
        The Singer message.

    """
    return {"type": "RECORD", "stream": "users", "record": record}


class TestsFlextTargetLdifTarget(FlextTestsSingerTargetContract):
    """The command stores every record in LDIF files or fails."""

    record: ClassVar[t.JsonDict] = {"id": "1", "uid": "jdoe"}

    @staticmethod
    @override
    def main(args: t.StrSequence) -> int:
        return main(args)

    @staticmethod
    @override
    def arguments(directory: Path) -> t.StrSequence:
        return _arguments(directory)

    @staticmethod
    @override
    def stored(directory: Path) -> int:
        (path,) = directory.glob("contract_*.ldif")
        return path.read_text("utf-8").count("dn: uid=jdoe,ou=users,dc=example,dc=com")

    @staticmethod
    def test_record_becomes_an_rfc_entry(tmp_path: Path) -> None:
        """Attributes are mapped, encoded when needed, and never written as None."""
        output = _run(
            _arguments(tmp_path, attribute_mapping={"email": "mail"}),
            _SCHEMA,
            _user(uid="jose", cn="José", email=["a@x.org", "b@x.org"], phone=None),
        )
        tm.that(output.exit_code, eq=0)
        (path,) = tmp_path.glob("users_*.ldif")
        tm.that(
            path.read_text("utf-8").splitlines(),
            eq=[
                "version: 1",
                "",
                "dn: uid=jose,ou=users,dc=example,dc=com",
                "uid: jose",
                "cn:: Sm9zw6k=",
                "mail: a@x.org",
                "mail: b@x.org",
                "",
            ],
        )

    @staticmethod
    def test_each_run_keeps_the_files_of_the_others(tmp_path: Path) -> None:
        """Batches of a run share one file; a second run writes another one."""
        state: t.JsonDict = {"type": "STATE", "value": {"n": 1}}
        args = _arguments(tmp_path)
        _run(args, _SCHEMA, _user(uid="a"), state, _user(uid="b"), state)
        _run(args, _SCHEMA, _user(uid="c"))
        texts = sorted(
            path.read_text("utf-8").count("dn: ") for path in tmp_path.glob("users_*")
        )
        tm.that(texts, eq=[1, 2])

    @staticmethod
    def test_an_existing_file_is_never_replaced(tmp_path: Path) -> None:
        """A fixed file name fails in the second run and keeps the first records."""
        args = _arguments(tmp_path, file_naming_pattern="{stream_name}.ldif")
        tm.that(_run(args, _SCHEMA, _user(uid="a")).exit_code, eq=0)
        tm.that(_run(args, _SCHEMA, _user(uid="b")).exit_code, eq=1)
        tm.that((tmp_path / "users.ldif").read_text("utf-8"), has="dn: uid=a,")

    @staticmethod
    @FlextInfraTestRunner.nodes.mark.parametrize(
        "record", [{"cn": "x"}, {"uid": "a,b"}]
    )
    def test_a_record_without_a_valid_dn_fails(
        tmp_path: Path, record: t.JsonDict
    ) -> None:
        """No entry and no position for a record that has no valid DN."""
        output = _run(
            _arguments(tmp_path),
            _SCHEMA,
            _user(**record),
            {"type": "STATE", "value": {"n": 1}},
        )
        tm.that(output.exit_code, eq=1)
        tm.that(output.stdout, eq="")
        tm.that(list(tmp_path.glob("*.ldif")), eq=[])

    @staticmethod
    @FlextInfraTestRunner.nodes.mark.parametrize(
        "invalid",
        [{"output_path": ""}, {"dn_template": ""}, {"attribute_mapping": {"a": []}}],
    )
    def test_invalid_settings_are_rejected(invalid: t.JsonDict) -> None:
        """The settings model rejects values that cannot make a file or an entry."""
        with FlextInfraTestRunner.nodes.raises(c.ValidationError):
            FlextTargetLdifSettings.model_validate({"TargetLdif": invalid})
