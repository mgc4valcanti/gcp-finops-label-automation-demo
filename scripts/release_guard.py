"""Check explicit release inputs without printing matched secret values."""

import fnmatch
import os
import re
import subprocess
from pathlib import Path, PurePosixPath

GENERATED_DIRS = {
    ".git",
    ".venv",
    ".terraform",
    ".validation",
    ".pytest_cache",
    ".ruff_cache",
    "__pycache__",
    "build",
    "dist",
    "htmlcov",
}
GENERATED_FILES = {".coverage", "coverage.xml", "infra/terraform/function-source.zip"}
FORBIDDEN_NAMES = (
    "*.pem",
    "*.key",
    "*.p12",
    "*.pfx",
    "*.tfstate",
    "*.tfstate.*",
    "*.tfvars",
    "*.tfvars.json",
    "*.tfplan",
    "*.plan",
    "*credentials*.json",
    "*service-account*.json",
    "*secret*.json",
    "*referencia*",
    "*referência*",
    "*reference-private*",
)
SECRET_PATTERNS = {
    "private-key-marker": re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    "github-token": re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[\w]{30,})\b"),
    "google-api-key": re.compile(r"\bAIza[A-Za-z0-9_-]{35}\b"),
    "aws-access-key": re.compile(r"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b"),
    "service-account-json": re.compile(r'"type"\s*:\s*"service_account"'),
    "email-address": re.compile(r"\b[\w.%+-]+@[\w.-]+\.[A-Za-z]{2,}\b"),
    "authenticated-url": re.compile(r"https?://[^/\s:]+:[^/@\s]+@"),
    "credential-assignment": re.compile(
        r"(?i)(?:password|passwd|client_secret|access_token|refresh_token)"
        r"\s*[\"']?\s*[:=]\s*[\"'][^\"'\n]{8,}[\"']"
    ),
}


def safe_file(root, name):
    """Reject traversal, alternate separators, generated roots and symlinks."""
    path = PurePosixPath(name)
    if (
        not re.fullmatch(r"[A-Za-z0-9_./-]+", name)
        or path.is_absolute()
        or path.as_posix() != name
        or any(part in {".", ".."} | GENERATED_DIRS for part in path.parts)
    ):
        raise ValueError("unsafe manifest path")
    target = root.joinpath(*path.parts)
    for parent in (target, *target.parents):
        if parent == root:
            break
        if parent.is_symlink():
            raise ValueError("symlink in manifest path")
    if not target.resolve().is_relative_to(root.resolve()) or not target.is_file():
        raise ValueError("missing or external manifest file")
    return target


def read_manifest(root, filename):
    text = safe_file(root, filename).read_text(encoding="utf-8")
    names = [line.strip() for line in text.splitlines() if line.strip()]
    if not names or len({name.casefold() for name in names}) != len(names):
        raise ValueError("empty or duplicate manifest")
    for name in names:
        safe_file(root, name)
    return names


def forbidden_name(name):
    lower = name.lower()
    if any(fnmatch.fnmatch(lower, pattern) for pattern in FORBIDDEN_NAMES):
        return True
    return Path(name).name.startswith(".env") and Path(name).name != ".env.example"


def visible_files(root):
    """Do not use .gitignore to decide what needs source review."""
    for directory, subdirs, files in os.walk(root, followlinks=False):
        subdirs[:] = [
            name
            for name in subdirs
            if name not in GENERATED_DIRS and not name.endswith(".egg-info")
        ]
        for name in subdirs:
            target = Path(directory) / name
            if target.is_symlink():
                yield target.relative_to(root).as_posix()
        for name in files:
            relative = (Path(directory) / name).relative_to(root).as_posix()
            if relative not in GENERATED_FILES:
                yield relative


def check_release(root):
    root = Path(root).resolve()
    findings = []
    try:
        allowed = set(read_manifest(root, "release-manifest.txt"))
        deployment = set(read_manifest(root, "deployment-manifest.txt"))
    except (OSError, ValueError, UnicodeError):
        return ["manifest: invalid, missing, duplicated or unsafe entry"]
    if not deployment <= allowed:
        findings.append("deployment-manifest.txt: entries absent from release manifest")
    for name in sorted(allowed | set(visible_files(root))):
        if name not in allowed:
            findings.append(f"{name}: file absent from release manifest")
            continue
        if forbidden_name(name):
            findings.append(f"{name}: forbidden sensitive filename")
            continue
        try:
            text = safe_file(root, name).read_text(encoding="utf-8")
        except (OSError, ValueError, UnicodeError):
            findings.append(f"{name}: unsafe or non-text release input")
            continue
        for number, line in enumerate(text.splitlines(), 1):
            for rule, pattern in SECRET_PATTERNS.items():
                if pattern.search(line):
                    findings.append(f"{name}:{number}: {rule} (value omitted)")
    if (root / ".git").exists():
        result = subprocess.run(
            ["git", "-C", str(root), "ls-files", "--cached", "-z"],
            check=True,
            capture_output=True,
        )
        for name in result.stdout.decode("utf-8").split("\0"):
            if name and name not in allowed:
                findings.append(f"{name}: tracked file absent from release manifest")
    return findings


def main():
    root = Path(__file__).resolve().parents[1]
    findings = check_release(root)
    for finding in findings:
        print(finding)
    if findings:
        raise SystemExit(1)
    print("Release inputs passed manifest and secret-pattern checks.")


if __name__ == "__main__":
    main()
