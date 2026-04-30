from transactions.schema import ExtractionError


def test_to_dict_returns_app_stage_message():
    err = ExtractionError(app="djamo", stage="auth_wait", message="user declined fallback")

    assert err.to_dict() == {
        "app": "djamo",
        "stage": "auth_wait",
        "message": "user declined fallback",
    }
