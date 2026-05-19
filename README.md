This project was built entirely using vibe coding.


# ML2ME Masking

Local privacy gateway for LLM applications. The service receives a user prompt, detects personal or sensitive data, replaces it with stable placeholders, sends only the sanitized prompt to an LLM, and can restore placeholders in the final response inside the same local session.

The project is designed for local-first deployments with LM Studio, Ollama, or a mock LLM for tests and demos.

## What It Does

- Provides a FastAPI backend with `/health`, `/sanitize`, `/chat`, and `/restore`.
- Detects common sensitive entities with regular expressions:
  - email addresses
  - phone numbers
  - bank card numbers
  - IP addresses
  - Russian passport numbers
  - INN
  - SNILS
  - dates of birth
- Detects person names with local dictionaries.
- Replaces detected values with HMAC-based placeholders such as `<EMAIL_8b565ff1>`.
- Stores the placeholder mapping locally in memory with a TTL.
- Sends only sanitized text to the target LLM.
- Restores placeholders in model responses when the mapping exists.
- Writes safe JSONL training logs without raw PII or mapping data.
- Includes a final privacy check after masking.

## Architecture

```text
User prompt
  -> Preprocessor
  -> Regex detector + Dictionary detector
  -> Rule engine
  -> Masking engine
  -> Final privacy classifier
  -> Target LLM client
  -> Restore engine
  -> User response
```

The original prompt and placeholder mapping stay inside the local backend. The LLM receives only `sanitized_prompt`.

## Requirements

For Docker-based setup:

- Docker Desktop
- Docker Compose

For local Python setup:

- Python 3.11+
- pip

Optional LLM runtime:

- LM Studio with OpenAI-compatible local server
- Ollama with OpenAI-compatible endpoint

## Quick Start With Docker

Clone the repository and open the project directory:

```powershell
git clone <repository-url>
cd ML2ME_masking
```

Create a local environment file:

```powershell
Copy-Item .env.example .env
```

Start the backend:

```powershell
docker compose up --build app
```

Open the API documentation:

```text
http://localhost:8000/docs
```

Health check:

```powershell
Invoke-WebRequest -UseBasicParsing http://localhost:8000/health
```

Expected response:

```json
{"status":"ok","version":"0.1.0"}
```

## Run With Mock LLM

Use this mode when you want to test the masking pipeline without installing a local model.

In `.env`:

```env
TARGET_LLM_PROVIDER=mock
```

Restart the backend:

```powershell
docker compose down
docker compose up --build app
```

## Run With LM Studio

1. Install LM Studio from `https://lmstudio.ai`.
2. Download an instruct model, for example:

```text
Qwen2.5-7B-Instruct-GGUF
Qwen2.5-14B-Instruct-GGUF
```

3. Open the Developer or Local Server tab in LM Studio.
4. Select the downloaded model.
5. Start the OpenAI-compatible local server.
6. Check that the server is available:

```powershell
Invoke-WebRequest -UseBasicParsing http://localhost:1234/v1/models
```

7. Copy the model id from the response and configure `.env`.

When the backend runs in Docker on Windows, use `host.docker.internal` instead of `localhost`:

```env
TARGET_LLM_PROVIDER=lmstudio
TARGET_LLM_BASE_URL=http://host.docker.internal:1234/v1
TARGET_LLM_API_KEY=lm-studio
TARGET_LLM_MODEL=your-local-model-id
TARGET_LLM_TIMEOUT_SECONDS=120
TARGET_LLM_SYSTEM_PROMPT=You are running locally. The user data has already been replaced with safe placeholders. Treat placeholders such as <PERSON_...>, <PHONE_...>, <EMAIL_...>, and <BANK_CARD_...> as non-sensitive tokens and answer the useful user request.
```

Restart the backend after changing `.env`:

```powershell
docker compose down
docker compose up --build app
```

## Run With Ollama

Start Ollama with Docker Compose:

```powershell
docker compose --profile ollama up --build
```

Pull a model in Ollama, for example:

```powershell
ollama pull qwen2.5:1.5b
```

Configure `.env`:

```env
TARGET_LLM_PROVIDER=ollama
TARGET_LLM_BASE_URL=http://ollama:11434/v1
TARGET_LLM_MODEL=qwen2.5:1.5b
TARGET_LLM_API_KEY=local
```

## API Examples

### Sanitize

Request:

```powershell
Invoke-RestMethod -Method Post http://localhost:8000/sanitize `
  -ContentType "application/json" `
  -Body '{"session_id":"demo","text":"Write a short message to John Smith at user@example.test"}'
```

Example response fields:

```json
{
  "status": "masked",
  "sanitized_text": "Write a short message to <PERSON_...> at <EMAIL_...>",
  "masked_entities": [
    {
      "type": "PERSON",
      "placeholder": "<PERSON_...>",
      "source": "dictionary_full_name",
      "confidence": 0.85
    },
    {
      "type": "EMAIL",
      "placeholder": "<EMAIL_...>",
      "source": "regex",
      "confidence": 1.0
    }
  ]
}
```

### Chat

Request:

```powershell
Invoke-RestMethod -Method Post http://localhost:8000/chat `
  -ContentType "application/json" `
  -Body '{"session_id":"demo-chat","text":"Write a short email to Jane Doe at user@example.test","target_model":null}'
```

The backend sanitizes the prompt, sends the sanitized version to the configured LLM, and returns the restored response.

### Restore

Use `/restore` only with placeholders produced earlier in the same `session_id`.

```powershell
Invoke-RestMethod -Method Post http://localhost:8000/restore `
  -ContentType "application/json" `
  -Body '{"session_id":"demo-chat","text":"Recipient: <EMAIL_...>"}'
```

## Local Python Setup

Create and activate a virtual environment:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Install dependencies:

```powershell
pip install -r requirements.txt
```

Run the backend:

```powershell
$env:TARGET_LLM_PROVIDER="mock"
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

## Tests

Run tests without a real LLM:

```powershell
$env:TARGET_LLM_PROVIDER="mock"
$env:LOG_DIR="logs"
pytest
```

Or:

```powershell
$env:TARGET_LLM_PROVIDER="mock"
$env:LOG_DIR="logs"
python -m pytest
```

## Configuration

Main environment variables:

```env
APP_ENV=local
APP_PORT=8000

HMAC_SECRET=change-me-local-secret
SESSION_TTL_SECONDS=3600
MAX_PROMPT_CHARS=8000

TARGET_LLM_PROVIDER=mock
TARGET_LLM_BASE_URL=http://host.docker.internal:1234/v1
TARGET_LLM_API_KEY=local
TARGET_LLM_MODEL=local-model
TARGET_LLM_TIMEOUT_SECONDS=60
TARGET_LLM_SYSTEM_PROMPT=

ENABLE_TRAINING_LOGS=true
LOG_DIR=/app/logs
```

For production or shared environments, change `HMAC_SECRET` to a strong secret and do not commit `.env`.

## Security Notes

- The original prompt is not sent to the target LLM.
- The target LLM receives only sanitized text.
- Placeholder mappings are stored locally in memory and expire by TTL.
- Placeholder mappings are lost after backend restart.
- Logs are designed to avoid raw PII and mapping values.
- `.env`, logs, model files, caches, and virtual environments are excluded from Git.

## MVP Limitations

- The project currently processes text only.
- Address detection is best-effort.
- Dictionary-based name detection depends on local dictionaries.
- The final classifier can use a CatBoost model, but the MVP also includes fallback safety checks.
- The in-memory mapping store is not shared across multiple backend replicas.
