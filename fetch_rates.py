import json
import logging
import os
import time
from pathlib import Path

import requests

BASE_DIR = Path(__file__).resolve().parent
RATES_FILE = BASE_DIR / "exchange_rates.json"

API_TIMEOUT_SECONDS = 15
MAX_RETRIES = 3


def configure_logging() -> None:
    logging.basicConfig(
        level=os.getenv("LOG_LEVEL", "INFO").upper(),
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )


def get_exchange_rates() -> dict | None:
    api_key = os.getenv("EXCHANGE_RATE_API_KEY")
    if not api_key:
        logging.error("Переменная окружения EXCHANGE_RATE_API_KEY не задана")
        return None

    url = f"https://v6.exchangerate-api.com/v6/{api_key}/latest/USD"

    for attempt in range(1, MAX_RETRIES + 1):
        try:
            response = requests.get(url, timeout=API_TIMEOUT_SECONDS)
            response.raise_for_status()
            data = response.json()
            rates = data.get("conversion_rates")
            if not isinstance(rates, dict):
                logging.error("API вернул неожиданный формат: нет conversion_rates")
                return None
            return rates
        except requests.RequestException:
            logging.exception("Не удалось получить курсы (попытка %s/%s)", attempt, MAX_RETRIES)
            if attempt < MAX_RETRIES:
                time.sleep(2 ** attempt)

    return None


def save_rates_to_file(rates: dict | None) -> bool:
    if not rates:
        logging.error("Не удалось сохранить курсы: пустой payload")
        return False

    tmp_path = RATES_FILE.with_suffix(".json.tmp")
    try:
        with tmp_path.open("w", encoding="utf-8") as file:
            json.dump(rates, file, ensure_ascii=False)
        os.replace(tmp_path, RATES_FILE)
        logging.info("Курсы валют сохранены в %s", RATES_FILE)
        return True
    except Exception:
        logging.exception("Ошибка при записи курсов в файл")
        try:
            if tmp_path.exists():
                tmp_path.unlink()
        except OSError:
            logging.warning("Не удалось удалить временный файл %s", tmp_path)
        return False


if __name__ == "__main__":
    configure_logging()
    rates = get_exchange_rates()
    success = save_rates_to_file(rates)
    raise SystemExit(0 if success else 1)
