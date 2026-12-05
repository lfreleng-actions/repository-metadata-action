# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 The Linux Foundation
# aislop-ignore-file ai-slop/hallucinated-import -- "atheris" is installed by the fuzzing job, never declared

"""
Fuzz harness for the input validators in src.validators.InputValidator.

The class "Validates and sanitizes inputs to prevent injection attacks".
Each validator either raises ValidationError, its documented error, or
returns its input unchanged (validate_integer returns the parsed int).
An accepted value meets the documented rule in full and holds no line
break. The oracles restate each rule with their own patterns:

- validate_sha: "Expected hexadecimal string (7-64 chars)".
- validate_repository_name: "'owner/repo' format"; src/constants.py caps
  the owner at 39 characters ("GitHub username maximum length") and the
  name at 100 ("GitHub repository name maximum length").
- validate_ref_name: "Allowed: alphanumeric, dash, underscore, dot,
  slash"; it "cannot start with dash", "cannot contain consecutive
  slashes" and is at most 256 characters (MAX_REF_NAME_LENGTH).
- validate_actor_name: "Must be alphanumeric with dashes and square
  brackets (for bots), 1-39 chars"; the pattern comment adds that the
  first character is alphanumeric, as in GitHub's username rules.
- validate_event_name: "Expected lowercase with underscores"; unknown
  names are accepted on purpose ("Log warning but don't fail").
- validate_integer: "Validate and parse an integer value" between the
  optional min_val and max_val. It parses with int(), whose documented
  decimal syntax (surrounding whitespace, one sign, Unicode decimal
  digits, single underscores between digits) the oracle restates; any
  other text must be refused.

A value that meets a rule must be accepted, so refusals are checked too.

Run from the repository root: ``python fuzz/fuzz_validators.py`` fuzzes
from the seeds below; ``python fuzz/fuzz_validators.py <file>`` replays
one input.
"""

import re
import sys
import unicodedata
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fuzz._harness import OracleError, decode_text, fuzz_argv
from src.exceptions import ValidationError
from src.validators import InputValidator


class Rejected:
    """Marks a value the validator refused with ValidationError."""

    def __repr__(self) -> str:
        """Return a readable marker for error messages."""
        return "REJECTED"


REJECTED = Rejected()

TARGETS = ("sha", "repository", "ref", "actor", "event", "integer")
BOUNDS: tuple[int | None, ...] = (None, -1, 0, 1, 7, 100, 2**31 - 1, -(2**63), 2**63)

# CPython refuses to parse more decimal digits than this by default (sys.int_info)
_INT_DIGIT_LIMIT = 4300
_LINE_BREAKS = frozenset("\n\r\v\f\x1c\x1d\x1e\x85\u2028\u2029")


@dataclass(frozen=True)
class Case:
    """One decoded fuzz input."""

    target: str
    value: str
    min_val: int | None
    max_val: int | None


def decode(data: bytes) -> Case:
    """
    Decode fuzz bytes: target, min_val and max_val selectors, then text.

    Args:
        data: Raw fuzz input

    Returns:
        The case to run
    """
    header = data[:3].ljust(3, b"\x00")
    return Case(
        target=TARGETS[header[0] % len(TARGETS)],
        value=decode_text(data[3:]),
        min_val=BOUNDS[header[1] % len(BOUNDS)],
        max_val=BOUNDS[header[2] % len(BOUNDS)],
    )


def run(case: Case) -> object:
    """
    Run the validator a case selects.

    Args:
        case: Decoded input

    Returns:
        The validator's result, or REJECTED for a ValidationError
    """
    try:
        if case.target == "integer":
            return InputValidator.validate_integer(
                case.value, min_val=case.min_val, max_val=case.max_val
            )
        return STRING_VALIDATORS[case.target](case.value)
    except ValidationError:
        return REJECTED


def _check_string_verdict(
    field: str, value: str, outcome: object, *, meets_rule: bool, must_accept: bool
) -> None:
    if outcome is REJECTED:
        if must_accept:
            raise OracleError(f"{field}: refused {value!r}, which meets the documented rule")
        return
    if type(outcome) is not str or outcome != value:
        raise OracleError(f"{field}: returned {outcome!r} for {value!r}, not the input")
    if not meets_rule:
        raise OracleError(f"{field}: accepted {value!r}, which breaks the documented rule")
    if any(char in _LINE_BREAKS for char in outcome):
        raise OracleError(f"{field}: accepted {value!r}, which holds a line break")


