"""Provider STT/TTS bổ sung để chạy nhanh, chuẩn tiếng Việt không cần OpenAI API key.

- ``GoogleSpeechSTTService``: dùng ``SegmentedSTTService`` (VAD cắt đoạn nói) + Google Web Speech
  (``SpeechRecognition``) phiên âm tiếng Việt nhanh (~0.6-1.2s), không cần API key.
- ``GeminiSTTService``: dùng ``SegmentedSTTService`` gọi Gemini ``generateContent``.
- ``GTTSService``: dùng Google Translate TTS (``gTTS``, không cần API key) + PyAV giải mã MP3
  thành PCM theo đúng ``sample_rate`` của pipeline.
"""

from __future__ import annotations

import asyncio
import base64
import io
from collections.abc import AsyncGenerator, AsyncIterator

import av
import httpx
import speech_recognition as sr
from gtts import gTTS
from loguru import logger
from pipecat.frames.frames import ErrorFrame, Frame, TranscriptionFrame
from pipecat.services.settings import STTSettings, TTSSettings
from pipecat.services.stt_service import SegmentedSTTService
from pipecat.services.tts_service import TTSService
from pipecat.transcriptions.language import Language
from pipecat.utils.time import time_now_iso8601
from pipecat.utils.tracing.service_decorators import traced_stt, traced_tts

_GEMINI_STT_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
_SILENCE_MARKERS = {"", "[silence]", "[no speech]", "silence", "(silence)", "<silence>"}


def _decode_mp3_to_pcm(mp3_bytes: bytes, target_rate: int, speed: float = 1.0) -> bytes:
    """Giải mã MP3 từ gTTS sang 16-bit mono PCM; hỗ trợ chỉnh tốc độ ``speed`` không đổi cao độ."""
    if not mp3_bytes:
        return b""
    container = av.open(io.BytesIO(mp3_bytes), format="mp3")
    # Để giữ cao độ tự nhiên khi tăng/giảm tốc, dùng filter graph atempo kết hợp slow <= 0.75.
    resampler = av.AudioResampler(format="s16", layout="mono", rate=target_rate)
    graph = None
    if 0.75 < speed <= 1.5 and abs(speed - 1.0) >= 0.05:
        graph = av.filter.Graph()
        stream = container.streams.audio[0]
        src = graph.add_abuffer(
            format=stream.format.name,
            sample_rate=stream.sample_rate,
            layout=stream.layout.name,
            time_base=stream.time_base,
        )
        atempo = graph.add("atempo", f"{speed:.2f}")
        sink = graph.add("abuffersink")
        src.link_to(atempo)
        atempo.link_to(sink)
        graph.configure()

    pcm = bytearray()
    for frame in container.decode(audio=0):
        if graph is not None:
            graph.push(frame)
            while True:
                try:
                    filtered = graph.pull()
                except (av.error.BlockingIOError, av.error.EOFError):
                    break
                for rframe in resampler.resample(filtered):
                    pcm.extend(bytes(rframe.planes[0]))
        else:
            for rframe in resampler.resample(frame):
                pcm.extend(bytes(rframe.planes[0]))
    if graph is not None:
        graph.push(None)
        while True:
            try:
                filtered = graph.pull()
            except (av.error.BlockingIOError, av.error.EOFError):
                break
            for rframe in resampler.resample(filtered):
                pcm.extend(bytes(rframe.planes[0]))
    return bytes(pcm)


class GeminiSTTService(SegmentedSTTService):
    """Nhận dạng giọng nói từng đoạn qua Gemini multimodal API."""

    def __init__(
        self,
        *,
        api_key: str,
        model: str = "gemini-3.5-flash-lite",
        language: Language | str = Language.VI,
        prompt: str | None = None,
        **kwargs,
    ) -> None:
        super().__init__(
            settings=STTSettings(model=model, language=language),
            **kwargs,
        )
        self._api_key = api_key
        lang_label = "tiếng Việt" if str(language).startswith("vi") else str(language)
        self._prompt = prompt or (
            f"Chép lại nguyên văn câu nói {lang_label} trong đoạn audio này. "
            "Chỉ trả về phần văn bản người nói, không giải thích, không thêm dấu ngoặc kép; "
            "nếu chỉ có tiếng ồn hoặc im lặng thì trả về chuỗi rỗng."
        )
        self._client = httpx.AsyncClient(timeout=20.0)

    def can_generate_metrics(self) -> bool:
        return True

    async def cleanup(self) -> None:
        await super().cleanup()
        await self._client.aclose()

    @traced_stt
    async def _handle_transcription(
        self, transcript: str, is_final: bool, language: Language | str | None = None
    ) -> None:
        pass

    async def run_stt(self, audio: bytes) -> AsyncGenerator[Frame | None, None]:
        try:
            await self.start_processing_metrics()
            model = self._settings.model or "gemini-3.5-flash-lite"
            payload = {
                "contents": [
                    {
                        "role": "user",
                        "parts": [
                            {"text": self._prompt},
                            {
                                "inlineData": {
                                    "mimeType": "audio/wav",
                                    "data": base64.b64encode(audio).decode("ascii"),
                                }
                            },
                        ],
                    }
                ],
                "generationConfig": {"temperature": 0.0, "maxOutputTokens": 150},
            }
            resp = await self._client.post(
                _GEMINI_STT_URL.format(model=model),
                headers={"x-goog-api-key": self._api_key},
                json=payload,
            )
            resp.raise_for_status()
            data = resp.json()
            await self.stop_processing_metrics()

            candidates = data.get("candidates") or []
            parts = candidates[0].get("content", {}).get("parts", []) if candidates else []
            text = "".join(str(p.get("text", "")) for p in parts).strip().strip("\"'")
            if text.lower() in _SILENCE_MARKERS:
                text = ""

            if not text:
                logger.warning("GeminiSTT nhận đoạn rỗng hoặc im lặng")
                return

            await self._handle_transcription(text, True, self._settings.language)
            logger.debug(f"GeminiSTT: [{text}]")
            yield TranscriptionFrame(
                text=text,
                user_id=self._user_id,
                timestamp=time_now_iso8601(),
                language=self._settings.language,
            )
        except Exception as exc:
            logger.error(f"GeminiSTT lỗi: {exc}")
            yield ErrorFrame(error=f"GeminiSTT error: {exc}")


