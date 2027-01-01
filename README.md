# llm-gateway

LiteLLM + Ollama: the shared model gateway for this box. Used by `home-agent` (alfred) and `codegen-mcp`.

- LiteLLM: `http://localhost:4000` (OpenAI-compatible, each app has its own key)
- Spend dashboard: `http://localhost:4000/ui` (sign in with `UI_USERNAME` and `UI_PASSWORD`)
- Ollama: `http://localhost:11434`

Both listen on loopback only.

## Run

```bash
cp .env.example .env   # fill in the keys
docker compose up -d
curl localhost:4000/health/liveliness
python3 setup_keys.py   # creates the monthly limit and prints one key per app
```

Two things come from `home-agent`'s compose project and must already exist:

- Network `home-agent_default`, so LiteLLM can reach Phoenix at `phoenix:4317`. On a fresh box, run `docker compose up -d` in `home-agent` first.
- Volume `home-agent_ollama_models`, which holds the pulled models. On a fresh box: `docker volume create home-agent_ollama_models`.

## Models

| Alias | Model | Notes |
|---|---|---|
| `local-default` | qwen3.5:35b-a3b | everything in Alfred except the two below. 21 GB VRAM, so Ollama unloads other models to run it |
| `local-triage` | qwen3.5:35b-a3b | sorting digest articles, 768-token cap, 40s timeout |
| `local-codegen` | qwen3.5:9b | codegen and file questions, 65536-token context, 8192-token output cap, 300s timeout, 9.9 GB VRAM |
| `local-strong` | qwen3.5:35b-a3b | agents that pick their own tools. Needs the `ollama_chat/` prefix |
| `cloud-default` | claude-sonnet-4-6 | paid |
| `cloud-strong` | claude-opus-4-7 | paid |
| `gpt-codegen` | gpt-6.2-sol | paid |
| `cloud-backup` | gpt-6.2-sol | paid, used when `cloud-default` or `cloud-strong` fails |

`gemini-codegen` is commented out until there is a `GEMINI_API_KEY`.

`local-codegen` uses a different model, so Ollama reloads when switching between it and the Alfred aliases (5 to 7 seconds).

## Spend

Every app shares one limit, $20 a month unless changed. Past it, paid models return `budget_exceeded` until the first of the next month (UTC). Local models keep working.

- Change it: `python3 setup_keys.py --limit 30`
- The master key skips the limit, so apps must use their own keys.
- Calls already running when the limit is reached still finish, so the total can end slightly over.
- Spend, keys and the limit live in the `litellm_db` volume. Prompts and replies are not stored.
- Local models never fall back to paid ones. `tests/` checks this.

## Add a model

1. For a local model: `docker exec alfred-ollama ollama pull <model>`.
2. Add an entry to `config/litellm.yaml`. New provider keys go in `.env` and `.env.example`.
3. `docker compose up -d --force-recreate litellm`

## Add a consumer

Point any OpenAI-compatible client at `http://localhost:4000/v1` and use an alias as the model name. Add the app to `APPS` in `setup_keys.py` and run it to get a key.

## License

MIT
