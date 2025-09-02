# Voice Restaurant — MVP (telefone com IA open-source)

Este repositório contém um MVP para um sistema telefônico de pedidos usando:
- FastAPI para webhooks e WebSocket Media Streams
- Twilio (Voice + Media Streams)
- Cloudflare Tunnel para expor localmente via HTTPS
- STT: faster-whisper (local)
- LLM: Ollama (local, open-source)
- TTS: Coqui TTS

## Requisitos
- Docker + Docker Compose
- Conta Twilio (número de voz)
- Conta e túnel Cloudflare (se usar Cloudflare Tunnel)
- Recursos: CPU decente; para modelos maiores, considere GPU

## Subir localmente
1. Preencha `.env`
2. Suba:
```bash
docker compose down -v
docker compose pull
docker compose up -d --build
