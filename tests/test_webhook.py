"""Tests for POST /webhook endpoint."""
import json
import pytest


class TestWebhookSignature:
    def test_missing_signature_returns_401(self, client, sample_message):
        response = client.post("/webhook", json=sample_message, headers={"Content-Type": "application/json"})
        assert response.status_code == 401
        assert response.json()["detail"] == "invalid signature"

    def test_invalid_signature_returns_401(self, client, sample_message):
        response = client.post("/webhook", json=sample_message, headers={"Content-Type": "application/json", "X-Signature": "invalid123"})
        assert response.status_code == 401

    def test_valid_signature_returns_200(self, client, sample_message, valid_signature):
        body = json.dumps(sample_message).encode()
        sig = valid_signature(body)
        response = client.post("/webhook", content=body, headers={"Content-Type": "application/json", "X-Signature": sig})
        assert response.status_code == 200
        assert response.json() == {"status": "ok"}


class TestWebhookIdempotency:
    def test_duplicate_message_returns_200(self, client, sample_message, valid_signature):
        body = json.dumps(sample_message).encode()
        sig = valid_signature(body)
        headers = {"Content-Type": "application/json", "X-Signature": sig}
        response1 = client.post("/webhook", content=body, headers=headers)
        response2 = client.post("/webhook", content=body, headers=headers)
        assert response1.status_code == 200
        assert response2.status_code == 200

    def test_duplicate_does_not_create_second_row(self, client, sample_message, valid_signature):
        body = json.dumps(sample_message).encode()
        sig = valid_signature(body)
        headers = {"Content-Type": "application/json", "X-Signature": sig}
        client.post("/webhook", content=body, headers=headers)
        client.post("/webhook", content=body, headers=headers)
        response = client.get("/messages")
        assert response.json()["total"] == 1
