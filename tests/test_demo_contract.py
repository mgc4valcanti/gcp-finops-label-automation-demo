import json
import re
from decimal import Decimal
from pathlib import Path
from unittest.mock import Mock

import pytest

import finops_labels
from finops_labels.config import Config
from finops_labels.event_parser import parse_event
from finops_labels.label_service import is_gke, propagate
from tests.helpers import DISK, SNAPSHOT, VM, entry, envelope, path, resource

ROOT = Path(__file__).resolve().parents[1]
KEYS = {"nome_servidor", "area_negocio", "centro_custo", "equipe"}


def test_imports_resolve_to_this_demonstration():
    assert Path(finops_labels.__file__).resolve().is_relative_to(ROOT / "src")


def test_label_contract_matches_configuration_json_and_terraform():
    assert set(Config().label_keys) == KEYS
    fixtures = json.loads((ROOT / "examples/resources.json").read_text(encoding="utf-8"))
    labels = fixtures["instance"]["labels"]
    assert set(labels) - {"goog-terraform-provisioned"} == KEYS
    created = json.loads(
        (ROOT / "examples/sample_events/03-instance-insert.json").read_text(encoding="utf-8")
    )
    assert created["protoPayload"]["request"]["labels"] == labels
    terraform = (ROOT / "infra/terraform/variables.tf").read_text(encoding="utf-8")
    template = (ROOT / ".env.example").read_text(encoding="utf-8")
    for key in KEYS:
        assert f'"{key}"' in terraform
        assert key in template


def test_professional_indicators_are_confined_to_readme():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    results = readme.split("### Resultados da iniciativa FinOps", 1)[1].split("### O problema", 1)[
        0
    ]
    values = set(re.findall(r"\b\d+(?:[.,]\d+)?(?=%|\s+pontos percentuais)", results))
    assert values, "Expected the retained indicators in the README results section"
    english = readme.split("### FinOps initiative results", 1)[1].split("### The challenge", 1)[0]
    english_values = set(re.findall(r"\b\d+(?:\.\d+)?(?=%|\s+percentage points)", english))
    assert {value.replace(",", ".") for value in values} == english_values
    for section, months, qualifier in (
        (results, ("Outubro/2025", "Outubro/2026"), "custos l\u00edquidos"),
        (english, ("October 2025", "October 2026"), "net costs"),
    ):
        assert all(month in section for month in months)
        assert qualifier in section
        rows = re.findall(r"\|[^\n]+\| ([\d.,]+)% \| \*\*([\d.,]+)%\*\* \|", section)
        assert len(rows) == 2
        attributed, unattributed = [
            [Decimal(value.replace(",", ".")) for value in row] for row in rows
        ]
        assert all(a + u == 100 for a, u in zip(attributed, unattributed, strict=True))
        delta = re.search(r"\+([\d.,]+) (?:pontos percentuais|percentage points)", section)
        assert delta is not None
        assert attributed[1] - attributed[0] == Decimal(delta[1].replace(",", "."))
    # Rounded shares do not establish the precise relative reduction.
    # Check language parity separately from calculations using displayed shares.
    alternatives = [re.escape(value.replace(",", ".")).replace(r"\.", "[.,]") for value in values]
    pattern = re.compile(r"\b(?:" + "|".join(alternatives) + r")\b")
    manifest = (ROOT / "release-manifest.txt").read_text(encoding="utf-8").splitlines()
    for name in manifest:
        if name != "README.md":
            assert not pattern.search((ROOT / name).read_text(encoding="utf-8")), name


@pytest.mark.parametrize(
    ("method", "reference", "payload", "target"),
    [
        ("disks.insert", DISK, {"sourceInstance": path(VM)}, DISK),
        ("instances.attachDisk", VM, {"source": path(DISK)}, DISK),
        ("instances.insert", VM, {}, DISK),
        ("snapshots.insert", SNAPSHOT, {"sourceDisk": path(DISK)}, SNAPSHOT),
        ("disks.createSnapshot", DISK, {"name": SNAPSHOT.name}, SNAPSHOT),
    ],
)
def test_all_events_propagate_the_complete_synthetic_label_set(method, reference, payload, target):
    labels = json.loads((ROOT / "examples/resources.json").read_text(encoding="utf-8"))["instance"][
        "labels"
    ]
    api = Mock()
    api.get.return_value = resource(labels, disks=[Mock(source=path(DISK))])
    api.merge_labels.return_value = "updated"
    parsed = parse_event(envelope(entry(method, reference, payload)))
    assert propagate(parsed, api, Config()) == "processed"
    inherited = {key: labels[key] for key in KEYS}
    api.merge_labels.assert_called_once_with(target, inherited, is_gke)
