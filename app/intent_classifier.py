"""Intent classification using LLM."""

import json
import re
from enum import Enum
from typing import Optional

from pydantic import BaseModel

from app.config import settings


class Intent(str, Enum):
    """Supported intent types."""

    PASSWORD_RESET = "password_reset"
    SOFTWARE_REQUEST = "software_request"
    HR_LEAVE_QUERY = "hr_leave_query"
    GENERAL_HELP = "general_help"


class ClassificationResult(BaseModel):
    """Result of intent classification."""

    intent: Intent
    confidence: float
    extracted_entities: dict = {}
    reasoning: str = ""


# Keyword-based fallback patterns
INTENT_PATTERNS = {
    Intent.PASSWORD_RESET: [
        "password",
        "reset",
        "forgot",
        "login",
        "access",
        "locked",
        "credentials",
        "sign in",
        "cant log",
        "cannot log",
    ],
    Intent.SOFTWARE_REQUEST: [
        "software",
        "install",
        "application",
        "app",
        "license",
        "download",
        "tool",
        "program",
        "ide",
        "vscode",
        "jetbrains",
    ],
    Intent.HR_LEAVE_QUERY: [
        "leave",
        "vacation",
        "pto",
        "time off",
        "sick",
        "holiday",
        "absence",
        "days off",
        "annual leave",
        "parental",
    ],
}


def classify_with_keywords(query: str) -> ClassificationResult:
    """Fallback keyword-based classification."""
    query_lower = query.lower()
    scores = {}

    for intent, keywords in INTENT_PATTERNS.items():
        score = sum(1 for kw in keywords if kw in query_lower)
        scores[intent] = score

    if max(scores.values()) > 0:
        best_intent = max(scores, key=lambda k: scores[k])
        confidence = min(scores[best_intent] / 3, 1.0)
        return ClassificationResult(
            intent=best_intent,
            confidence=confidence,
            reasoning="Keyword-based classification",
        )

    return ClassificationResult(
        intent=Intent.GENERAL_HELP,
        confidence=0.5,
        reasoning="No specific intent detected, defaulting to general help",
    )


async def classify_with_openai(query: str) -> ClassificationResult:
    """Classify intent using OpenAI API."""
    from openai import OpenAI

    client = OpenAI(api_key=settings.openai_api_key)

    system_prompt = """You are an intent classifier for an enterprise IT/HR helpdesk.
Classify the user query into ONE of these intents:
- password_reset: Password issues, login problems, credential resets
- software_request: Requesting software installation or licenses
- hr_leave_query: Questions about leave, PTO, vacation, time off
- general_help: Anything else

Respond with JSON only:
{"intent": "intent_name", "confidence": 0.0-1.0, "entities": {}, "reasoning": "brief explanation"}"""

    response = client.chat.completions.create(
        model="gpt-3.5-turbo",
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": query},
        ],
        temperature=0,
        max_tokens=200,
    )

    content = response.choices[0].message.content or "{}"
    # Extract JSON from response
    json_match = re.search(r"\{.*\}", content, re.DOTALL)
    if json_match:
        data = json.loads(json_match.group())
        return ClassificationResult(
            intent=Intent(data.get("intent", "general_help")),
            confidence=float(data.get("confidence", 0.8)),
            extracted_entities=data.get("entities", {}),
            reasoning=data.get("reasoning", ""),
        )

    return classify_with_keywords(query)


async def classify_with_anthropic(query: str) -> ClassificationResult:
    """Classify intent using Anthropic API."""
    import anthropic

    client = anthropic.Anthropic(api_key=settings.anthropic_api_key)

    system_prompt = """You are an intent classifier for an enterprise IT/HR helpdesk.
Classify the user query into ONE of these intents:
- password_reset: Password issues, login problems, credential resets
- software_request: Requesting software installation or licenses
- hr_leave_query: Questions about leave, PTO, vacation, time off
- general_help: Anything else

Respond with JSON only:
{"intent": "intent_name", "confidence": 0.0-1.0, "entities": {}, "reasoning": "brief explanation"}"""

    message = client.messages.create(
        model="claude-3-haiku-20240307",
        max_tokens=200,
        system=system_prompt,
        messages=[{"role": "user", "content": query}],
    )

    content = message.content[0].text if message.content else "{}"
    # Extract JSON from response
    json_match = re.search(r"\{.*\}", content, re.DOTALL)
    if json_match:
        data = json.loads(json_match.group())
        return ClassificationResult(
            intent=Intent(data.get("intent", "general_help")),
            confidence=float(data.get("confidence", 0.8)),
            extracted_entities=data.get("entities", {}),
            reasoning=data.get("reasoning", ""),
        )

    return classify_with_keywords(query)


async def classify_intent(query: str) -> ClassificationResult:
    """
    Classify the intent of a user query.

    Uses LLM if API key is available, falls back to keyword matching.
    """
    try:
        if settings.llm_provider == "anthropic" and settings.anthropic_api_key:
            return await classify_with_anthropic(query)
        elif settings.openai_api_key:
            return await classify_with_openai(query)
        else:
            return classify_with_keywords(query)
    except Exception as e:
        # Fallback to keyword-based if LLM fails
        result = classify_with_keywords(query)
        result.reasoning = f"LLM failed ({e}), used keyword fallback"
        return result
