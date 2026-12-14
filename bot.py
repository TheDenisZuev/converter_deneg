import json
import logging
import os
import time
from pathlib import Path

from telegram import Update
from telegram.ext import ApplicationBuilder, ContextTypes, MessageHandler, filters

BASE_DIR = Path(__file__).resolve().parent
RATES_FILE = BASE_DIR / "exchange_rates.json"

RESTART_DELAY_SECONDS = 5
MAX_RESTART_DELAY_SECONDS = 60

SUPPORTED_CURRENCIES = ("USD", "RUB", "VND", "THB", "MYR", "CNY", "PHP", "IDR", "HKD")

currency_names = {
    "USD": "доллар",
    "RUB": "рубль",
    "VND": "донг",
    "THB": "бат",
    "MYR": "рингит",
    "CNY": "юань",
    "PHP": "филиппинский песо",
    "IDR": "индонезийская рупия",
    "HKD": "гонконгский доллар",
}


def configure_logging() -> None:
    logging.basicConfig(
        level=os.getenv("LOG_LEVEL", "INFO").upper(),
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )


def load_rates_from_file() -> dict | None:
    try:
        with RATES_FILE.open("r", encoding="utf-8") as file:
            rates = json.load(file)
        if not isinstance(rates, dict):
            logging.error("Некорректный формат файла курсов: ожидался объект JSON")
            return None
        return rates
    except FileNotFoundError:
        logging.error("Файл курсов не найден: %s", RATES_FILE)
        return None
    except json.JSONDecodeError:
        logging.exception("Файл курсов поврежден или невалиден: %s", RATES_FILE)
        return None
    except Exception:
        logging.exception("Не удалось прочитать курсы из файла: %s", RATES_FILE)
        return None


def parse_amount_and_currency(input_str: str) -> tuple[float, str] | tuple[None, None]:
    amount = 0.0
    amount_str = ""
    currency = ""

    if "$" in input_str or "доллар" in input_str:
        currency = "USD"
        amount_str = input_str.replace("$", "").replace("доллар", "")
    elif "донг" in input_str:
        currency = "VND"
        amount_str = input_str.replace("донг", "")
    elif "бат" in input_str:
        currency = "THB"
        amount_str = input_str.replace("бат", "")
    elif "руб" in input_str:
        currency = "RUB"
        amount_str = input_str.replace("руб", "")
    elif "rm" in input_str or "рингит" in input_str:
        currency = "MYR"
        amount_str = input_str.replace("rm", "").replace("рингит", "")
    elif "юань" in input_str or "cny" in input_str:
        currency = "CNY"
        amount_str = input_str.replace("юань", "").replace("cny", "")
    elif "песо" in input_str or "php" in input_str:
        currency = "PHP"
        amount_str = input_str.replace("песо", "").replace("php", "")
    elif "рупий" in input_str or "idr" in input_str:
        currency = "IDR"
        amount_str = input_str.replace("рупий", "").replace("idr", "")
    elif "гонконг" in input_str or "hkd" in input_str:
        currency = "HKD"
        amount_str = input_str.replace("гонконгскийдоллар", "").replace("гонконг", "").replace("hkd", "")
    else:
        if len(input_str) >= 3 and input_str[-3:].isalpha():
            currency = input_str[-3:].upper()
            amount_str = input_str[:-3]
        else:
            try:
                amount = float(input_str)
                currency = "VND" if amount > 100000 else ""
            except ValueError:
                return None, None

    if amount_str:
        try:
            amount = float(amount_str)
        except ValueError:
            return None, None

    if currency not in SUPPORTED_CURRENCIES:
        return None, None

    return amount, currency


async def convert(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    try:
        if not update.message or not update.message.text:
            return

        input_str = (
            update.message.text.lower().replace(" ", "").replace(",", "").replace(".", "")
        )

        amount, currency = parse_amount_and_currency(input_str)
        if amount is None or currency is None:
            await update.message.reply_text(
                "Введите сумму и валюту. Пример: 100$, 1000 донг или 100 бат. "
                "Поддерживаемые валюты: доллар ($), донг, бат, руб, рингит, юань, песо, рупия, гонконгский доллар."
            )
            return

        rates = load_rates_from_file()
        if not rates:
            await update.message.reply_text("Курсы валют не найдены. Попробуйте позже.")
            return

        if currency not in rates:
            await update.message.reply_text(f"Нет курса для валюты {currency}.")
            return

        currency_rate = rates[currency]
        if not isinstance(currency_rate, (int, float)) or currency_rate == 0:
            await update.message.reply_text(f"Некорректный курс для валюты {currency}.")
            return

        amount_in_usd = amount / currency_rate
        conversion_results = {}
        for target_currency in SUPPORTED_CURRENCIES:
            target_rate = rates.get(target_currency)
            if not isinstance(target_rate, (int, float)):
                continue
            conversion_results[target_currency] = amount_in_usd * target_rate

        formatted_amount = f"{amount:,.2f}".replace(",", " ")
        response = f"{formatted_amount} {currency_names[currency]} ({currency}) примерно равно:\n"
        for code in SUPPORTED_CURRENCIES:
            if code == currency or code not in conversion_results:
                continue
            value = conversion_results[code]
            response += f"• {value:,.2f}".replace(",", " ") + f" {currency_names[code]} ({code})\n"

        await update.message.reply_text(response)
    except Exception:
        logging.exception("Ошибка при обработке входящего сообщения")
        if update.message:
            await update.message.reply_text("Внутренняя ошибка. Попробуйте еще раз.")


def build_application():
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    if not token:
        raise RuntimeError("Переменная окружения TELEGRAM_BOT_TOKEN не задана")

    app = ApplicationBuilder().token(token).build()
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, convert))
    return app


def run_bot_forever() -> None:
    delay = RESTART_DELAY_SECONDS

    while True:
        try:
            app = build_application()
            logging.info("Бот запущен")
            app.run_polling()
            logging.warning("run_polling завершился без исключения, перезапуск через %s сек", delay)
        except KeyboardInterrupt:
            logging.info("Остановка по KeyboardInterrupt")
            break
        except Exception:
            logging.exception("Бот упал, перезапуск через %s сек", delay)

        time.sleep(delay)
        delay = min(delay * 2, MAX_RESTART_DELAY_SECONDS)


if __name__ == "__main__":
    configure_logging()
    run_bot_forever()
