# IRIUM LLM Routing

## Production routing policy

With `LLM_PROVIDER=groq`, IRIUM uses this primary model assignment:

| Task | Primary provider | Primary model |
|---|---|---|
| Standard/simple user-facing QA (`QA_STANDARD`) | Groq | `openai/gpt-oss-20b` |
| Routing, lightweight orchestration, summarization and verification | Groq | `openai/gpt-oss-120b` |
| Complex research and synthesis | Groq | `openai/gpt-oss-120b` |
| Uploaded-document reasoning and document follow-ups | Google | `DOCUMENT_LLM_MODEL` (default `gemini-3.6-flash`) |

The document provider override is task-specific. It works even while the global provider is Groq. The document fallback is controlled by `DOCUMENT_LLM_FALLBACK_MODEL` and is also a Gemini model; document evidence is never silently sent to Groq when Gemini fails.

For non-document tasks, the existing Groq fallback chain remains active. The primary model is attempted first and fallbacks are used only when it is unavailable, rate-limited, or otherwise fails.

## Environment variables

```env
LLM_PROVIDER=groq
GROQ_MODEL_STANDARD=openai/gpt-oss-20b
GROQ_MODEL_COMPLEX=openai/gpt-oss-120b
GROQ_MODEL_ALTERNATIVE=qwen/qwen3.8-27b
DOCUMENT_LLM_MODEL=gemini-3.6-flash
DOCUMENT_LLM_FALLBACK_MODEL=gemini-3.8-flash
```

Both `GROQ_API_KEY` and `GOOGLE_API_KEY` must be configured. Groq is used for general research tasks and Gemini is used for document reasoning.

## Runtime verification

Check the effective settings inside the running container:

```bash
docker compose exec app python -c "
from app.core import settings
print('Global provider:', settings.LLM_PROVIDER)
print('Groq standard:', settings.GROQ_MODEL_STANDARD)
print('Groq complex:', settings.GROQ_MODEL_COMPLEX)
print('Groq alternative:', settings.GROQ_MODEL_ALTERNATIVE)
print('Document provider: google')
print('Document model:', settings.DOCUMENT_LLM_MODEL)
print('Document fallback:', settings.DOCUMENT_LLM_FALLBACK_MODEL)
"
```

Check which provider/model actually handled recent calls:

```bash
docker logs --since 1h irium_app 2>&1 | grep -E "Invoking |Streaming from "
```
