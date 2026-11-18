import json
import shutil
import subprocess
from pathlib import Path
from zipfile import ZipFile

import pytest

from scripts.package_demo import build_archive
from scripts.release_guard import check_release, read_manifest, safe_file


@pytest.fixture
def release_tree(tmp_path):
    names = ["main.py", "deployment-manifest.txt", "release-manifest.txt"]
    (tmp_path / "main.py").write_text('print("synthetic")\n', encoding="utf-8")
    (tmp_path / "deployment-manifest.txt").write_text("main.py\n", encoding="utf-8")
    (tmp_path / "release-manifest.txt").write_text("\n".join(names) + "\n", encoding="utf-8")
    return tmp_path


def test_unlisted_file_is_rejected_even_if_git_would_ignore_it(release_tree):
    (release_tree / ".env").write_text("SYNTHETIC_LOCAL_ONLY=demo\n", encoding="utf-8")
    assert any(".env:" in finding for finding in check_release(release_tree))
    with pytest.raises(ValueError, match="Release checks failed"):
        build_archive(release_tree, release_tree / ".validation/review.zip")


def test_unlisted_python_module_cannot_enter_source_archive(release_tree):
    module = release_tree / "src/finops_labels/private_module.py"
    module.parent.mkdir(parents=True)
    module.write_text("# synthetic test input, not a real reference\n", encoding="utf-8")
    with pytest.raises(ValueError, match="Release checks failed"):
        build_archive(release_tree, release_tree / ".validation/source.zip", source_only=True)


@pytest.mark.parametrize("name", ["../outside.py", "/absolute.py", "a/../../outside.py"])
def test_manifest_cannot_escape_the_workspace(release_tree, name):
    with pytest.raises(ValueError, match="unsafe manifest path"):
        safe_file(release_tree, name)


def test_duplicate_manifest_entries_fail_closed(release_tree):
    (release_tree / "deployment-manifest.txt").write_text("main.py\nmain.py\n", encoding="utf-8")
    assert check_release(release_tree)


def test_secret_findings_do_not_echo_values(release_tree):
    synthetic_token = "gh" + "p_" + "x" * 36
    (release_tree / "main.py").write_text(f'token = "{synthetic_token}"\n', encoding="utf-8")
    findings = check_release(release_tree)
    assert any("main.py:1: github-token" in item for item in findings)
    assert synthetic_token not in json.dumps(findings)


@pytest.fixture
def metrics_readme(release_tree):
    root = Path(__file__).resolve().parents[1]
    readme = (root / "README.md").read_text(encoding="utf-8")
    (release_tree / "README.md").write_text(readme, encoding="utf-8")
    manifest = release_tree / "release-manifest.txt"
    manifest.write_text(manifest.read_text(encoding="utf-8") + "README.md\n", encoding="utf-8")
    return release_tree


def test_readme_with_the_actual_indicators_is_not_blocked(metrics_readme):
    assert check_release(metrics_readme) == []


@pytest.mark.parametrize(
    ("rule", "payload"),
    [
        ("private-key-marker", "-----BEGIN " + "PRIVATE KEY-----"),
        ("github-token", "gh" + "p_" + "x" * 36),
        ("google-api-key", "AI" + "za" + "x" * 35),
        ("aws-access-key", "AK" + "IA" + "X" * 16),
        ("service-account-json", json.dumps({"type": "service" + "_account"})),
        ("email-address", "demo" + "@" + "example.invalid"),
        ("authenticated-url", "https://" + "demo-user:demo-value" + "@" + "example.invalid"),
        ("credential-assignment", "pass" + 'word = "synthetic-test-only"'),
    ],
)
def test_indicators_never_exempt_readme_from_secret_checks(metrics_readme, rule, payload):
    readme = metrics_readme / "README.md"
    readme.write_text(readme.read_text(encoding="utf-8") + "\n" + payload + "\n", encoding="utf-8")
    findings = check_release(metrics_readme)
    assert any(item.startswith("README.md:") and rule in item for item in findings)
    assert payload not in json.dumps(findings)
    with pytest.raises(ValueError, match="Release checks failed"):
        build_archive(metrics_readme, metrics_readme / ".validation/review.zip")


def test_indicators_in_readme_do_not_exempt_other_files_from_scanning(metrics_readme):
    token = "gh" + "p_" + "x" * 36
    (metrics_readme / "main.py").write_text(f'token = "{token}"\n', encoding="utf-8")
    assert any("main.py:1: github-token" in item for item in check_release(metrics_readme))


def test_plaintext_credential_assignment_is_reported_without_value(release_tree):
    synthetic_value = "fictional-" + "value-for-test"
    variable = "pass" + "word"
    (release_tree / "main.py").write_text(f'{variable} = "{synthetic_value}"\n', encoding="utf-8")
    findings = check_release(release_tree)
    assert any("credential-assignment" in item for item in findings)
    assert synthetic_value not in json.dumps(findings)


def test_archive_contains_only_declared_relative_paths(release_tree):
    (release_tree / ".validation").mkdir()
    (release_tree / ".validation/local-notes.txt").write_text("not for release", encoding="utf-8")
    output = build_archive(release_tree, release_tree / ".validation/review.zip")
    with ZipFile(output) as archive:
        assert set(archive.namelist()) == set(read_manifest(release_tree, "release-manifest.txt"))
        assert all(".." not in name and not name.startswith("/") for name in archive.namelist())


def test_source_archive_uses_the_same_manifest_as_terraform(release_tree):
    output = build_archive(release_tree, release_tree / ".validation/source.zip", source_only=True)
    with ZipFile(output) as archive:
        assert archive.namelist() == ["main.py"]


def test_archive_output_cannot_overwrite_reviewed_sources(release_tree):
    with pytest.raises(ValueError, match="only under"):
        build_archive(release_tree, release_tree / "main.py")


def test_generated_but_tracked_file_is_rejected(release_tree):
    subprocess.run(["git", "init", "-q", str(release_tree)], check=True, capture_output=True)
    (release_tree / ".validation").mkdir()
    (release_tree / ".validation/tracked.txt").write_text("synthetic", encoding="utf-8")
    subprocess.run(
        ["git", "-C", str(release_tree), "add", ".validation/tracked.txt"],
        check=True,
        capture_output=True,
    )
    assert any("tracked file absent" in item for item in check_release(release_tree))


@pytest.mark.parametrize("name", ["candidate.p12", "candidate.pfx", "candidate.tfvars.json"])
def test_ignore_rules_cover_additional_sensitive_formats(tmp_path, name):
    root = Path(__file__).resolve().parents[1]
    shutil.copyfile(root / ".gitignore", tmp_path / ".gitignore")
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True, capture_output=True)
    result = subprocess.run(
        ["git", "-C", str(tmp_path), "check-ignore", "--no-index", name],
        capture_output=True,
    )
    assert result.returncode == 0
