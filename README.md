# Enterprise AI Agent with Multi-System API Integration

A conversational AI agent that handles IT/HR employee requests, classifies intent, and routes to automated workflows via REST and SOAP integrations.

## Features

- **Intent Classification**: Uses LLM (OpenAI/Anthropic) or keyword fallback to classify requests
- **RAG**: Simple retrieval over local knowledge base files
- **REST Integration**: JSON-based IT service API with OAuth2 authentication
- **SOAP Integration**: XML-based HR system API
- **JWT Authentication**: Protected endpoints with OAuth2 client credentials flow
- **Docker Support**: Containerized deployment with docker-compose

## Project Structure

```
enterprise-ai-agent/
├── app/
│   ├── main.py           # FastAPI application
│   ├── config.py         # Configuration management
│   ├── auth.py           # JWT/OAuth2 authentication
│   ├── agent.py          # Main agent orchestration
│   ├── intent_classifier.py  # Intent classification
│   └── rag.py            # Knowledge base retrieval
├── integrations/
│   ├── rest_client.py    # IT Service REST client (JSON)
│   ├── soap_client.py    # HR System SOAP client (XML)
│   └── mock_servers.py   # Mock integration servers
├── knowledge_base/
│   ├── it_policies.txt   # IT policy documents
│   ├── hr_policies.txt   # HR policy documents
│   └── software_catalog.txt  # Software catalog
├── tests/
│   ├── test_intent.py    # Intent classification tests
│   ├── test_integrations.py  # Integration client tests
│   ├── test_rag.py       # RAG tests
│   └── test_api.py       # API endpoint tests
├── .github/workflows/
│   └── ci.yml            # GitHub Actions CI
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── postman_collection.json
└── README.md
```

## Quick Start

### 1. Clone and Setup

```bash
cd enterprise-ai-agent
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Configure Environment

```bash
cp .env.example .env
# Edit .env with your API keys
```

### 3. Run Locally

Start the mock integration servers:
```bash
# Terminal 1: IT Service (REST)
python integrations/mock_servers.py it

# Terminal 2: HR Service (SOAP)
python integrations/mock_servers.py hr
```

Start the main agent:
```bash
# Terminal 3: Main Agent
uvicorn app.main:app --reload
```

### 4. Run with Docker

```bash
docker-compose up --build
```

## API Usage

### Get Access Token

```bash
curl -X POST http://localhost:8000/oauth/token \
  -d "grant_type=client_credentials" \
  -d "client_id=enterprise-agent-client" \
  -d "client_secret=client-secret-12345"
```

### Query the Agent

```bash
curl -X POST http://localhost:8000/api/v1/agent \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "I forgot my password",
    "employee_id": "EMP001",
    "email": "john@company.com"
  }'
```

### Classify Intent

```bash
curl -X POST http://localhost:8000/api/v1/classify \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{"query": "How much vacation time do I have?"}'
```

## Supported Intents

| Intent | Description | Integration |
|--------|-------------|-------------|
| `password_reset` | Password and login issues | REST (IT Service) |
| `software_request` | Software installation requests | REST (IT Service) |
| `hr_leave_query` | Leave balance and time-off queries | SOAP (HR System) |
| `general_help` | General IT/HR help | Knowledge Base |

## Running Tests

```bash
pytest tests/ -v
```

## Linting

```bash
ruff check app/ integrations/ tests/
```

## Tech Stack

- **Python 3.11+** with **FastAPI**
- **OpenAI** / **Anthropic** SDKs for LLM
- **python-jose** for JWT
- **httpx** for async HTTP
- **lxml** / **zeep** for XML/SOAP
- **pytest** for testing
- **Docker** for containerization
- **GitHub Actions** for CI/CD
