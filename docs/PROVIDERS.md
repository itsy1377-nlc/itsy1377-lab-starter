# Picking a brain for your agent (Week 6 on)

**The course gives you no AI model and no API key.** You pick your own: a free online service,
a model on your own computer, or a paid one you already have. Your pick needs **no code change**.
You only fill in three settings in `.env` (or as Codespaces secrets):

```
LLM_BASE_URL=...   the service's address (from the table below)
LLM_API_KEY=...    your key (leave empty for Ollama)
LLM_MODEL=...      the model name, spelled exactly as the service lists it
```

Pick a model that supports **tool calling** (some services call it "function calling").
Without it, the agent can't use its tools. Check each service's age rules and free limits
in the course's free tools list before you sign up. Then run `python run_agent.py --check`
to see your settings with the key hidden.

## The four services we checked (2026-12-12)

| Service | `LLM_BASE_URL` | Key | Tool calling | Things to know |
|---|---|---|---|---|
| **Groq** | `https://api.groq.com/openai/v1` | Yes (`Authorization: Bearer`) | Yes | Sending `logprobs`, `logit_bias`, `top_logprobs` or `messages[].name` gives a 400 error; `n` must be 1. Our agent sends none of these. Some models can't make several tool calls at once (fine: we use one per step). |
| **OpenRouter** | `https://openrouter.ai/api/v1` | Yes (`Authorization: Bearer`) | Yes, on models that support it | Only some models support tools. Find them with the model filter (link below). The `tools` list must be sent on every request; our agent does that. The `HTTP-Referer` and `X-OpenRouter-Title` headers are optional, and we leave them out. |
| **Google Gemini** (OpenAI compatibility) | `https://generativelanguage.googleapis.com/v1beta/openai/` | Yes (`Authorization: Bearer`) | Yes | Google calls this layer **beta**. Keep the `/openai/` at the end of the address. |
| **Ollama** (your own computer) | `http://localhost:11434/v1` | No: leave `LLM_API_KEY` empty | Yes | Runs on your own computer, so there's no account and no limit. `tool_choice` isn't supported, and our agent doesn't send it. Use a small model that can call tools (the course plan suggests `qwen3:4b`). **Not practical in a 2-core Codespace.** |

## No model works for you? A fake one for testing (Lab 6)

`weeks/week6/fake_model.py` is a **fake model** on your own computer (127.0.0.1), for testing only.
It isn't an AI: it picks tools by fixed rules. It answers in the same format as the services above,
so your agent's whole real path runs with no account, no internet and no cost. Its settings:
`LLM_BASE_URL=http://127.0.0.1:8765/v1`, any made-up `LLM_API_KEY` (never a real key) and
`LLM_MODEL=fake-model`. It's a last resort. A run with it isn't a real model's run.
`weeks/week6/README.md` shows how to use it, for Lab 6 and for your capstone demo.

## What our agent sends (so you can check any other service)

`ckagent/brains.py` sends one `POST {LLM_BASE_URL}/chat/completions` with only three fields:
`model`, `messages` and `tools`. It adds `Authorization: Bearer <key>` only when `LLM_API_KEY`
is set. It waits up to 60 seconds. It reads `choices[0].message.tool_calls` and uses the **first**
tool call. It expects `function.arguments` to be a JSON string, the standard shape, and it also
accepts an object. When there are no tool calls, the text in `content` is the final report.

Other services may say they are "OpenAI-compatible" and support tool calling. They should work the same way.

## What we didn't check

- **No live calls.** The course has no keys, so we checked the docs, not real answers. The test replies in
  `tests/samples/` follow the docs' shapes. They're not recordings.
- We send `"content": null` on the assistant message that holds a tool call. The OpenAI format allows
  this. We didn't test each service with it. If a service rejects it, change `None` to `""` in
  `ckagent/loop.py`, in `remember()`.
- Free limits and model lists change often. Check them again each term.

## Sources

- Groq OpenAI compatibility: https://console.groq.com/docs/openai
- Groq tool use: https://console.groq.com/docs/tool-use
- OpenRouter quickstart (base URL, headers): https://openrouter.ai/docs/quickstart
- OpenRouter tool calling: https://openrouter.ai/docs/guides/features/tool-calling
- OpenRouter models that support tools: https://openrouter.ai/models?supported_parameters=tools
- Gemini OpenAI compatibility: https://ai.google.dev/gemini-api/docs/openai (now redirects to https://aistudio.google.com/docs/openai)
- Ollama OpenAI compatibility: https://docs.ollama.com/api/openai-compatibility
- Ollama tool calling: https://docs.ollama.com/capabilities/tool-calling
