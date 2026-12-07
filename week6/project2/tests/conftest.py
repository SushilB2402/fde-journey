import pytest


@pytest.fixture(autouse=True)
def _set_test_api_key(monkeypatch):
    monkeypatch.setenv("API_KEY", "test-dummy-key-for-pytest")