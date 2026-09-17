import requests
from app.config import Config

def send_message(text: str):
    url = f"https://api.telegram.org/bot{Config.TELEGRAM_BOT_TOKEN}/sendMessage"
    data = {"chat_id": Config.TELEGRAM_CHAT_ID, "text": text}
    return requests.post(url, data=data).json()

def notify_new_request(request_id: int, user_name: str, phone: str, machine: str, description: str, date: str, time: str):
    message = (
        f"Нова заявка 🛠\n"
        f"ID: {request_id}\n"
        f"Клієнт: {user_name}\n"
        f"Телефон: {phone}\n"
        f"Машинка: {machine}\n"
        f"Проблема: {description}\n"
        f"Дата ремонту: {date} о {time}"
    )
    return send_message(message)

def remind_repair(date: str, time: str):
    message = f"Нагадування: ремонт {date} о {time}. Майстер, підготуйтеся!"
    return send_message(message)

def remind_parts(request_id: int, part_name: str):
    message = f"Нагадування: для заявки №{request_id} потрібно купити запчастину — {part_name}."
    return send_message(message)
