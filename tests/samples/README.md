# Sample model replies

These are **not live recordings**: the course has no API keys, so no provider was called.
Each file follows the reply shape in that provider's public docs (links in `docs/PROVIDERS.md`).
`tests/test_brains.py` checks that `parse_reply()` reads every one.

| File | Shape it follows |
|---|---|
| `groq_tool_call.json` | OpenAI chat/completions reply with one tool call (Groq docs) |
| `openrouter_two_tool_calls.json` | Two tool calls in one reply; the agent uses the first |
| `gemini_tool_call.json` | A Gemini reply in OpenAI form. Its `content` is empty (null) when it calls a tool |
| `ollama_tool_call.json` | Ollama `/v1` reply with a tool call |
| `object_arguments.json` | Arguments sent as an object, not a JSON string (seen from some local servers) |
| `text_reply.json` | No tool call: the model is done and sends its report |
| `bad_arguments.json` | Tool arguments that aren't valid JSON |
