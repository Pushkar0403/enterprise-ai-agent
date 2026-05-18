"""Mock servers for IT REST API and HR SOAP service."""

import uuid
from fastapi import FastAPI, Form, Request, Response, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from typing import Optional

# ============================================================================
# MOCK IT SERVICE (REST/JSON) - Runs on port 8001
# ============================================================================

it_service_app = FastAPI(title="Mock IT Service API")

# Simple in-memory token store
valid_tokens: dict[str, str] = {}


@it_service_app.post("/oauth/token")
async def oauth_token(
    grant_type: str = Form(...),
    client_id: str = Form(...),
    client_secret: str = Form(...),
):
    """OAuth2 client credentials token endpoint."""
    # Simple validation
    if client_id == "enterprise-agent-client" and client_secret == "client-secret-12345":
        token = str(uuid.uuid4())
        valid_tokens[token] = client_id
        return {
            "access_token": token,
            "token_type": "bearer",
            "expires_in": 3600,
        }
    raise HTTPException(status_code=401, detail="Invalid client credentials")


def verify_bearer_token(request: Request) -> bool:
    """Verify the bearer token in the request."""
    auth = request.headers.get("Authorization", "")
    if auth.startswith("Bearer "):
        token = auth[7:]
        return token in valid_tokens
    return False


class PasswordResetRequest(BaseModel):
    employee_id: str
    email: str
    reason: str = "user_request"


@it_service_app.post("/api/v1/password-reset")
async def password_reset(request: Request, payload: PasswordResetRequest):
    """Handle password reset request."""
    if not verify_bearer_token(request):
        raise HTTPException(status_code=401, detail="Unauthorized")

    request_id = f"PWD-{uuid.uuid4().hex[:8].upper()}"
    return {
        "request_id": request_id,
        "status": "submitted",
        "message": f"Password reset initiated for {payload.email}. Check your email for reset link.",
        "estimated_time": "15 minutes",
    }


class SoftwareRequestPayload(BaseModel):
    employee_id: str
    software_name: str
    justification: str
    manager_email: Optional[str] = None


@it_service_app.post("/api/v1/software-request")
async def software_request(request: Request, payload: SoftwareRequestPayload):
    """Handle software installation request."""
    if not verify_bearer_token(request):
        raise HTTPException(status_code=401, detail="Unauthorized")

    request_id = f"SW-{uuid.uuid4().hex[:8].upper()}"

    # Auto-approved software list
    auto_approved = ["visual studio code", "docker desktop", "postman"]
    needs_approval = payload.software_name.lower() not in auto_approved

    return {
        "request_id": request_id,
        "status": "pending_approval" if needs_approval else "approved",
        "approval_required": needs_approval,
        "message": (
            f"Software request for {payload.software_name} submitted. "
            + ("Awaiting manager approval." if needs_approval else "Auto-approved, installation will begin shortly.")
        ),
    }


@it_service_app.get("/api/v1/requests/{request_id}")
async def get_request_status(request: Request, request_id: str):
    """Get request status."""
    if not verify_bearer_token(request):
        raise HTTPException(status_code=401, detail="Unauthorized")

    return {
        "request_id": request_id,
        "status": "in_progress",
        "updated_at": "2024-01-15T10:30:00Z",
        "message": "Request is being processed",
    }


# ============================================================================
# MOCK HR SYSTEM (SOAP/XML) - Runs on port 8002
# ============================================================================

hr_service_app = FastAPI(title="Mock HR SOAP Service")

SOAP_NS = "http://hr.company.com/services"


def create_soap_response(body_content: str) -> str:
    """Wrap content in a SOAP envelope."""
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<soap:Envelope xmlns:soap="http://schemas.xmlsoap.org/soap/envelope/"
               xmlns:hr="{SOAP_NS}">
    <soap:Body>
        {body_content}
    </soap:Body>
</soap:Envelope>"""


@hr_service_app.post("/soap/hr")
async def soap_endpoint(request: Request):
    """Handle SOAP requests for HR services."""
    body = await request.body()
    xml_content = body.decode("utf-8")

    # Simple parsing to determine operation
    if "GetLeaveBalance" in xml_content:
        # Extract employee ID (simple string search)
        import re

        match = re.search(r"<hr:EmployeeId>(\w+)</hr:EmployeeId>", xml_content)
        emp_id = match.group(1) if match else "UNKNOWN"

        response_body = f"""
        <hr:GetLeaveBalanceResponse xmlns:hr="{SOAP_NS}">
            <hr:EmployeeId>{emp_id}</hr:EmployeeId>
            <hr:AnnualLeave>15.5</hr:AnnualLeave>
            <hr:SickLeave>8.0</hr:SickLeave>
            <hr:PersonalLeave>2.0</hr:PersonalLeave>
            <hr:TotalAvailable>25.5</hr:TotalAvailable>
        </hr:GetLeaveBalanceResponse>
        """
    elif "SubmitLeaveRequest" in xml_content:
        request_id = f"LV-{uuid.uuid4().hex[:8].upper()}"
        response_body = f"""
        <hr:SubmitLeaveRequestResponse xmlns:hr="{SOAP_NS}">
            <hr:RequestId>{request_id}</hr:RequestId>
            <hr:Status>submitted</hr:Status>
            <hr:Message>Leave request submitted successfully. Pending manager approval.</hr:Message>
        </hr:SubmitLeaveRequestResponse>
        """
    elif "GetEmployeeInfo" in xml_content:
        import re

        match = re.search(r"<hr:EmployeeId>(\w+)</hr:EmployeeId>", xml_content)
        emp_id = match.group(1) if match else "UNKNOWN"

        response_body = f"""
        <hr:GetEmployeeInfoResponse xmlns:hr="{SOAP_NS}">
            <hr:EmployeeId>{emp_id}</hr:EmployeeId>
            <hr:Name>John Doe</hr:Name>
            <hr:Department>Engineering</hr:Department>
            <hr:Manager>Jane Smith</hr:Manager>
        </hr:GetEmployeeInfoResponse>
        """
    else:
        response_body = f"""
        <soap:Fault>
            <faultcode>soap:Client</faultcode>
            <faultstring>Unknown operation</faultstring>
        </soap:Fault>
        """

    soap_response = create_soap_response(response_body)
    return Response(content=soap_response, media_type="text/xml")


# ============================================================================
# Runner script for mock servers
# ============================================================================

if __name__ == "__main__":
    import sys
    import uvicorn

    if len(sys.argv) < 2:
        print("Usage: python mock_servers.py [it|hr]")
        sys.exit(1)

    server_type = sys.argv[1].lower()

    if server_type == "it":
        print("Starting Mock IT Service on port 8001...")
        uvicorn.run(it_service_app, host="0.0.0.0", port=8001)
    elif server_type == "hr":
        print("Starting Mock HR SOAP Service on port 8002...")
        uvicorn.run(hr_service_app, host="0.0.0.0", port=8002)
    else:
        print(f"Unknown server type: {server_type}")
        sys.exit(1)
