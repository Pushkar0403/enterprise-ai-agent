"""Tests for integration clients."""

import pytest
from lxml import etree

from integrations.rest_client import (
    PasswordResetRequest,
    PasswordResetResponse,
    SoftwareRequestPayload,
    SoftwareRequestResponse,
    ITServiceClient,
)
from integrations.soap_client import (
    HRSystemClient,
    LeaveBalanceResponse,
    LeaveRequestResponse,
    SOAP_ENVELOPE,
)


class TestRESTModels:
    """Tests for REST API models."""

    def test_password_reset_request_model(self):
        """Test PasswordResetRequest model."""
        request = PasswordResetRequest(
            employee_id="EMP001",
            email="test@company.com",
            reason="forgot_password",
        )
        assert request.employee_id == "EMP001"
        assert request.email == "test@company.com"
        assert request.reason == "forgot_password"

    def test_password_reset_request_default_reason(self):
        """Test default reason value."""
        request = PasswordResetRequest(
            employee_id="EMP001",
            email="test@company.com",
        )
        assert request.reason == "user_request"

    def test_password_reset_response_model(self):
        """Test PasswordResetResponse model."""
        response = PasswordResetResponse(
            request_id="PWD-12345678",
            status="submitted",
            message="Password reset initiated",
            estimated_time="15 minutes",
        )
        assert response.request_id == "PWD-12345678"
        assert response.status == "submitted"

    def test_software_request_payload_model(self):
        """Test SoftwareRequestPayload model."""
        payload = SoftwareRequestPayload(
            employee_id="EMP001",
            software_name="Visual Studio Code",
            justification="Development work",
            manager_email="manager@company.com",
        )
        assert payload.employee_id == "EMP001"
        assert payload.software_name == "Visual Studio Code"
        assert payload.manager_email == "manager@company.com"

    def test_software_request_optional_manager(self):
        """Test optional manager_email."""
        payload = SoftwareRequestPayload(
            employee_id="EMP001",
            software_name="VS Code",
            justification="Need for coding",
        )
        assert payload.manager_email is None

    def test_software_request_response_model(self):
        """Test SoftwareRequestResponse model."""
        response = SoftwareRequestResponse(
            request_id="SW-12345678",
            status="approved",
            approval_required=False,
            message="Auto-approved",
        )
        assert response.request_id == "SW-12345678"
        assert response.approval_required is False


class TestSOAPClient:
    """Tests for SOAP client functionality."""

    def test_soap_envelope_structure(self):
        """Test SOAP envelope template is valid XML."""
        body = "<hr:TestOperation><hr:Data>test</hr:Data></hr:TestOperation>"
        envelope = SOAP_ENVELOPE.format(body=body)

        # Should parse without error
        root = etree.fromstring(envelope.encode())
        assert root is not None

        # Check structure
        assert "Envelope" in root.tag
        body_elem = root.find(".//{http://schemas.xmlsoap.org/soap/envelope/}Body")
        assert body_elem is not None

    def test_leave_balance_response_model(self):
        """Test LeaveBalanceResponse model."""
        response = LeaveBalanceResponse(
            employee_id="EMP001",
            annual_leave=15.5,
            sick_leave=8.0,
            personal_leave=2.0,
            total_available=25.5,
        )
        assert response.employee_id == "EMP001"
        assert response.annual_leave == 15.5
        assert response.total_available == 25.5

    def test_leave_request_response_model(self):
        """Test LeaveRequestResponse model."""
        response = LeaveRequestResponse(
            request_id="LV-12345678",
            status="submitted",
            message="Leave request submitted",
        )
        assert response.request_id == "LV-12345678"
        assert response.status == "submitted"

    def test_hr_client_initialization(self):
        """Test HRSystemClient initialization."""
        client = HRSystemClient()
        assert client.base_url is not None
        assert "/soap/hr" in client.soap_endpoint

    def test_hr_client_custom_url(self):
        """Test HRSystemClient with custom URL."""
        client = HRSystemClient(base_url="http://custom-host:9000")
        assert client.base_url == "http://custom-host:9000"
        assert client.soap_endpoint == "http://custom-host:9000/soap/hr"

    def test_build_soap_request(self):
        """Test SOAP request building."""
        client = HRSystemClient()
        body = "<hr:Test>data</hr:Test>"
        request = client._build_soap_request(body)

        assert '<?xml version="1.0"' in request
        assert "soap:Envelope" in request
        assert "soap:Body" in request
        assert body in request


class TestITServiceClient:
    """Tests for IT Service REST client."""

    def test_client_initialization(self):
        """Test ITServiceClient initialization."""
        client = ITServiceClient()
        assert client.base_url is not None

    def test_client_custom_url(self):
        """Test ITServiceClient with custom URL."""
        client = ITServiceClient(base_url="http://custom-it:9001")
        assert client.base_url == "http://custom-it:9001"


class TestXMLParsing:
    """Tests for XML parsing in SOAP client."""

    def test_parse_valid_soap_response(self):
        """Test parsing a valid SOAP response."""
        client = HRSystemClient()
        xml_response = """<?xml version="1.0" encoding="UTF-8"?>
        <soap:Envelope xmlns:soap="http://schemas.xmlsoap.org/soap/envelope/"
                       xmlns:hr="http://hr.company.com/services">
            <soap:Body>
                <hr:GetLeaveBalanceResponse>
                    <hr:AnnualLeave>15.5</hr:AnnualLeave>
                </hr:GetLeaveBalanceResponse>
            </soap:Body>
        </soap:Envelope>"""

        result = client._parse_soap_response(xml_response)
        assert result is not None
        assert "GetLeaveBalanceResponse" in result.tag

    def test_parse_invalid_soap_response(self):
        """Test parsing invalid SOAP response raises error."""
        client = HRSystemClient()
        invalid_xml = """<?xml version="1.0"?>
        <soap:Envelope xmlns:soap="http://schemas.xmlsoap.org/soap/envelope/">
            <soap:Body></soap:Body>
        </soap:Envelope>"""

        with pytest.raises(ValueError, match="Invalid SOAP response"):
            client._parse_soap_response(invalid_xml)
