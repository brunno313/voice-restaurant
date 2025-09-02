import os
import webrtcvad
from faster_whisper import WhisperModel
from .utils_audio import mulaw_to_pcm16, SAMPLE_RATE

VAD_FRAME_MS = 20
SILENCE_MS_TO_FLUSH = 800

_model = None

def get_whisper():
    global _model
    if _model is None:
        size = os.getenv("WHISPER_MODEL_SIZE", "medium")
        _model = WhisperModel(size, device="cpu", compute_type="int8")
    return _model

class STTSession:
    def __init__(self, lang="pt"):
        self.vad = webrtcvad.Vad(2)
        self.lang = lang
        self.buffer = bytearray()
        self.ms_since_voice = 0
        self.in_voice = False

    def accept_ulaw_chunk(self, ulaw_bytes: bytes):
        pcm16 = mulaw_to_pcm16(ulaw_bytes)
        self.buffer.extend(pcm16)
        frame = pcm16
        is_speech = False
        # webrtcvad expects frames of length 10/20/30 ms; ensure slice
        frame_len = int(0.02 * SAMPLE_RATE) * 2
        if len(frame) >= frame_len:
            try:
                is_speech = self.vad.is_speech(frame[:frame_len], SAMPLE_RATE)
            except Exception:
                is_speech = True
        if is_speech:
            self.in_voice = True
            self.ms_since_voice = 0
        else:
            if self.in_voice:
                self.ms_since_voice += VAD_FRAME_MS
        if self.in_voice and self.ms_since_voice >= SILENCE_MS_TO_FLUSH:
            self.in_voice = False
            return True
        return False

    def flush_and_transcribe(self) -> str | None:
        if not self.buffer:
            return None
        model = get_whisper()
        # faster-whisper supports passing bytes; we provide raw pcm16 and sample rate
        segments, info = model.transcribe(bytes(self.buffer), language=self.lang)
        text = " ".join(seg.text for seg in segments).strip()
        self.buffer = bytearray()
        return text or None