def oracle_sha(value: str, outcome: object) -> None:
    """Check validate_sha: a hexadecimal string of 7 to 64 characters."""
    meets_rule = re.fullmatch(r"[0-9A-Fa-f]{7,64}", value) is not None
    _check_string_verdict("sha", value, outcome, meets_rule=meets_rule, must_accept=meets_rule)


def oracle_repository(value: str, outcome: object) -> None:
    """Check validate_repository_name: owner/repo, owner <= 39, name <= 100."""
    match = re.fullmatch(r"([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+)", value)
    meets_rule = match is not None and len(match[1]) <= 39 and len(match[2]) <= 100
    _check_string_verdict(
        "repository", value, outcome, meets_rule=meets_rule, must_accept=meets_rule
    )


def oracle_ref(value: str, outcome: object) -> None:
    """Check validate_ref_name: allowed characters, no leading dash, no '//', <= 256."""
    meets_rule = (
        re.fullmatch(r"[A-Za-z0-9/_.-]+", value) is not None
        and not value.startswith("-")
        and "//" not in value
        and len(value) <= 256
    )
    _check_string_verdict("ref", value, outcome, meets_rule=meets_rule, must_accept=meets_rule)


def oracle_actor(value: str, outcome: object) -> None:
    """Check validate_actor_name: alphanumeric first, then dashes and brackets, 1-39 chars."""
    meets_rule = re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9\[\]-]{0,38}", value) is not None
    _check_string_verdict("actor", value, outcome, meets_rule=meets_rule, must_accept=meets_rule)


def oracle_event(value: str, outcome: object) -> None:
    """Check validate_event_name: lowercase letters and underscores, any name."""
    meets_rule = re.fullmatch(r"[a-z_]+", value) is not None
    _check_string_verdict("event", value, outcome, meets_rule=meets_rule, must_accept=meets_rule)


def _int_whitespace(char: str) -> bool:
    # int() strips ASCII whitespace and any non-ASCII character str.isspace() accepts;
    # \x1c-\x1f count as space to str.isspace() but not to int()
    return char in " \t\n\v\f\r" or (not char.isascii() and char.isspace())


def parse_integer(value: str) -> tuple[int | None, int] | None:
    """
    Parse a decimal integer the way int(value) documents, independently of int().

    Surrounding whitespace, one optional sign, then Unicode decimal digits
    with single underscores allowed between digits.

    Args:
        value: Text to parse

    Returns:
        The value and its digit count, or None when the text is no integer.
        The value is None beyond CPython's digit limit, which int() refuses.
    """
    start, end = 0, len(value)
    while start < end and _int_whitespace(value[start]):
        start += 1
    while end > start and _int_whitespace(value[end - 1]):
        end -= 1
    body = value[start:end]
    negative = body[:1] == "-"
    if body[:1] in {"+", "-"}:
        body = body[1:]
    groups = body.split("_")
    if any(not group for group in groups):
        return None
    digits = [unicodedata.decimal(char, None) for char in "".join(groups)]
    if any(digit is None for digit in digits):
        return None
    if len(digits) > _INT_DIGIT_LIMIT:
        return None, len(digits)
    total = 0
    for digit in digits:
        total = total * 10 + (digit or 0)
    return (-total if negative else total), len(digits)


def oracle_integer(value: str, min_val: int | None, max_val: int | None, outcome: object) -> None:
    """Check validate_integer: a decimal integer within min_val and max_val, else refused."""
    parsed = parse_integer(value)
    number = None if parsed is None else parsed[0]
    if outcome is REJECTED:
        in_range = number is not None and (
            (min_val is None or number >= min_val) and (max_val is None or number <= max_val)
        )
        if in_range:
            raise OracleError(f"integer: refused {value!r} within [{min_val}, {max_val}]")
        return
    if type(outcome) is not int:
        raise OracleError(f"integer: returned {outcome!r} for {value!r}, not an int")
    if parsed is None:
        raise OracleError(f"integer: accepted {value!r}, which is not an integer")
    if number is None:
        raise OracleError(f"integer: accepted {value!r}, over {_INT_DIGIT_LIMIT} digits")
    if outcome != number:
        raise OracleError(f"integer: parsed {value!r} as {outcome!r}, not {number}")
    if (min_val is not None and outcome < min_val) or (max_val is not None and outcome > max_val):
        raise OracleError(f"integer: accepted {outcome} outside [{min_val}, {max_val}]")


