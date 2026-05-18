"""SOAP client for HR System integration (XML payloads)."""

import httpx
from typing import Optional
from lxml import etree
from pydantic import BaseModel

from app.config import settings


# SOAP envelope template
SOAP_ENVELOPE = """<?xml version="1.0" encoding="UTF-8"?>
<soap:Envelope xmlns:soap="http://schemas.xmlsoap.org/soap/envelope/"
               xmlns:hr="http://hr.company.com/services">
    <soap:Header/>
    <soap:Body>
        {body}
    </soap:Body>
</soap:Envelope>"""


class LeaveBalanceResponse(BaseModel):
    """Leave balance information."""

    employee_id: str
    annual_leave: float
    sick_leave: float
    personal_leave: float
    total_available: float


class LeaveRequestResponse(BaseModel):
    """Response from leave request."""

    request_id: str
    status: str
    message: str


class HRSystemClient:
    """
    SOAP client for HR System.

    Uses XML request/response format over SOAP.
    """

    def __init__(self, base_url: Optional[str] = None):
        self.base_url = base_url or settings.soap_api_base_url
        self.soap_endpoint = f"{self.base_url}/soap/hr"

    def _build_soap_request(self, body: str) -> str:
        """Build a complete SOAP envelope with the given body."""
        return SOAP_ENVELOPE.format(body=body)

    def _parse_soap_response(self, xml_content: str) -> etree._Element:
        """Parse SOAP response and extract the body content."""
        root = etree.fromstring(xml_content.encode())
        # Find the Body element
        namespaces = {"soap": "http://schemas.xmlsoap.org/soap/envelope/"}
        body = root.find(".//soap:Body", namespaces)
        if body is not None and len(body) > 0:
            return body[0]
        raise ValueError("Invalid SOAP response: no body content")

    async def _send_soap_request(self, xml_payload: str) -> etree._Element:
        """Send a SOAP request and parse the response."""
        headers = {
            "Content-Type": "text/xml; charset=utf-8",
            "SOAPAction": "http://hr.company.com/services/HRService",
        }

        async with httpx.AsyncClient() as client:
            response = await client.post(
                self.soap_endpoint, content=xml_payload, headers=headers
            )
            response.raise_for_status()
            return self._parse_soap_response(response.text)

    async def get_leave_balance(self, employee_id: str) -> LeaveBalanceResponse:
        """Get leave balance for an employee."""
        body = f"""
        <hr:GetLeaveBalance>
            <hr:EmployeeId>{employee_id}</hr:EmployeeId>
        </hr:GetLeaveBalance>
        """
        xml_request = self._build_soap_request(body)
        response = await self._send_soap_request(xml_request)

        # Parse XML response
        ns = {"hr": "http://hr.company.com/services"}

        def get_text(elem: etree._Element, path: str) -> str:
            found = elem.find(path, ns)
            return found.text if found is not None and found.text else "0"

        return LeaveBalanceResponse(
            employee_id=employee_id,
            annual_leave=float(get_text(response, ".//hr:AnnualLeave")),
            sick_leave=float(get_text(response, ".//hr:SickLeave")),
            personal_leave=float(get_text(response, ".//hr:PersonalLeave")),
            total_available=float(get_text(response, ".//hr:TotalAvailable")),
        )

    async def submit_leave_request(
        self, employee_id: str, leave_type: str, start_date: str, end_date: str
    ) -> LeaveRequestResponse:
        """Submit a leave request."""
        body = f"""
        <hr:SubmitLeaveRequest>
            <hr:EmployeeId>{employee_id}</hr:EmployeeId>
            <hr:LeaveType>{leave_type}</hr:LeaveType>
            <hr:StartDate>{start_date}</hr:StartDate>
            <hr:EndDate>{end_date}</hr:EndDate>
        </hr:SubmitLeaveRequest>
        """
        xml_request = self._build_soap_request(body)
        response = await self._send_soap_request(xml_request)

        ns = {"hr": "http://hr.company.com/services"}

        def get_text(elem: etree._Element, path: str) -> str:
            found = elem.find(path, ns)
            return found.text if found is not None and found.text else ""

        return LeaveRequestResponse(
            request_id=get_text(response, ".//hr:RequestId"),
            status=get_text(response, ".//hr:Status"),
            message=get_text(response, ".//hr:Message"),
        )

    async def get_employee_info(self, employee_id: str) -> dict:
        """Get employee information."""
        body = f"""
        <hr:GetEmployeeInfo>
            <hr:EmployeeId>{employee_id}</hr:EmployeeId>
        </hr:GetEmployeeInfo>
        """
        xml_request = self._build_soap_request(body)
        response = await self._send_soap_request(xml_request)

        ns = {"hr": "http://hr.company.com/services"}

        def get_text(elem: etree._Element, path: str) -> str:
            found = elem.find(path, ns)
            return found.text if found is not None and found.text else ""

        return {
            "employee_id": employee_id,
            "name": get_text(response, ".//hr:Name"),
            "department": get_text(response, ".//hr:Department"),
            "manager": get_text(response, ".//hr:Manager"),
        }
