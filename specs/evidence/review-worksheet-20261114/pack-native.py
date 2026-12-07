"""Bundle isolated DevTools captures, preserving the source revision for each run."""

import argparse
import json
from hashlib import sha256
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile


def add_capture(paths: dict[str, Path], directory: Path, name: str, fixture: Path) -> None:
    summary = json.loads((directory / "summary.json").read_text())
    paths[f"{name}/summary.json"] = directory / "summary.json"
    paths[f"{name}/fixture-source.json"] = fixture / "worksheet-source-sha256.json"
    for scene in summary:
        if not scene.get("screenshot") or scene["errors"]:
            continue
        screenshot = directory / scene["screenshot"]
        if sha256(screenshot.read_bytes()).hexdigest() != scene["screenshotSha256"]:
            raise ValueError(f"Screenshot hash mismatch: {screenshot}")
        geometry = directory / f"{scene['name']}.json"
        paths[f"{name}/{screenshot.name}"] = screenshot
        paths[f"{name}/{geometry.name}"] = geometry


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument(
        "--capture", nargs=3, metavar=("NAME", "CAPTURES", "FIXTURE"), action="append"
    )
    args = parser.parse_args()
    if not args.capture:
        parser.error("Specify at least one --capture NAME CAPTURES FIXTURE")
    paths: dict[str, Path] = {}
    for label, captures, fixture in args.capture:
        add_capture(paths, Path(captures), label, Path(fixture))
    inventory = {}
    target = args.output / "native-simulator.zip"
    with ZipFile(target, "w", ZIP_DEFLATED) as bundle:
        for name, path in sorted(paths.items()):
            data = path.read_bytes()
            bundle.writestr(name, data)
            inventory[name] = sha256(data).hexdigest()
    with ZipFile(target) as bundle:
        assert sorted(bundle.namelist()) == sorted(inventory)
        for name, digest in inventory.items():
            assert sha256(bundle.read(name)).hexdigest() == digest, name
    manifest = args.output / "native-sha256.json"
    manifest.write_text(json.dumps(inventory, indent=2) + "\n")
    archive_digest = sha256(target.read_bytes()).hexdigest()
    print(f"{len(inventory)} files validated; archive SHA-256 {archive_digest}")


if __name__ == "__main__":
    main()