class GoogleSpeechSTTService(SegmentedSTTService):
    """Nhận dạng giọng nói tiếng Việt qua SpeechRecognition (Google Web Speech, ~0.7-1.2s)."""

    def __init__(
        self,
        *,
        language: Language | str = Language.VI,
        **kwargs,
    ) -> None:
        super().__init__(
            settings=STTSettings(model="google-web-speech", language=language),
            ttfs_p99_latency=1.5,
            **kwargs,
        )
        raw_lang = language.value if isinstance(language, Language) else str(language)
        self._lang_tag = "vi-VN" if raw_lang.lower().startswith("vi") else raw_lang
        self._recognizer = sr.Recognizer()

    def can_generate_metrics(self) -> bool:
        return True

    @traced_stt
    async def _handle_transcription(
        self, transcript: str, is_final: bool, language: Language | str | None = None
    ) -> None:
        pass

    def _recognize_sync(self, wav_bytes: bytes) -> str:
        with sr.AudioFile(io.BytesIO(wav_bytes)) as source:
            audio_data = self._recognizer.record(source)
        return self._recognizer.recognize_google(audio_data, language=self._lang_tag).strip()

    async def run_stt(self, audio: bytes) -> AsyncGenerator[Frame | None, None]:
        try:
            await self.start_processing_metrics()
            text = await asyncio.to_thread(self._recognize_sync, audio)
            await self.stop_processing_metrics()
        except sr.UnknownValueError:
            await self.stop_processing_metrics()
            logger.warning("GoogleSTT nhận đoạn rỗng hoặc không nghe rõ")
            return
        except Exception as exc:
            await self.stop_processing_metrics()
            logger.error(f"GoogleSTT lỗi: {exc}")
            yield ErrorFrame(error=f"GoogleSTT error: {exc}")
            return

        if not text:
            return
        await self._handle_transcription(text, True, self._settings.language)
        logger.debug(f"GoogleSTT: [{text}]")
        yield TranscriptionFrame(
            text=text,
            user_id=self._user_id,
            timestamp=time_now_iso8601(),
            language=self._settings.language,
        )


class GTTSService(TTSService):
    """Text-to-Speech miễn phí qua Google Translate TTS (gTTS) + giải mã MP3 bằng PyAV."""

    def __init__(
        self,
        *,
        language: Language | str = Language.VI,
        voice: str = "com.vn",
        speed: float = 1.0,
        sample_rate: int | None = None,
        **kwargs,
    ) -> None:
        super().__init__(
            push_start_frame=True,
            push_stop_frames=True,
            sample_rate=sample_rate,
            settings=TTSSettings(model="gtts", voice=voice, language=language),
            **kwargs,
        )
        raw_lang = language.value if isinstance(language, Language) else str(language)
        self._lang_code = raw_lang.split("-")[0].lower() or "vi"
        self._tld = voice if "." in str(voice) else "com.vn"
        self._speed = float(speed)

    def can_generate_metrics(self) -> bool:
        return True

    def _synth_sync(self, text: str, out_rate: int) -> bytes:
        buf = io.BytesIO()
        tts = gTTS(
            text=text,
            lang=self._lang_code,
            tld=self._tld,
            slow=(self._speed <= 0.75),
        )
        tts.write_to_fp(buf)
        return _decode_mp3_to_pcm(buf.getvalue(), target_rate=out_rate, speed=self._speed)

    @traced_tts
    async def run_tts(self, text: str, context_id: str) -> AsyncGenerator[Frame | None, None]:
        try:
            await self.start_ttfb_metrics()
            await self.start_tts_usage_metrics(text)
            out_rate = self.sample_rate or 24000
            pcm = await asyncio.to_thread(self._synth_sync, text, out_rate)
            if not pcm:
                await self.stop_ttfb_metrics()
                return

            async def chunks() -> AsyncIterator[bytes]:
                yield pcm

            async for frame in self._stream_audio_frames_from_iterator(
                chunks(),
                in_sample_rate=out_rate,
                context_id=context_id,
            ):
                await self.stop_ttfb_metrics()
                yield frame
        except Exception as exc:
            logger.error(f"GTTS lỗi: {exc}")
            yield ErrorFrame(error=f"GTTS error: {exc}")
        finally:
            await self.stop_ttfb_metrics()
