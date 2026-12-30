# llm-gateway

LiteLLM + Ollama: the shared model gateway for this box. Used by `home-agent` (alfred) and `codegen-mcp`.

- LiteLLM: `http://localhost:4000` (OpenAI-compatible, needs `LITELLM_MASTER_KEY`)
- Ollama: `http://localhost:11434`

Both listen on loopback only.

## Run

```bash
cp .env.example .env   # fill in the keys
docker compose up -d
curl localhost:4000/health/liveliness
```

Two things come from `home-agent`'s compose project and must already exist:

- Network `home-agent_default`, so LiteLLM can reach Phoenix at `phoenix:4317`. On a fresh box, run `docker compose up -d` in `home-agent` first.
- Volume `home-agent_ollama_models`, which holds the pulled models. On a fresh box: `docker volume create home-agent_ollama_models`.

## Models

| Alias | Model | Notes |
|---|---|---|
| `local-default` | qwen3:14b | |
| `local-triage` | qwen3.5:9b | short classification, 768-token cap, 40s timeout |
| `local-codegen` | qwen3.5:9b | codegen and file questions, 65536-token context, 8192-token output cap, 300s timeout, 9.9 GB VRAM |
| `local-strong` | qwen3.5:35b-a3b | |
| `cloud-default` | claude-sonnet-4-6 | paid |
| `cloud-strong` | claude-opus-4-7 | paid |
| `gpt-codegen` | gpt-6.2-sol | paid |

`gemini-codegen` is commented out until there is a `GEMINI_API_KEY`.

`local-triage` and `local-codegen` use different context sizes, so Ollama reloads the model when switching between them.

## Add a model

1. For a local model: `docker exec alfred-ollama ollama pull <model>`.
2. Add an entry to `config/litellm.yaml`. New provider keys go in `.env` and `.env.example`.
3. `docker compose up -d --force-recreate litellm`

## Add a consumer

Point any OpenAI-compatible client at `http://localhost:4000/v1` with the master key and use an alias as the model name.

## License

MIT
