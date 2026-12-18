import os
from datetime import datetime

from ..config import OLLAMA_HOST, VISION_MODEL
from ..infrastructure.logging import get_logger
from ..infrastructure.paths import resolve_project_path

IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp", ".gif"}
logger = get_logger(__name__)


def capture_screen(analyze: bool = False, question: str = "") -> str:
    """Capture a screenshot and optionally describe it with the vision model.

    pyautogui is imported lazily so the module can be imported on headless
    CI runners (no DISPLAY) without raising KeyError.
    """
    if isinstance(analyze, str):
        analyze = analyze.strip().lower() in {"true", "1", "yes"}
    else:
        analyze = bool(analyze)
    try:
        import pyautogui  # lazy: requires a display only when actually called
    except Exception:
        logger.exception("Screen capture dependency is unavailable")
        return "[Ekran Görüntüsü Hatası]: Ekran yakalama desteği kullanılamıyor."

    try:
        os.makedirs("screenshots", exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"screenshot_{timestamp}.png"
        save_path = os.path.join("screenshots", filename)

        screenshot = pyautogui.screenshot()
        screenshot.save(save_path)

        abs_path = os.path.abspath(save_path)
        result = (
            f"[Ekran Görüntüsü]: Başarıyla alındı ve kaydedildi.\n"
            f"Dosya yolu: {abs_path}"
        )
        if analyze:
            description = analyze_image(
                abs_path,
                question or "Describe what is visible on this screenshot.",
            )
            result += f"\n\n[Görüntü Analizi]:\n{description}"
        return result
    except Exception:
        logger.exception("Failed to capture screen")
        return "[Ekran Görüntüsü Hatası]: Ekran görüntüsü alınamadı."


def analyze_image(file_path: str, question: str = "Describe this image.") -> str:
    """Send a project-local image to the configured Ollama vision model."""
    path, err = resolve_project_path(file_path)
    if err or path is None:
        return f"[Görüntü Hatası]: {err or 'Dosya yolu çözümlenemedi.'}"
    if not path.is_file():
        return f"[Görüntü Hatası]: Dosya bulunamadı → {path}"
    if path.suffix.lower() not in IMAGE_EXTENSIONS:
        return (
            f"[Görüntü Hatası]: '{path.suffix}' desteklenmiyor. "
            f"Kullanılabilir: {', '.join(sorted(IMAGE_EXTENSIONS))}"
        )

    model = (VISION_MODEL or "").strip()
    if not model:
        return (
            "[Görüntü Hatası]: VISION_MODEL ayarlı değil. "
            "Örnek: ollama pull llava  ve  VISION_MODEL=llava"
        )

    prompt = (question or "").strip() or "Describe this image."
    try:
        import ollama

        client = ollama.Client(host=OLLAMA_HOST)
        response = client.chat(
            model=model,
            messages=[
                {
                    "role": "user",
                    "content": prompt,
                    "images": [str(path)],
                }
            ],
        )
        content = getattr(getattr(response, "message", None), "content", None)
        if not content and isinstance(response, dict):
            content = (response.get("message") or {}).get("content")
        if not content:
            return "[Görüntü Hatası]: Vision model boş cevap döndü."
        return str(content).strip()
    except Exception:
        logger.exception("Image analysis failed for %s", path)
        return "[Görüntü Hatası]: Görüntü analizi başarısız oldu."
