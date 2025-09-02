import os, json, asyncio
from fastapi import FastAPI, Request, WebSocket, WebSocketDisconnect
from fastapi.responses import PlainTextResponse
from starlette.websockets import WebSocketState
from .stt import STTSession
from .tts import synth_to_mulaw
from .llm import run_ollama_intent
from .orders import OrderService

from .utils_audio import base64_ulaw

PUBLIC_BASE_URL = os.getenv("PUBLIC_BASE_URL", "https://example.com")

app = FastAPI(title="Voice Restaurant")
orders = OrderService()

CALLS: dict[str, dict] = {}

@app.get("/healthz")
async def healthz():
    return {"status": "ok"}

@app.post("/twilio/voice")
async def twilio_voice_webhook(request: Request):
    params = await request.form()
    call_sid = params.get("CallSid") or params.get("CallSid", "unknown")
    from_number = params.get("From")
    CALLS[call_sid] = {"phone": from_number}

    stream_url = f"{PUBLIC_BASE_URL.replace('http', 'wss')}/ws/media?call={call_sid}"

    twiml = f"""
    <Response>
      <Say voice="Polly.Camila-Neural">Olá! Bem-vindo. Vou te ajudar com seu pedido.</Say>
      <Connect>
        <Stream url="{stream_url}" />
      </Connect>
    </Response>
    """.strip()
    return PlainTextResponse(twiml, media_type="application/xml")

@app.websocket("/ws/media")
async def ws_media(ws: WebSocket):
    await ws.accept()
    call_sid = ws.query_params.get("call") or "unknown"
    stt = STTSession()
    phone = CALLS.get(call_sid, {}).get("phone")
    order = orders.create_or_get_draft(phone=phone)

    async def send_tts(text: str):
        ulaw = synth_to_mulaw(text)
        frame_size = 160
        for i in range(0, len(ulaw), frame_size):
            chunk = ulaw[i:i+frame_size]
            if ws.application_state != WebSocketState.CONNECTED:
                break
            msg = {
                "event": "media",
                "streamSid": call_sid,
                "media": {"payload": base64_ulaw(chunk)}
            }
            await ws.send_text(json.dumps(msg))
            await asyncio.sleep(0.02)

    # greeting
    await send_tts("Olá! Pode fazer seu pedido quando quiser.")

    try:
        while True:
            raw = await ws.receive_text()
            data = json.loads(raw)
            event = data.get("event")

            if event == "media":
                payload_b64 = data.get("media", {}).get("payload")
                if not payload_b64:
                    continue
                import base64
                ulaw = base64.b64decode(payload_b64)
                should_flush = stt.accept_ulaw_chunk(ulaw)
                if should_flush:
                    text = stt.flush_and_transcribe()
                    if text:
                        with open("/app/menu.json", "r", encoding="utf-8") as f:
                            menu = json.load(f)
                        intent = await run_ollama_intent(text, menu)
                        reply = ""
                        if intent.items:
                            orders.add_items(order.id, [i.model_dump() for i in intent.items])
                            s = orders.summarize(order.id)
                            itens_txt = ", ".join(f"{it['qty']}x {it['name']}" for it in s["items"]) or "nenhum item"
                            reply = (
                                f"Ok, anotei: {itens_txt}. Subtotal {s['subtotal']:.2f}. "
                                f"Taxa de entrega {s['delivery_fee']:.2f}. Total {s['grand_total']:.2f}. "
                                "Quer confirmar ou adicionar algo mais?"
                            )
                        elif intent.intent == "confirmar":
                            orders.confirm(order.id)
                            s = orders.summarize(order.id)
                            reply = (
                                f"Pedido confirmado! Total {s['grand_total']:.2f}. "
                                "Pagamento na entrega. Previsão de 40 a 50 minutos."
                            )
                        elif intent.intent == "endereco" and intent.address:
                            orders.update_customer(order.id, address=intent.address)
                            reply = "Endereço atualizado. Deseja confirmar o pedido?"
                        elif intent.clarification_needed and intent.clarification_question:
                            reply = intent.clarification_question
                        else:
                            reply = "Certo. Pode repetir em poucas palavras o que deseja pedir?"
                        await send_tts(reply)

            elif event == "start":
                pass
            elif event == "stop":
                break
    except WebSocketDisconnect:
        pass
    finally:
        try:
            await ws.close()
        except Exception:
            pass
