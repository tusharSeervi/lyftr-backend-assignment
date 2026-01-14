"""Tests for GET /stats endpoint."""
import json
import pytest


def insert_test_messages(client, valid_signature, messages):
    for msg in messages:
        body = json.dumps(msg).encode()
        sig = valid_signature(body)
        client.post("/webhook", content=body, headers={"Content-Type": "application/json", "X-Signature": sig})


class TestStatsEndpoint:
    def test_empty_stats(self, client):
        response = client.get("/stats")
        data = response.json()
        assert data["total_messages"] == 0
        assert data["senders_count"] == 0
        assert data["first_message_ts"] is None

    def test_total_messages(self, client, valid_signature):
        messages = [{"message_id": f"m{i}", "from": "+919876543210", "to": "+14155550100", "ts": f"2025-01-15T10:{i:02d}:00Z"} for i in range(5)]
        insert_test_messages(client, valid_signature, messages)
        response = client.get("/stats")
        assert response.json()["total_messages"] == 5

    def test_senders_count(self, client, valid_signature):
        messages = [
            {"message_id": "m1", "from": "+919876543210", "to": "+14155550100", "ts": "2025-01-15T10:00:00Z"},
            {"message_id": "m2", "from": "+911234567890", "to": "+14155550100", "ts": "2025-01-15T10:01:00Z"},
        ]
        insert_test_messages(client, valid_signature, messages)
        response = client.get("/stats")
        assert response.json()["senders_count"] == 2
