"""HMAC signing and verification tests."""

import pytest

from src.auth import hmac as hm


def test_sign_is_deterministic(monkeypatch):
    monkeypatch.setattr(hm.settings, "hmac_secret", "test-secret", raising=False)
    assert hm.sign(b"hello") == hm.sign(b"hello")
    assert len(hm.sign(b"hello")) == 64


def test_verify_accepts_good_signature(monkeypatch):
    monkeypatch.setattr(hm.settings, "hmac_secret", "test-secret", raising=False)
    body = b'{"a":1}'
    hm.verify_or_raise(body, hm.sign(body))


def test_verify_rejects_bad_signature(monkeypatch):
    monkeypatch.setattr(hm.settings, "hmac_secret", "test-secret", raising=False)
    with pytest.raises(ValueError):
        hm.verify_or_raise(b"hello", "deadbeef")


def test_verify_rejects_wrong_secret(monkeypatch):
    monkeypatch.setattr(hm.settings, "hmac_secret", "secret-one", raising=False)
    body = b"hello"
    sig = hm.sign(body)
    monkeypatch.setattr(hm.settings, "hmac_secret", "secret-two", raising=False)
    with pytest.raises(ValueError):
        hm.verify_or_raise(body, sig)