STRING_VALIDATORS: dict[str, Callable[[str], str]] = {
    "sha": InputValidator.validate_sha,
    "repository": InputValidator.validate_repository_name,
    "ref": InputValidator.validate_ref_name,
    "actor": InputValidator.validate_actor_name,
    "event": InputValidator.validate_event_name,
}
STRING_ORACLES: dict[str, Callable[[str, object], None]] = {
    "sha": oracle_sha,
    "repository": oracle_repository,
    "ref": oracle_ref,
    "actor": oracle_actor,
    "event": oracle_event,
}


def check(data: bytes) -> None:
    """
    Run one input through its validator and check the verdict.

    Args:
        data: Raw fuzz input

    Raises:
        OracleError: The validator broke its documented contract
    """
    case = decode(data)
    outcome = run(case)
    if case.target == "integer":
        oracle_integer(case.value, case.min_val, case.max_val, outcome)
    else:
        STRING_ORACLES[case.target](case.value, outcome)


def _seed(target: str, text: str | bytes, min_index: int = 0, max_index: int = 0) -> bytes:
    raw = text if isinstance(text, bytes) else text.encode("utf-8", "surrogatepass")
    return bytes([TARGETS.index(target), min_index, max_index]) + raw


SEEDS: tuple[bytes, ...] = (
    _seed("sha", "abcdef0"),
    _seed("sha", "abcdef0\n"),
    _seed("sha", "A" * 64),
    _seed("sha", "a" * 65),
    _seed("sha", "abcdeg0"),
    _seed("repository", "octo/hello-world"),
    _seed("repository", "o/r\n"),
    _seed("repository", "o" * 39 + "/" + "r" * 100),
    _seed("repository", "o" * 40 + "/r"),
    _seed("repository", "o/" + "r" * 101),
    _seed("repository", "o/r/x"),
    _seed("ref", "main"),
    _seed("ref", "main\n"),
    _seed("ref", "refs/tags/v1.2.3"),
    _seed("ref", "r" * 256),
    _seed("ref", "r" * 257),
    _seed("ref", "-main"),
    _seed("ref", "a//b"),
    _seed("ref", "m\u00e4in"),
    _seed("ref", b"main\xff"),
    _seed("actor", "bob"),
    _seed("actor", "bob\n"),
    _seed("actor", "dependabot[bot]"),
    _seed("actor", "a" * 39),
    _seed("actor", "a" * 40),
    _seed("actor", "-bob"),
    _seed("actor", "bob_smith"),
    _seed("event", "push"),
    _seed("event", "push\n"),
    _seed("event", "new_event"),
    _seed("event", "PUSH"),
    _seed("integer", "42", 2, 5),
    _seed("integer", "-1", 2, 0),
    _seed("integer", " 7 ", 3, 4),
    _seed("integer", "1_000"),
    _seed("integer", "_1"),
    _seed("integer", "1__0"),
    _seed("integer", "- 1"),
    _seed("integer", "\x1c5"),
    _seed("integer", "\u2028+1_\u0663\u3000"),
    _seed("integer", "\u0663"),
    _seed("integer", "0x10"),
    _seed("integer", "3.14"),
    _seed("integer", ""),
    _seed("integer", "9" * 19, 7, 8),
    _seed("integer", "1" * _INT_DIGIT_LIMIT),
    _seed("integer", "1" * (_INT_DIGIT_LIMIT + 1)),
)


def main() -> None:
    """Fuzz check() from the command line, as the harness contract describes."""
    import atheris
    from atheris.instrument_bytecode import instrument_all

    argv = fuzz_argv(sys.argv, SEEDS, "fuzz-validators-")
    instrument_all()
    atheris.Setup(argv, check)
    atheris.Fuzz()


if __name__ == "__main__":
    main()
