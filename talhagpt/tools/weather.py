"""Weather information tool."""

import urllib.request
import urllib.parse
import json
import logging

logger = logging.getLogger(__name__)


def get_weather(city: str = "Ankara") -> str:
    """wttr.in servisinden hava durumunu alır ve temiz metin döndürür."""

    if not isinstance(city, str) or not city.strip():
        return "[Hava Durumu Hatası]: Şehir adı boş olamaz."

    city = city.strip()

    try:
        url = f"https://wttr.in/{urllib.parse.quote(city)}?format=j1&lang=tr"

        req = urllib.request.Request(
            url,
            headers={
                "User-Agent": "TalhaGPT/1.0"
            }
        )

        with urllib.request.urlopen(req, timeout=10) as response:
            data = json.loads(
                response.read().decode("utf-8")
            )

        current = data["current_condition"][0]

        temp = current.get("temp_C", "?")
        feels = current.get("FeelsLikeC", "?")
        humidity = current.get("humidity", "?")

        weather_desc = current.get(
            "lang_tr",
            current.get(
                "weatherDesc",
                [{"value": "Bilinmiyor"}]
            )
        )

        if isinstance(weather_desc, list):
            description = weather_desc[0].get(
                "value",
                "Bilinmiyor"
            )
        else:
            description = str(weather_desc)

        return (
            f"[Hava Durumu]\n"
            f"Şehir: {city}\n"
            f"Sıcaklık: {temp}°C\n"
            f"Hissedilen: {feels}°C\n"
            f"Durum: {description}\n"
            f"Nem: %{humidity}"
        )

    except Exception:
        logger.exception("Weather request failed for city %s", city)
        return "[Hava Durumu Hatası]: Hava durumu alınamadı."