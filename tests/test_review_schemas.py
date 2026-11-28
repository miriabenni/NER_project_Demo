"""Schema tests for the entity review request contract (task 1.1)."""

import pytest
from pydantic import ValidationError

from app.models.entity import CorrectionInput


@pytest.mark.parametrize(
    ("payload", "expected_action", "expected_value"),
    [
        ({"action": "correct"}, "correct", None),
        ({"correction_type": "wrong"}, "wrong", None),
        (
            {"action": "corrected", "corrected_value": "Jane Smith"},
            "corrected",
            "Jane Smith",
        ),
    ],
)
def test_review_request_accepts_all_actions_and_alias(
    payload, expected_action, expected_value
):
    parsed = CorrectionInput(**payload)
    assert parsed.action == expected_action
    assert parsed.corrected_value == expected_value


@pytest.mark.parametrize(
    "payload",
    [
        {"action": "unknown"},
        {"action": "corrected"},
        {"action": "corrected", "corrected_value": "   "},
        {"action": "correct", "corrected_value": "Jane Smith"},
        {"action": "wrong", "corrected_value": "Jane Smith"},
    ],
)
def test_review_request_rejects_invalid_input(payload):
    with pytest.raises(ValidationError):
        CorrectionInput(**payload)
