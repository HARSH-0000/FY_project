# IRIUM LLM Routing

With `LLM_PROVIDER=groq`, model assignment is explicit by task:

| Task | Primary model |
|---|---|
| Simple Agent user queries (`SIMPLE_QUERY`) | Groq `openai/gpt-oss-20b` |
| Routing/classification, standard QA, verification, summarization and other non-simple agent tasks | Groq `openai/gpt-oss-120b` |
| Complex research and synthesis | Groq `openai/gpt-oss-120b` |
| Uploaded document reasoning and document follow-ups | Google `DOCUMENT_LLM_MODEL` (default `gemini-3.6-flash`) |

The 20B model is reserved for the Simple Agent. Tasks that happen to use the generic `QA_STANDARD` type elsewhere are treated as non-simple and use 120B.

Document reasoning uses the Google provider even when the global provider is Groq. Its configured fallback is also Gemini (`DOCUMENT_LLM_FALLBACK_MODEL`, default `gemini-3.8-flash`); document content is not silently sent to Groq when Gemini is unavailable.

```env
LLM_PROVIDER=groq
GROQ_MODEL_STANDARD=openai/gpt-oss-20b
GROQ_MODEL_COMPLEX=openai/gpt-oss-120b
GROQ_MODEL_ALTERNATIVE=qwen/qwen3.8-27b
DOCUMENT_LLM_MODEL=gemini-3.6-flash
DOCUMENT_LLM_FALLBACK_MODEL=gemini-3.8-flash
```

Both `GROQ_API_KEY` and `GOOGLE_API_KEY` must be configured.
