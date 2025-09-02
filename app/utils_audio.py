import base64, audioop, wave, io
from typing import Tuple

SAMPLE_RATE = 8000
SAMPLE_WIDTH = 2  # 16-bit PCM interno

def mulaw_to_pcm16(bmulaw: bytes) -> bytes:
    return audioop.ulaw2lin(bmulaw, SAMPLE_WIDTH)

def pcm16_to_mulaw(bpcm: bytes) -> bytes:
    return audioop.lin2ulaw(bpcm, SAMPLE_WIDTH)

def wav_from_pcm16_mono(pcm16: bytes, sample_rate: int = SAMPLE_RATE) -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, 'wb') as wf:
        wf.setnchannels(1)
        wf.setsampwidth(SAMPLE_WIDTH)
        wf.setframerate(sample_rate)
        wf.writeframes(pcm16)
    return buf.getvalue()

def base64_ulaw(b: bytes) -> str:
    return base64.b64encode(b).decode('ascii')
