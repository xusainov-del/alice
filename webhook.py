"""
Webhook для навыка Яндекс Алисы → Telegram
Отправляет сообщения в Telegram по командам от Алисы.
"""

from flask import Flask, request, jsonify
import requests
import os
import logging

app = Flask(__name__)
logging.basicConfig(level=logging.INFO)

# ====================== НАСТРОЙКИ ======================
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "9208237494:AAGFZWQBet0JOVoqsG5INfILLfHNHDAeYRk")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "8103893424")
SECRET_KEY = os.getenv("SECRET_KEY", "my_secret_key_123")
# =======================================================


def send_telegram_message(text: str) -> bool:
    """Отправляет сообщение в Telegram."""
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    payload = {
        "chat_id": TELEGRAM_CHAT_ID,
        "text": text,
        "parse_mode": "HTML"
    }
    try:
        response = requests.post(url, json=payload, timeout=10)
        response.raise_for_status()
        return True
    except Exception as e:
        logging.error(f"Ошибка отправки в Telegram: {e}")
        return False


def get_response(text: str, end_session: bool = False):
    """Формирует ответ для Алисы."""
    return {
        "response": {
            "text": text,
            "tts": text,
            "end_session": end_session
        },
        "version": "1.0"
    }


@app.route("/", methods=["POST"])
def alice_webhook():
    data = request.json
    logging.info(f"Получен запрос: {data}")

    request_data = data.get("request", {})
    command = request_data.get("command", "").lower().strip()
    original_utterance = request_data.get("original_utterance", "").lower().strip()

    # Если это первый заход в навык
    if request_data.get("type") == "SimpleUtterance" and not command and not original_utterance:
        return jsonify(get_response(
            "Привет! Я могу отправлять сообщения в Telegram. "
            "Скажи, например: «Напиши, что я опаздываю» или «Отправь уведомление — купи хлеб»."
        ))

    # Обработка команд
    text_to_send = None

    if any(phrase in original_utterance for phrase in ["напиши", "отправь", "сообщи", "уведоми", "передай"]):
        for keyword in ["напиши", "отправь", "сообщи", "уведоми", "передай"]:
            if keyword in original_utterance:
                parts = original_utterance.split(keyword, 1)
                if len(parts) > 1:
                    text_to_send = parts[1].strip(" ,.-")
                    break

        if not text_to_send:
            text_to_send = original_utterance

    if not text_to_send and original_utterance:
        text_to_send = original_utterance

    if text_to_send:
        message = f"📢 Сообщение от Алисы:\n\n{text_to_send}"
        success = send_telegram_message(message)

        if success:
            return jsonify(get_response(f"Готово! Отправила в Telegram: «{text_to_send}»", end_session=True))
        else:
            return jsonify(get_response("Не удалось отправить сообщение в Telegram. Проверь настройки бота.", end_session=True))

    return jsonify(get_response(
        "Не поняла. Скажи, например: «Напиши, что я уже выхожу» или «Отправь уведомление — заказ приехал»."
    ))


@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok"})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
