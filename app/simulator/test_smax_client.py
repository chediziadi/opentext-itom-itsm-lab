
from unittest.mock import patch, Mock
import requests

from app.integration.smax_client import create_smax_incident


def test_smax_client_success():
    mock_response = Mock()
    mock_response.status_code = 201
    mock_response.json.return_value = {
        "id": "SMAX-INC-TEST-001",
        "title": "SERVER_DOWN - TEST"
    }

    with patch(
        "app.integration.smax_client.requests.post",
        return_value=mock_response
    ) as mock_post:

        result = create_smax_incident(
            title="SERVER_DOWN - TEST",
            description="Testing successful integration.",
            severity="CRITICAL",
            node="TEST-SERVER",
            source="OPSBRIDGE",
            event_id=9001
        )

    assert result["success"] is True
    assert result["duplicate"] is False
    assert result["data"]["id"] == "SMAX-INC-TEST-001"
    mock_post.assert_called_once()


def test_smax_client_duplicate_incident():
    mock_response = Mock()
    mock_response.status_code = 409
    mock_response.json.return_value = {
        "message": "Duplicate external event ID"
    }

    with patch(
        "app.integration.smax_client.requests.post",
        return_value=mock_response
    ):
        result = create_smax_incident(
            title="SERVER_DOWN - TEST",
            description="Testing duplicate handling.",
            severity="CRITICAL",
            node="TEST-SERVER",
            source="OPSBRIDGE",
            event_id=9002
        )

    assert result["success"] is False
    assert result["duplicate"] is True
    assert result["external_event_id"] == "9002"


def test_smax_client_connection_failure():
    with patch(
        "app.integration.smax_client.requests.post",
        side_effect=requests.exceptions.ConnectionError(
            "Connection refused"
        )
    ):
        result = create_smax_incident(
            title="SERVER_DOWN - TEST",
            description="Testing connection failure.",
            severity="CRITICAL",
            node="TEST-SERVER",
            source="OPSBRIDGE",
            event_id=9003
        )

    assert result["success"] is False
    assert result["duplicate"] is False
    assert "Connection refused" in result["error"]
