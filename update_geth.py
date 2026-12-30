"""
A script to automate adding support for new geth versions.

To add support for a geth version, run the following line from the py-geth
directory, substituting the version for the one you wish to add support for.
Note that the 'v' in the versioning is optional, and underscores may be used
in place of periods.

.. code-block:: shell

    $ python update_geth.py v1.17.12

To introduce support for more than one version, pass in the versions in
increasing order, ending with the latest version.

.. code-block:: shell

    $ python update_geth.py v1.17.11 v1.17.12

Note: Always review your changes before committing as something may cause this
existing pattern to change at some point.
"""

from __future__ import annotations

from pathlib import Path
import re
import sys

INSTALL_PY = Path("geth/install.py")
README_MD = Path("README.md")
VERSION_RE = re.compile(r"^v?(\d+)[._](\d+)[._](\d+)$")
INSTALL_VERSION_RE = re.compile(r'^V(\d+)_(\d+)_(\d+) = "v\d+\.\d+\.\d+"$', re.M)


def normalize_version(raw_version: str) -> str:
    match = VERSION_RE.match(raw_version.strip())
    if match is None:
        raise ValueError(
            f"missing or improper format for provided geth versions: {raw_version!r}"
        )
    major, minor, patch = match.groups()
    return f"v{int(major)}.{int(minor)}.{int(patch)}"


def version_constant(version: str) -> str:
    return "V" + version.lstrip("v").replace(".", "_")


def version_installer(version: str) -> str:
    return "install_v" + version.lstrip("v").replace(".", "_")


def currently_supported_versions(install_py: str) -> list[str]:
    versions = [
        f"v{major}.{minor}.{patch}"
        for major, minor, patch in INSTALL_VERSION_RE.findall(install_py)
    ]
    if not versions:
        raise RuntimeError("no supported geth versions found in geth/install.py")
    return versions


def insert_after_line(contents: str, needle: str, insertion: str) -> str:
    if needle not in contents:
        raise RuntimeError(f"could not find expected line: {needle}")
    return contents.replace(needle, needle + insertion, 1)


def add_versions_to_install_py(contents: str, versions: list[str]) -> str:
    latest_supported = currently_supported_versions(contents)[-1]
    latest_constant = version_constant(latest_supported)
    latest_installer = version_installer(latest_supported)

    constants = "".join(
        f'{version_constant(version)} = "{version}"\n' for version in versions
    )
    installers = "".join(
        f"{version_installer(version)} = functools.partial("
        f"install_from_source_code_release, {version_constant(version)})\n"
        for version in versions
    )
    mapping_entries = "".join(
        f"        {version_constant(version)}: {version_installer(version)},\n"
        for version in versions
    )

    contents = insert_after_line(
        contents,
        f'{latest_constant} = "{latest_supported}"\n',
        constants,
    )
    contents = insert_after_line(
        contents,
        f"{latest_installer} = functools.partial("
        f"install_from_source_code_release, {latest_constant})\n",
        installers,
    )

    mapping_line = f"        {latest_constant}: {latest_installer},\n"
    occurrences = contents.count(mapping_line)
    if occurrences == 0:
        raise RuntimeError(f"could not find install mapping for {latest_supported}")
    return contents.replace(mapping_line, mapping_line + mapping_entries)


def update_readme(contents: str, previous_latest: str, new_latest: str) -> str:
    previous = previous_latest.lstrip("v")
    latest = new_latest.lstrip("v")
    return contents.replace(previous, latest)


def main(argv: list[str]) -> int:
    if not argv:
        raise ValueError("missing or improper format for provided geth versions")

    requested_versions = [normalize_version(version) for version in argv]
    install_py = INSTALL_PY.read_text()
    supported_versions = currently_supported_versions(install_py)

    for version in requested_versions:
        if version in supported_versions:
            raise ValueError(f"provided version is already supported: {version}")

    previous_latest = supported_versions[-1]
    new_latest = requested_versions[-1]

    INSTALL_PY.write_text(add_versions_to_install_py(install_py, requested_versions))
    README_MD.write_text(
        update_readme(README_MD.read_text(), previous_latest, new_latest)
    )
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except ValueError as err:
        print(err, file=sys.stderr)
        sys.exit(1)
