"""Check the conda package's dependency metadata against the release source."""

import json
import sys
import tomllib
from pathlib import Path

from packaging.requirements import Requirement
from packaging.specifiers import SpecifierSet


def check_requirements(section, conda_specs, upstream_specs):
    actual = set()
    for spec in conda_specs:
        name, _, version = spec.partition(" ")
        actual.add(Requirement(f"{name}{SpecifierSet(version)}"))

    expected = {Requirement(spec) for spec in upstream_specs}
    if actual != expected:
        missing = ", ".join(sorted(map(str, expected - actual))) or "none"
        unexpected = ", ".join(sorted(map(str, actual - expected))) or "none"
        raise SystemExit(
            f"{section} differs from pyproject.toml:\n"
            f"  Missing from the conda package: {missing}\n"
            f"  Unexpected in the conda package: {unexpected}"
        )


def main():
    with Path("pyproject.toml").open("rb") as source:
        project = tomllib.load(source)["project"]

    conda_meta = Path(sys.prefix) / "conda-meta"
    records = list(conda_meta.glob(f"xeofs-{project['version']}-*.json"))
    if len(records) != 1:
        raise SystemExit(
            f"Expected one conda record for xeofs {project['version']} in {conda_meta}"
        )

    record = json.loads(records[0].read_text(encoding="utf-8"))
    runtime = [f"python{project['requires-python']}", *project.get("dependencies", [])]
    check_requirements("Runtime requirements", record["depends"], runtime)

    extras = project.get("optional-dependencies", {})
    constraints = extras.get("etc", []) + extras.get("io", [])
    check_requirements(
        "Optional constraints (etc and io)", record.get("constrains", []), constraints
    )


if __name__ == "__main__":
    main()
