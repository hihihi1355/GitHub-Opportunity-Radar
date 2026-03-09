from __future__ import annotations

import logging

import requests

logger = logging.getLogger(__name__)


def send_telegram_messages(
    bot_token: str,
    chat_id: str,
    messages: list[str],
    timeout: int = 20,
) -> list[int]:
    endpoint = f"https://api.telegram.org/bot{bot_token}/sendMessage"
    message_ids: list[int] = []

    for index, message in enumerate(messages, start=1):
        payload = {
            "chat_id": chat_id,
            "text": message,
            "parse_mode": "HTML",
            "disable_web_page_preview": True,
        }
        response = requests.post(endpoint, json=payload, timeout=timeout)
        response.raise_for_status()
        response_data = response.json()
        if not response_data.get("ok"):
            raise RuntimeError(f"Telegram API error: {response_data}")

        result = response_data.get("result", {})
        message_id = int(result.get("message_id", 0))
        logger.info("Sent Telegram message chunk %s/%s", index, len(messages))
        message_ids.append(message_id)

    return message_ids
