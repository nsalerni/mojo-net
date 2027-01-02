#!/usr/bin/env python3
"""Build the conda package and test it in a clean environment."""

import re
import subprocess
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
CHANNELS = ["https://conda.modular.com/max", "conda-forge"]
RATTLER_BUILD = "rattler-build>=0.55,<1"


def run(command: list[str]) -> None:
    subprocess.run(command, cwd=ROOT, check=True)


def locked_mojo_compiler_version() -> str:
    lock = (ROOT / "pixi.lock").read_text(encoding="utf-8")
    versions = sorted(
        set(re.findall(r"/mojo-compiler-([0-9][^-/\s]*)-[^/\s]+\.conda", lock))
    )
    if len(versions) != 1:
        raise RuntimeError(
            f"expected one locked mojo-compiler version in pixi.lock, found {versions}"
        )
    return versions[0]


def main() -> None:
    mojo_compiler = locked_mojo_compiler_version()
    with tempfile.TemporaryDirectory(prefix="mojo-net-package-") as temp:
        work = Path(temp)
        output = work / "dist"
        variants = work / "variants.yaml"
        variants.write_text(
            f'mojo-compiler:\n  - "{mojo_compiler}"\n', encoding="utf-8"
        )
        run(
            [
                "pixi",
                "publish",
                "--clean",
                "--path",
                str(ROOT),
                "--variant-config",
                str(variants),
                "--target-dir",
                str(output),
            ]
        )

        packages = sorted(output.glob("mojo-net-*.conda"))
        if len(packages) != 1:
            raise RuntimeError(
                f"expected one mojo-net package, found {len(packages)}"
            )

        command = [
            "pixi",
            "exec",
            "--spec",
            RATTLER_BUILD,
            "rattler-build",
            "test",
            "--package-file",
            str(packages[0]),
        ]
        for channel in CHANNELS:
            command.extend(["--channel", channel])
        run(command)


if __name__ == "__main__":
    main()
