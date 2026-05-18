"""FastAPI main application for the Enterprise AI Agent."""

from fastapi import Depends, FastAPI, HTTPException, Form
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional

from app.agent import AgentRequest, AgentResponse, process_request
from app.auth import (
    TokenData,
    TokenResponse,
    create_access_token,
    get_current_user,
    validate_client_credentials,
)
from app.intent_classifier import classify_intent, Intent
from app.rag import search_knowledge_base

app = FastAPI(
    title="Enterprise AI Agent",
    description="A conversational AI agent for IT/HR requests with multi-system integration",
    version="1.0.0",
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============================================================================
# Health Check
# ============================================================================


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "service": "enterprise-ai-agent"}


# ============================================================================
# OAuth2 Token Endpoint
# ============================================================================


@app.post("/oauth/token", response_model=TokenResponse)
async def get_token(
    grant_type: str = Form(...),
    client_id: str = Form(...),
    client_secret: str = Form(...),
):
    """
    OAuth2 client credentials token endpoint.

    Validates client credentials and issues a JWT access token.
    """
    if grant_type != "client_credentials":
        raise HTTPException(status_code=400, detail="Unsupported grant type")

    if not validate_client_credentials(client_id, client_secret):
        raise HTTPException(status_code=401, detail="Invalid client credentials")

    access_token = create_access_token(subject=client_id)

    return TokenResponse(
        access_token=access_token,
        token_type="bearer",
        expires_in=1800,
    )


# ============================================================================
# Agent Endpoint (JWT Protected)
# ============================================================================


class QueryRequest(BaseModel):
    """Request body for agent queries."""

    query: str
    employee_id: Optional[str] = None
    email: Optional[str] = None


@app.post("/api/v1/agent", response_model=AgentResponse)
async def agent_query(
    request: QueryRequest,
    current_user: TokenData = Depends(get_current_user),
):
    """
    Main agent endpoint - processes natural language requests.

    This endpoint is protected by JWT authentication.
    It classifies the intent, retrieves relevant context via RAG,
    and routes to the appropriate workflow.
    """
    agent_request = AgentRequest(
        query=request.query,
        employee_id=request.employee_id,
        email=request.email,
    )

    response = await process_request(agent_request)
    return response


# ============================================================================
# Utility Endpoints
# ============================================================================


class ClassifyRequest(BaseModel):
    """Request body for intent classification."""

    query: str


class ClassifyResponse(BaseModel):
    """Response from intent classification."""

    intent: str
    confidence: float
    reasoning: str


@app.post("/api/v1/classify", response_model=ClassifyResponse)
async def classify_query(
    request: ClassifyRequest,
    current_user: TokenData = Depends(get_current_user),
):
    """
    Classify the intent of a query without executing workflows.

    Useful for debugging and understanding agent behavior.
    """
    result = await classify_intent(request.query)
    return ClassifyResponse(
        intent=result.intent.value,
        confidence=result.confidence,
        reasoning=result.reasoning,
    )


class SearchRequest(BaseModel):
    """Request body for knowledge base search."""

    query: str


@app.post("/api/v1/search")
async def search_kb(
    request: SearchRequest,
    current_user: TokenData = Depends(get_current_user),
):
    """
    Search the knowledge base directly.

    Returns relevant documents matching the query.
    """
    return search_knowledge_base(request.query)


@app.get("/api/v1/intents")
async def list_intents():
    """List all supported intents."""
    return {
        "intents": [
            {
                "name": intent.value,
                "description": {
                    Intent.PASSWORD_RESET: "Password reset and login issues",
                    Intent.SOFTWARE_REQUEST: "Software installation requests",
                    Intent.HR_LEAVE_QUERY: "Leave balance and time-off queries",
                    Intent.GENERAL_HELP: "General IT/HR help requests",
                }.get(intent, ""),
            }
            for intent in Intent
        ]
    }


# ============================================================================
# Run with uvicorn
# ============================================================================

if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)
