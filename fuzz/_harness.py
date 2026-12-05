# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 The Linux Foundation

"""
Helpers shared by the fuzz harnesses.

Each harness keeps its own Atheris import, so this module has none.
"""

import atexit
import io
import shutil
import tempfile
from collections.abc import Sequence
from pathlib import Path


class OracleError(Exception):
    """Raised when the code under test breaks the contract a harness checks."""


def emit_strict_utf8(text: str) -> str:
    """
    Write text through a strict UTF-8 stream, as the action writes its files.

    Args:
        text: Text the code under test produced

    Returns:
        The text read back from the bytes written

    Raises:
        OracleError: The text cannot be encoded as UTF-8
    """
    raw = io.BytesIO()
    stream = io.TextIOWrapper(raw, encoding="utf-8", errors="strict", newline="")
    try:
        stream.write(text)
        stream.flush()
    except UnicodeEncodeError as error:
        raise OracleError(f"output {text!r} does not encode as UTF-8") from error
    return raw.getvalue().decode("utf-8")


def decode_text(data: bytes) -> str:
    """
    Turn fuzz bytes into text, keeping every input reachable.

    Invalid UTF-8 becomes lone surrogates, as os.environ does on POSIX.

    Args:
        data: Raw fuzz input

    Returns:
        Decoded text
    """
    return data.decode("utf-8", "surrogateescape")


def names_input_file(argv: Sequence[str]) -> bool:
    """
    Tell whether a command line names an existing file to replay.

    Args:
        argv: Command line, program name first

    Returns:
        True when an argument other than an option is an existing file
    """
    return any(not arg.startswith("-") and Path(arg).is_file() for arg in argv[1:])


def with_seed_dir(argv: Sequence[str], seeds: Sequence[bytes], seed_dir: Path) -> list[str]:
    """
    Write the seeds into seed_dir and append it to a command line.

    Args:
        argv: Command line, program name first
        seeds: Seed inputs
        seed_dir: Empty directory to hold the seeds

    Returns:
        The command line with seed_dir after any directories it named
    """
    for index, seed in enumerate(seeds):
        (seed_dir / f"seed-{index:03d}").write_bytes(seed)
    return [*argv, str(seed_dir)]


def fuzz_argv(argv: Sequence[str], seeds: Sequence[bytes], prefix: str) -> list[str]:
    """
    Apply the harness contract for seeds to a command line.

    Unless an argument names an existing file, the seeds go into a new
    temporary directory appended after any directories the caller gave.
    libFuzzer ends the process without running Python's exit handlers
    once it has fuzzed, so that directory can outlive the run.

    Args:
        argv: Command line, program name first
        seeds: Seed inputs
        prefix: Name prefix for the temporary directory

    Returns:
        Command line to hand to libFuzzer
    """
    if names_input_file(argv):
        return list(argv)
    seed_dir = tempfile.mkdtemp(prefix=prefix)
    atexit.register(shutil.rmtree, seed_dir, ignore_errors=True)
    return with_seed_dir(argv, seeds, Path(seed_dir))
