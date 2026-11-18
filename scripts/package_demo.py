"""Build source/review ZIPs from manifests, excluding local paths and Git metadata."""

import argparse
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

try:
    from scripts.release_guard import check_release, read_manifest, safe_file
except ModuleNotFoundError:
    from release_guard import check_release, read_manifest, safe_file


def build_archive(root, output, *, source_only=False):
    root = Path(root).resolve()
    findings = check_release(root)
    if findings:
        raise ValueError("Release checks failed; run scripts/release_guard.py for locations")
    manifest = "deployment-manifest.txt" if source_only else "release-manifest.txt"
    names = read_manifest(root, manifest)
    output = Path(output).resolve()
    if not output.is_relative_to(root / ".validation"):
        raise ValueError("Write review archives only under .validation/")
    output.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(output, "w", compression=ZIP_DEFLATED) as archive:
        for name in sorted(names):
            info = ZipInfo(name, date_time=(2020, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            info.compress_type = ZIP_DEFLATED
            archive.writestr(info, safe_file(root, name).read_bytes())
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-only", action="store_true")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    name = "function-source.zip" if args.source_only else "demo-review.zip"
    result = build_archive(root, root / ".validation" / name, source_only=args.source_only)
    print(f"Created .validation/{result.name}; no upload performed.")


if __name__ == "__main__":
    main()
