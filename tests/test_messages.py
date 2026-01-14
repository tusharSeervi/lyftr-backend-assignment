"""Tests for GET /messages endpoint."""
import json
import pytest


def insert_test_messages(client, valid_signature, messages):
    for msg in messages:
        body = json.dumps(msg).encode()
        sig = valid_signature(body)
        client.post("/webhook", content=body, headers={"Content-Type": "application/json", "X-Signature": sig})


class TestMessagesPagination:
    def test_default_pagination(self, client, valid_signature):
        messages = [{"message_id": f"m{i}", "from": "+919876543210", "to": "+14155550100", "ts": f"2025-01-15T10:{i:02d}:00Z"} for i in range(5)]
        insert_test_messages(client, valid_signature, messages)
        response = client.get("/messages")
        data = response.json()
        assert data["limit"] == 50
        assert data["offset"] == 0
        assert data["total"] == 5

    def test_limit_parameter(self, client, valid_signature):
        messages = [{"message_id": f"m{i}", "from": "+919876543210", "to": "+14155550100", "ts": f"2025-01-15T10:{i:02d}:00Z"} for i in range(10)]
        insert_test_messages(client, valid_signature, messages)
        response = client.get("/messages?limit=3")
        data = response.json()
        assert len(data["data"]) == 3
        assert data["total"] == 10


class TestMessagesFiltering:
    def test_filter_by_from(self, client, valid_signature):
        messages = [
            {"message_id": "m1", "from": "+919876543210", "to": "+14155550100", "ts": "2025-01-15T10:00:00Z"},
            {"message_id": "m2", "from": "+911234567890", "to": "+14155550100", "ts": "2025-01-15T10:01:00Z"},
        ]
        insert_test_messages(client, valid_signature, messages)
        response = client.get("/messages?from=%2B919876543210")
        assert response.json()["total"] == 1

    def test_filter_by_text_search(self, client, valid_signature):
        messages = [
            {"message_id": "m1", "from": "+919876543210", "to": "+14155550100", "ts": "2025-01-15T10:00:00Z", "text": "Hello World"},
            {"message_id": "m2", "from": "+919876543210", "to": "+14155550100", "ts": "2025-01-15T10:01:00Z", "text": "Goodbye"},
        ]
        insert_test_messages(client, valid_signature, messages)
        response = client.get("/messages?q=Hello")
        assert response.json()["total"] == 1
