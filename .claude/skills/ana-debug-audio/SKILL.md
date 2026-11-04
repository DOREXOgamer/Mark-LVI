---
name: ana-debug-audio
description: Investiga problemas de microfone, eco, palavra de ativação ou fala cortada na ANA.
---

# ana-debug-audio

1. Microfone/saída: `core/audio_devices.py` (configure, resolve, measure_input).
2. Eco e interrupções: `core/echo.py` (EchoGuard) e o callback de `_listen_audio` em `main.py`.
3. Palavra de ativação: `core/wake_word.py`; push-to-talk: `core/hotkey.py`.
4. Taxas: entrada 16 kHz mono int16 (`SEND_SAMPLE_RATE`), saída `RECEIVE_SAMPLE_RATE`.
5. Nunca faça I/O de disco dentro do callback de áudio — use fila + thread (veja `core/meeting.py`).
