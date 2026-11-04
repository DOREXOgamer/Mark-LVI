---
name: ana-providers
description: Configura ou depura motores alternativos da ANA (LLM local, STT, TTS) em providers/.
---

# ana-providers

1. LLM compatível com OpenAI: `providers/llm_openai.py` (PRESETS e CATALOG). Endereços locais com 127.0.0.1, não localhost.
2. Motor de pipeline: `providers/engine_pipeline.py` — só áudio, sem vídeo (screen_live é bloqueado).
3. Registro e validação: `providers/registry.py`, `providers/schema.py`.
4. Rode `python providers/_tests.py` após mudanças.
