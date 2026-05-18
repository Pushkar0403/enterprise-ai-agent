"""Main agent orchestration logic."""

from typing import Optional
from pydantic import BaseModel

from app.intent_classifier import Intent, classify_intent, ClassificationResult
from app.rag import retrieve_relevant_context
from app.config import settings


class AgentRequest(BaseModel):
    """Incoming request to the agent."""

    query: str
    employee_id: Optional[str] = None
    email: Optional[str] = None


class AgentResponse(BaseModel):
    """Response from the agent."""

    intent: str
    confidence: float
    response: str
    action_taken: Optional[str] = None
    request_id: Optional[str] = None
    context_used: bool = False
    integration_called: Optional[str] = None


async def generate_response_with_llm(
    query: str, intent: Intent, context: str, action_result: Optional[dict] = None
) -> str:
    """Generate a natural language response using LLM."""
    try:
        if settings.llm_provider == "anthropic" and settings.anthropic_api_key:
            import anthropic

            client = anthropic.Anthropic(api_key=settings.anthropic_api_key)

            prompt = f"""You are a helpful IT/HR assistant. Generate a brief, helpful response.

User Query: {query}
Detected Intent: {intent.value}
Relevant Context: {context[:1000] if context else 'No specific context found'}
Action Result: {action_result if action_result else 'No action taken yet'}

Respond naturally and helpfully in 2-3 sentences."""

            message = client.messages.create(
                model="claude-3-haiku-20240307",
                max_tokens=300,
                messages=[{"role": "user", "content": prompt}],
            )
            return message.content[0].text if message.content else ""

        elif settings.openai_api_key:
            from openai import OpenAI

            client = OpenAI(api_key=settings.openai_api_key)

            prompt = f"""You are a helpful IT/HR assistant. Generate a brief, helpful response.

User Query: {query}
Detected Intent: {intent.value}
Relevant Context: {context[:1000] if context else 'No specific context found'}
Action Result: {action_result if action_result else 'No action taken yet'}

Respond naturally and helpfully in 2-3 sentences."""

            response = client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[{"role": "user", "content": prompt}],
                max_tokens=300,
            )
            return response.choices[0].message.content or ""
    except Exception:
        pass

    # Fallback to template responses
    return generate_template_response(intent, action_result)


def generate_template_response(intent: Intent, action_result: Optional[dict] = None) -> str:
    """Generate template-based response when LLM is unavailable."""
    if intent == Intent.PASSWORD_RESET:
        if action_result:
            return (
                f"Your password reset request has been submitted. "
                f"Request ID: {action_result.get('request_id', 'N/A')}. "
                f"{action_result.get('message', 'Please check your email for further instructions.')}"
            )
        return (
            "To reset your password, please provide your employee ID and email. "
            "Password resets are typically processed within 15 minutes."
        )

    elif intent == Intent.SOFTWARE_REQUEST:
        if action_result:
            return (
                f"Your software request has been submitted. "
                f"Request ID: {action_result.get('request_id', 'N/A')}. "
                f"{action_result.get('message', 'You will be notified once the request is processed.')}"
            )
        return (
            "To request software, please specify which software you need and provide a justification. "
            "Auto-approved software like VS Code can be installed same-day."
        )

    elif intent == Intent.HR_LEAVE_QUERY:
        if action_result:
            return (
                f"Here is your leave balance information: "
                f"Annual Leave: {action_result.get('annual_leave', 'N/A')} days, "
                f"Sick Leave: {action_result.get('sick_leave', 'N/A')} days, "
                f"Personal Leave: {action_result.get('personal_leave', 'N/A')} days."
            )
        return (
            "I can help you with leave-related queries. "
            "Please provide your employee ID to check your leave balance, "
            "or specify the leave dates you'd like to request."
        )

    else:
        return (
            "I'm here to help with IT and HR requests. "
            "I can assist with password resets, software requests, and leave queries. "
            "How can I help you today?"
        )


async def handle_password_reset(request: AgentRequest) -> dict:
    """Handle password reset workflow."""
    from integrations.rest_client import ITServiceClient

    if not request.employee_id or not request.email:
        return {
            "action": "info_needed",
            "message": "Please provide your employee ID and email address for password reset.",
        }

    try:
        client = ITServiceClient()
        result = await client.request_password_reset(
            employee_id=request.employee_id,
            email=request.email,
            reason="user_request",
        )
        return {
            "action": "submitted",
            "request_id": result.request_id,
            "status": result.status,
            "message": result.message,
            "estimated_time": result.estimated_time,
        }
    except Exception as e:
        return {
            "action": "error",
            "message": f"Unable to submit password reset request: {str(e)}",
        }


async def handle_software_request(request: AgentRequest, software_name: str) -> dict:
    """Handle software request workflow."""
    from integrations.rest_client import ITServiceClient

    if not request.employee_id:
        return {
            "action": "info_needed",
            "message": "Please provide your employee ID to request software.",
        }

    try:
        client = ITServiceClient()
        result = await client.request_software(
            employee_id=request.employee_id,
            software_name=software_name,
            justification="Requested via AI agent",
        )
        return {
            "action": "submitted",
            "request_id": result.request_id,
            "status": result.status,
            "approval_required": result.approval_required,
            "message": result.message,
        }
    except Exception as e:
        return {
            "action": "error",
            "message": f"Unable to submit software request: {str(e)}",
        }


async def handle_leave_query(request: AgentRequest) -> dict:
    """Handle leave query workflow."""
    from integrations.soap_client import HRSystemClient

    if not request.employee_id:
        return {
            "action": "info_needed",
            "message": "Please provide your employee ID to check your leave balance.",
        }

    try:
        client = HRSystemClient()
        result = await client.get_leave_balance(request.employee_id)
        return {
            "action": "retrieved",
            "annual_leave": result.annual_leave,
            "sick_leave": result.sick_leave,
            "personal_leave": result.personal_leave,
            "total_available": result.total_available,
        }
    except Exception as e:
        return {
            "action": "error",
            "message": f"Unable to retrieve leave balance: {str(e)}",
        }


async def process_request(request: AgentRequest) -> AgentResponse:
    """
    Main agent orchestration: classify intent, retrieve context, and route to workflows.
    """
    # Step 1: Classify intent
    classification: ClassificationResult = await classify_intent(request.query)

    # Step 2: Retrieve relevant context from knowledge base
    context = retrieve_relevant_context(request.query)

    # Step 3: Route to appropriate workflow based on intent
    action_result = None
    integration_called = None

    if classification.intent == Intent.PASSWORD_RESET:
        action_result = await handle_password_reset(request)
        integration_called = "IT Service REST API"

    elif classification.intent == Intent.SOFTWARE_REQUEST:
        # Extract software name from entities or query
        software_name = classification.extracted_entities.get(
            "software_name", request.query
        )
        action_result = await handle_software_request(request, software_name)
        integration_called = "IT Service REST API"

    elif classification.intent == Intent.HR_LEAVE_QUERY:
        action_result = await handle_leave_query(request)
        integration_called = "HR System SOAP API"

    # Step 4: Generate response
    response_text = await generate_response_with_llm(
        request.query, classification.intent, context, action_result
    )

    return AgentResponse(
        intent=classification.intent.value,
        confidence=classification.confidence,
        response=response_text,
        action_taken=action_result.get("action") if action_result else None,
        request_id=action_result.get("request_id") if action_result else None,
        context_used=bool(context),
        integration_called=integration_called,
    )
