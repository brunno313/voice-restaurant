import os
from TTS.api import TTS
import numpy as np
from pydub import AudioSegment
from .utils_audio import pcm16_to_mulaw, SAMPLE_RATE

_tts = None

def get_tts():
    global _tts
    if _tts is None:
        model = os.getenv("TTS_MODEL", "tts_models/pt/cv/vits")
        _tts = TTS(model)
    return _tts

def synth_to_mulaw(text: str) -> bytes:
    tts = get_tts()
    wav = tts.tts(text)
    wav = np.array(wav)  # float32 -1..1
    pcm16 = (wav * 32767).astype(np.int16).tobytes()
    seg = AudioSegment(pcm16, frame_rate=22050, sample_width=2, channels=1)
    seg8k = seg.set_frame_rate(SAMPLE_RATE).set_channels(1)
    pcm8k = seg8k.raw_data
    ulaw = pcm16_to_mulaw(pcm8k)
    return ulaw
