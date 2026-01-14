"""Tests for health check endpoints."""
import pytest


class TestLivenessProbe:
    def test_live_returns_200(self, client):
        response = client.get("/health/live")
        assert response.status_code == 200
        assert response.json() == {"status": "ok"}


class TestReadinessProbe:
    def test_ready_returns_200_when_configured(self, client):
        response = client.get("/health/ready")
        assert response.status_code == 200


class TestMetricsEndpoint:
    def test_metrics_returns_200(self, client):
        response = client.get("/metrics")
        assert response.status_code == 200
        assert "http_requests_total" in response.text
