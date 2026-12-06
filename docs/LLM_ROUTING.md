# IRIUM LLM Routing

## Production routing policy

When `LLM_PROVIDER=groq`:

| Task | Primary provider | Primary model |
|---|---|---|
| Standard/simple QA (`QA_STANDARD`) | Groq | `openai/gpt-oss-20b` |
| Routing, lightweight, summarization, verification | Groq | `openai/gpt-oss-120b` |
| Complex research and synthesis | Groq | `openai/gpt-oss-120b` |
| Uploaded document reasoning and follow-ups | Google | `DOCUMENT_LLM_MODEL` (default `gemini-3.6-flash`) |

Document reasoning selects Google Gemini independently of the global Groq provider. Its fallback chain is restricted to Google Gemini model variants, so document content is not silently sent to a Groq model.

For non-document tasks, the existing Groq fallback behavior remains enabled. The configured primary model is attempted first; fallback models are attempted only when the primary model fails or is in cooldown.

## Environment variables

```env
LLM_PROVIDER=groq
LLM_MODEL=gemini-3.6-flash
DOCUMENT_LLM_MODEL=gemini-3.6-flash
GROQ_MODEL_STANDARD=openai/gpt-oss-20b
GROQ_MODEL_COMPLEX=openai/gpt-oss-120b
GROQ_MODEL_ALTERNATIVE=qwen/qwen3.8-27b
```

Both `GROQ_API_KEY` and `GOOGLE_API_KEY` must be configured because IRIUM uses Groq for research tasks and Gemini for document reasoning.

## Runtime verification

```bash
docker compose exec app python -c "
from app.core import settings
print('Global provider:', settings.LLM_PROVIDER)
print('Standard model:', settings.GROQ_MODEL_STANDARD)
print('Complex model:', settings.GROQ_MODEL_COMPLEX)
print('Alternative model:', settings.GROQ_MODEL_ALTERNATIVE)
print('Document provider: google')
print('Document model:', settings.DOCUMENT_LLM_MODEL)
"
```

Check actual inference calls:

```bash
docker logs --since 1h irium_app 2>&1 | grep -E "Invoking |Streaming from "
```
