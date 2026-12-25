import io
import threading
import time
import warnings
import wave
from collections import deque

import numpy as np

SAMPLE_RATE = 48000
BUFFER_SECONDS = 12
SILENCE_RMS = 1e-4
BAND_COUNT = 32
FFT_SIZE = 4096


def rms(samples):
    return float(np.sqrt(np.mean(samples * samples)))


class Listener:
    """Records the default output device into a short rolling buffer."""

    def __init__(self):
        self.device = ""
        self.error = ""
        self._chunks = deque()
        self._lock = threading.Lock()
        self._active = threading.Event()
        self._band_edges = np.geomspace(50, 14000, BAND_COUNT + 1)
        threading.Thread(target=self._run, daemon=True).start()

    def set_active(self, active):
        if active:
            self._active.set()
        else:
            self._active.clear()

    def _run(self):
        # soundcard initialises COM on the thread that imports it
        import soundcard

        warnings.filterwarnings("ignore", category=soundcard.SoundcardRuntimeWarning)
        while True:
            self._active.wait()
            try:
                self._record(soundcard)
            except Exception as error:
                self.error = str(error) or type(error).__name__
                time.sleep(1.5)
            if not self._active.is_set():
                with self._lock:
                    self._chunks.clear()

    def _record(self, soundcard):
        speaker = soundcard.default_speaker()
        loopback = soundcard.get_microphone(speaker.id, include_loopback=True)
        self.device = speaker.name
        self.error = ""

        with loopback.recorder(samplerate=SAMPLE_RATE, blocksize=2048) as recorder:
            last_check = time.monotonic()
            while self._active.is_set():
                self._append(recorder.record(numframes=2400))
                if time.monotonic() - last_check > 2:
                    last_check = time.monotonic()
                    if soundcard.default_speaker().id != speaker.id:
                        return

    def _append(self, frames):
        now = time.monotonic()
        with self._lock:
            self._chunks.append((now, frames.mean(axis=1).astype(np.float32)))
            while self._chunks[0][0] < now - BUFFER_SECONDS:
                self._chunks.popleft()

    def _recent_chunks(self, seconds):
        cutoff = time.monotonic() - seconds
        with self._lock:
            return [samples for recorded_at, samples in self._chunks if recorded_at >= cutoff]

    def _recent(self, seconds):
        chunks = self._recent_chunks(seconds)
        return np.concatenate(chunks) if chunks else np.zeros(0, np.float32)

    def heard_seconds(self):
        """Length of the current stretch of sound, ignoring gaps under 1.5 seconds."""
        total = gap = 0.0
        for samples in reversed(self._recent_chunks(BUFFER_SECONDS)):
            length = len(samples) / SAMPLE_RATE
            if rms(samples) < SILENCE_RMS:
                gap += length
                if gap > 1.5:
                    break
            else:
                total += length + gap
                gap = 0.0
        return total

    def wav(self, seconds):
        samples = self._recent(seconds)
        peak = float(np.abs(samples).max()) if len(samples) else 0
        if peak > 0:
            samples = samples * (0.85 / peak)

        output = io.BytesIO()
        with wave.open(output, "wb") as file:
            file.setnchannels(1)
            file.setsampwidth(2)
            file.setframerate(SAMPLE_RATE)
            file.writeframes((samples * 32767).astype("<i2").tobytes())
        return output.getvalue()

    def levels(self):
        samples = self._recent(0.3)[-FFT_SIZE:]
        if len(samples) < FFT_SIZE or rms(samples) < SILENCE_RMS:
            return [0.0] * BAND_COUNT

        spectrum = np.abs(np.fft.rfft(samples * np.hanning(FFT_SIZE))) / (FFT_SIZE / 4)
        bins = np.searchsorted(np.fft.rfftfreq(FFT_SIZE, 1 / SAMPLE_RATE), self._band_edges)
        levels = []
        for start, end in zip(bins, bins[1:]):
            decibels = 20 * np.log10(spectrum[start:max(start + 1, end)].max() + 1e-9)
            levels.append(round(float(np.clip((decibels + 75) / 70, 0, 1)), 3))
        return levels
