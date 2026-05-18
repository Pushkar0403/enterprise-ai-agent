"""REST client for IT Service integration (JSON payloads)."""

import httpx
from typing import Optional
from pydantic import BaseModel

from app.config import settings


class PasswordResetRequest(BaseModel):
    """Request to reset a user's password."""

    employee_id: str
    email: str
    reason: str = "user_request"


class PasswordResetResponse(BaseModel):
    """Response from password reset request."""

    request_id: str
    status: str
    message: str
    estimated_time: str


class SoftwareRequestPayload(BaseModel):
    """Request for software installation."""

    employee_id: str
    software_name: str
    justification: str
    manager_email: Optional[str] = None


class SoftwareRequestResponse(BaseModel):
    """Response from software request."""

    request_id: str
    status: str
    approval_required: bool
    message: str


class ITServiceClient:
    """
    REST client for IT Service Management system.

    Uses OAuth2 client credentials flow for authentication.
    All payloads are JSON.
    """

    def __init__(self, base_url: Optional[str] = None):
        self.base_url = base_url or settings.rest_api_base_url
        self._access_token: Optional[str] = None

    async def _get_access_token(self) -> str:
        """Get OAuth2 access token using client credentials flow."""
        if self._access_token:
            return self._access_token

        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.base_url}/oauth/token",
                data={
                    "grant_type": "client_credentials",
                    "client_id": settings.oauth2_client_id,
                    "client_secret": settings.oauth2_client_secret,
                },
            )
            response.raise_for_status()
            data = response.json()
            self._access_token = data["access_token"]
            return self._access_token

    async def _make_request(
        self, method: str, endpoint: str, json_data: Optional[dict] = None
    ) -> dict:
        """Make an authenticated request to the IT service."""
        token = await self._get_access_token()
        headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        }

        async with httpx.AsyncClient() as client:
            response = await client.request(
                method=method,
                url=f"{self.base_url}{endpoint}",
                headers=headers,
                json=json_data,
            )
            response.raise_for_status()
            return response.json()

    async def request_password_reset(
        self, employee_id: str, email: str, reason: str = "user_request"
    ) -> PasswordResetResponse:
        """Submit a password reset request."""
        payload = PasswordResetRequest(
            employee_id=employee_id, email=email, reason=reason
        )
        result = await self._make_request(
            "POST", "/api/v1/password-reset", json_data=payload.model_dump()
        )
        return PasswordResetResponse(**result)

    async def request_software(
        self,
        employee_id: str,
        software_name: str,
        justification: str,
        manager_email: Optional[str] = None,
    ) -> SoftwareRequestResponse:
        """Submit a software installation request."""
        payload = SoftwareRequestPayload(
            employee_id=employee_id,
            software_name=software_name,
            justification=justification,
            manager_email=manager_email,
        )
        result = await self._make_request(
            "POST", "/api/v1/software-request", json_data=payload.model_dump()
        )
        return SoftwareRequestResponse(**result)

    async def get_request_status(self, request_id: str) -> dict:
        """Get the status of a previous request."""
        return await self._make_request("GET", f"/api/v1/requests/{request_id}")
