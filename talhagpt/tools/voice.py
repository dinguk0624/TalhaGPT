"""Optional text-to-speech integration."""
import os
import tempfile

from ..config import TTS_LANGUAGE, ENABLE_VOICE
from ..infrastructure.logging import get_logger

logger = get_logger(__name__)


def speak(text: str) -> str | None:
    """Metni Türkçe sese çevirip çalar."""
    if not ENABLE_VOICE or not text or not str(text).strip():
        return

    filename = None
    try:
        from gtts import gTTS
        import pygame
    except Exception:
        logger.exception("Text-to-speech dependencies are unavailable")
        return "[Ses Hatası]: Ses desteği kullanılamıyor."

    try:
        with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as tmp:
            filename = tmp.name

        tts = gTTS(text=str(text), lang=TTS_LANGUAGE, slow=False)
        tts.save(filename)

        if not pygame.mixer.get_init():
            pygame.mixer.init()

        pygame.mixer.music.load(filename)
        pygame.mixer.music.play()

        while pygame.mixer.music.get_busy():
            pygame.time.Clock().tick(10)

        if hasattr(pygame.mixer.music, "unload"):
            pygame.mixer.music.unload()
    except Exception:
        logger.exception("Text-to-speech playback failed")
        return "[Ses Hatası]: Seslendirme başarısız oldu."
    finally:
        if filename and os.path.exists(filename):
            try:
                os.remove(filename)
            except OSError:
                logger.warning("Failed to remove temporary speech file %s", filename)
