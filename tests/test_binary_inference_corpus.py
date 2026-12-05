"""Acceptance tests driven by the binary inference fixture corpus."""

import json
from pathlib import Path

import pytest

from tree.codecs.bytes_codec import detect_binary_facets
from tree.types import parse_json_type

_CORPUS = Path(__file__).parent / "fixtures" / "binary_inference_cases.json"


def _load_cases():
    data = json.loads(_CORPUS.read_text(encoding="utf-8"))
    for category, entries in data.items():
        if category == "_meta":
            continue
        for case_id, entry in entries.items():
            yield pytest.param(category, case_id, entry, id=f"{category}::{case_id}")


@pytest.mark.parametrize("category,case_id,entry", list(_load_cases()))
def test_corpus_entry(category, case_id, entry):
    got = str(parse_json_type(entry["value"]))
    if category == "ambiguous":
        assert got == entry["current"], f"{case_id} classification drifted"
    else:
        assert got == entry["expected"], f"{case_id} inferred {got}"

    if entry.get("expected_content") is None:
        return
    facets = detect_binary_facets(entry["value"])
    assert facets is not None, f"{case_id} did not decode"
    assert facets.content.value == entry["expected_content"], f"{case_id} content drifted"
    assert facets.encoding.value == entry["expected_encoding"], f"{case_id} encoding drifted"


def test_every_entry_records_the_required_fields():
    data = json.loads(_CORPUS.read_text(encoding="utf-8"))
    for category, entries in data.items():
        if category == "_meta":
            continue
        for case_id, entry in entries.items():
            for field in ("value", "expected", "current", "why", "expected_content", "expected_encoding"):
                assert field in entry, f"{category}::{case_id} missing {field}"


def test_corpus_covers_each_category():
    data = json.loads(_CORPUS.read_text(encoding="utf-8"))
    expected = {
        "true_positive",
        "true_positive_urlsafe",
        "false_positive",
        "false_negative",
        "intentional_miss",
        "gate_below",
        "ambiguous",
        "scope_question",
    }
    assert expected <= set(data)
    for category in expected:
        assert data[category], f"{category} must not be empty"
