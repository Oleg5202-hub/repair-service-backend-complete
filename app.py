import os
import sqlite3
import threading
import time
from datetime import datetime, timedelta
from html import escape

import requests
from flask import Flask, jsonify, redirect, request

from app.config import Config

app = Flask(__name__)
app.config["JSON_AS_ASCII"] = False

TELEGRAM_BOT_TOKEN = Config.TELEGRAM_BOT_TOKEN
TELEGRAM_CHAT_ID = str(Config.TELEGRAM_CHAT_ID).strip()
DATABASE_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "instance", "repair_service_complete.db")
ALLOWED_STATUSES = [
    "Нова",
    "Підтверджена",
    "Потрібна запчастина",
    "Запчастину замовлено",
    "Готово до виїзду",
    "Виконано",
    "Скасовано",
]


def db_connection():
    os.makedirs(os.path.dirname(DATABASE_PATH), exist_ok=True)
    conn = sqlite3.connect(DATABASE_PATH, timeout=10)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with db_connection() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS clients (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                phone TEXT NOT NULL UNIQUE,
                email TEXT,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS machines (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                client_id INTEGER NOT NULL,
                brand TEXT NOT NULL,
                model TEXT,
                created_at TEXT NOT NULL,
                FOREIGN KEY (client_id) REFERENCES clients(id)
            );

            CREATE TABLE IF NOT EXISTS repair_requests (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                client_id INTEGER NOT NULL,
                machine_id INTEGER NOT NULL,
                description TEXT NOT NULL,
                repair_day TEXT NOT NULL,
                repair_time TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'Нова',
                part_name TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                repair_reminder_sent INTEGER NOT NULL DEFAULT 0,
                parts_reminder_sent INTEGER NOT NULL DEFAULT 0,
                FOREIGN KEY (client_id) REFERENCES clients(id),
                FOREIGN KEY (machine_id) REFERENCES machines(id)
            );
            """
        )


def send_telegram_message(text):
    if not TELEGRAM_BOT_TOKEN:
        return False, "Не вказаний TELEGRAM_BOT_TOKEN"
    if not TELEGRAM_CHAT_ID:
        return False, "Не вказаний TELEGRAM_CHAT_ID"

    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    try:
        response = requests.post(
            url,
            json={"chat_id": TELEGRAM_CHAT_ID, "text": text},
            timeout=15,
        )
        try:
            payload = response.json()
        except Exception:
            payload = None

        print("TELEGRAM STATUS:", response.status_code)
        print("TELEGRAM RESPONSE:", payload if payload is not None else response.text)

        if response.status_code != 200:
            if isinstance(payload, dict):
                return False, f"Telegram error {payload.get('error_code', response.status_code)}: {payload.get('description', 'Невідома помилка')}"
            return False, f"Telegram HTTP {response.status_code}: {response.text}"

        if not isinstance(payload, dict) or not payload.get("ok"):
            return False, (payload or {}).get("description", "Telegram API повернув помилку")
        return True, None
    except Exception as exc:
        return False, str(exc)


def get_request_full(request_id):
    with db_connection() as conn:
        row = conn.execute(
            """
            SELECT
                r.id,
                r.description,
                r.repair_day,
                r.repair_time,
                r.status,
                r.part_name,
                r.created_at,
                r.updated_at,
                c.name AS client_name,
                c.phone AS client_phone,
                c.email AS client_email,
                m.brand AS machine_brand,
                m.model AS machine_model
            FROM repair_requests r
            JOIN clients c ON c.id = r.client_id
            JOIN machines m ON m.id = r.machine_id
            WHERE r.id = ?
            """,
            (request_id,),
        ).fetchone()
    return dict(row) if row else None


def notify_new_request(item):
    machine = item["machine_brand"]
    if item.get("machine_model"):
        machine += f", {item['machine_model']}"
    text = (
        "🛠 НОВА ЗАЯВКА НА РЕМОНТ ПРАЛЬНОЇ МАШИНИ\n\n"
        f"🆔 Заявка №{item['id']}\n"
        f"👤 Клієнт: {item['client_name']}\n"
        f"📞 Телефон: {item['client_phone']}\n"
        f"🧺 Пральна машина: {machine}\n"
        f"⚠️ Опис несправності: {item['description']}\n"
        f"📅 Дата: {item['repair_day']}\n"
        f"🕐 Час: {item['repair_time']}\n"
        f"📌 Статус: {item['status']}"
    )
    return send_telegram_message(text)


def send_parts_reminder(item):
    part_name = (item.get("part_name") or "").strip()
    if not part_name:
        return False, "Не вказана запчастина"
    text = (
        "🔧 НАГАДУВАННЯ ПРО ЗАПЧАСТИНУ\n\n"
        f"🆔 Заявка №{item['id']}\n"
        f"👤 Клієнт: {item['client_name']}\n"
        f"📞 Телефон: {item['client_phone']}\n"
        f"🧺 Машина: {item['machine_brand']} {item.get('machine_model') or ''}\n"
        f"🧩 Потрібно придбати/замовити: {part_name}\n"
        f"📅 Ремонт: {item['repair_day']}\n"
        f"🕐 Час: {item['repair_time']}"
    )
    success, error = send_telegram_message(text)
    if success:
        with db_connection() as conn:
            conn.execute(
                "UPDATE repair_requests SET parts_reminder_sent = 1, updated_at = ? WHERE id = ?",
                (datetime.now().isoformat(timespec="seconds"), item["id"]),
            )
            conn.commit()
    return success, error


def send_repair_reminder(item):
    text = (
        "🔔 НАГАДУВАННЯ ПРО ВИЇЗД НА РЕМОНТ\n\n"
        f"🆔 Заявка №{item['id']}\n"
        f"👤 Клієнт: {item['client_name']}\n"
        f"📞 Телефон: {item['client_phone']}\n"
        f"🧺 Машина: {item['machine_brand']} {item.get('machine_model') or ''}\n"
        f"⚠️ Несправність: {item['description']}\n"
        f"📅 Дата: {item['repair_day']}\n"
        f"🕐 Час: {item['repair_time']}\n"
        f"📌 Статус: {item['status']}"
    )
    success, error = send_telegram_message(text)
    if success:
        with db_connection() as conn:
            conn.execute(
                "UPDATE repair_requests SET repair_reminder_sent = 1, updated_at = ? WHERE id = ?",
                (datetime.now().isoformat(timespec="seconds"), item["id"]),
            )
            conn.commit()
    return success, error


def extract_start_hour(time_value):
    digits = ""
    for char in str(time_value):
        if char.isdigit() or char == ":":
            digits += char
        elif digits:
            break
    if not digits:
        return 9, 0
    if ":" in digits:
        parts = digits.split(":", 1)
        try:
            return int(parts[0]), int(parts[1][:2] or 0)
        except ValueError:
            return 9, 0
    try:
        return int(digits[:2]), 0
    except ValueError:
        return 9, 0


def parse_repair_datetime(day, time_value):
    day = str(day).strip()
    formats = ["%Y-%m-%d", "%d.%m.%Y", "%d/%m/%Y"]
    parsed_date = None
    for fmt in formats:
        try:
            parsed_date = datetime.strptime(day, fmt)
            break
        except ValueError:
            continue
    if parsed_date is None:
        return None
    hour, minute = extract_start_hour(time_value)
    return parsed_date.replace(hour=hour, minute=minute, second=0, microsecond=0)


def reminder_worker():
    time.sleep(3)
    while True:
        try:
            now = datetime.now()
            with db_connection() as conn:
                rows = conn.execute(
                    """
                    SELECT
                        r.id,
                        r.description,
                        r.repair_day,
                        r.repair_time,
                        r.status,
                        r.part_name,
                        r.repair_reminder_sent,
                        r.parts_reminder_sent,
                        c.name AS client_name,
                        c.phone AS client_phone,
                        c.email AS client_email,
                        m.brand AS machine_brand,
                        m.model AS machine_model
                    FROM repair_requests r
                    JOIN clients c ON c.id = r.client_id
                    JOIN machines m ON m.id = r.machine_id
                    WHERE r.status NOT IN ('Виконано', 'Скасовано')
                    """
                ).fetchall()

            for row in rows:
                item = dict(row)
                part_name = (item.get("part_name") or "").strip()
                if part_name and not item["parts_reminder_sent"] and item["status"] in ("Потрібна запчастина", "Запчастину замовлено"):
                    send_parts_reminder(item)

                repair_dt = parse_repair_datetime(item["repair_day"], item["repair_time"])
                if repair_dt and not item["repair_reminder_sent"]:
                    delta = repair_dt - now
                    if timedelta(0) <= delta <= timedelta(hours=24):
                        send_repair_reminder(item)
        except Exception as exc:
            print("REMINDER WORKER ERROR:", exc)
        time.sleep(60)


def find_or_create_client(conn, name, phone, email=None):
    client = conn.execute("SELECT * FROM clients WHERE phone = ?", (phone,)).fetchone()
    now = datetime.now().isoformat(timespec="seconds")
    if client:
        conn.execute(
            "UPDATE clients SET name = ?, email = COALESCE(?, email) WHERE id = ?",
            (name, email, client["id"]),
        )
        return client["id"]
    cursor = conn.execute(
        "INSERT INTO clients (name, phone, email, created_at) VALUES (?, ?, ?, ?)",
        (name, phone, email, now),
    )
    return cursor.lastrowid


def find_or_create_machine(conn, client_id, brand, model):
    machine = conn.execute(
        "SELECT * FROM machines WHERE client_id = ? AND brand = ? AND COALESCE(model, '') = ?",
        (client_id, brand, model or ""),
    ).fetchone()
    if machine:
        return machine["id"]
    cursor = conn.execute(
        "INSERT INTO machines (client_id, brand, model, created_at) VALUES (?, ?, ?, ?)",
        (client_id, brand, model, datetime.now().isoformat(timespec="seconds")),
    )
    return cursor.lastrowid


@app.route("/", methods=["GET"])
def home():
    return jsonify({"status": "ok", "service": "Ремонт пральних машин", "backend": "working"})


@app.route("/health", methods=["GET"])
def health():
    return jsonify({
        "status": "ok",
        "backend": "working",
        "telegram_configured": bool(TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID),
        "database": DATABASE_PATH,
    })


@app.route("/telegram-test", methods=["GET"])
def telegram_test():
    success, error = send_telegram_message("✅ Тест Telegram: backend сервісу ремонту пральних машин працює.")
    if success:
        return jsonify({"status": "ok", "master_notified": True})
    return jsonify({"status": "error", "master_notified": False, "telegram_error": error}), 400


@app.route("/login", methods=["POST"])
def login():
    data = request.get_json(silent=True) or {}
    email = str(data.get("email", "")).strip()
    password = str(data.get("password", "")).strip()
    if not email or not password:
        return jsonify({"message": "Вкажіть email і пароль"}), 400
    return jsonify({"status": "ok", "email": email})


@app.route("/register", methods=["POST"])
def register():
    data = request.get_json(silent=True) or {}
    email = str(data.get("email", "")).strip()
    password = str(data.get("password", "")).strip()
    if not email or not password:
        return jsonify({"message": "Вкажіть email і пароль"}), 400
    return jsonify({"status": "registered", "user": {"email": email}}), 201


@app.route("/logout", methods=["POST"])
def logout():
    return jsonify({"status": "logged out"})


def normalize_request_fields(data):
    return {
        "name": str(data.get("name", "")).strip(),
        "phone": str(data.get("phone", "")).strip(),
        "email": str(data.get("email", "")).strip() or None,
        "machine": str(data.get("machine", "")).strip(),
        "model": str(data.get("model", "")).strip(),
        "description": str(data.get("desc") or data.get("description") or "").strip(),
        "date": str(data.get("day") or data.get("date") or "").strip(),
        "time": str(data.get("time", "")).strip(),
    }


def get_missing_request_fields(fields):
    required = ("name", "phone", "machine", "description", "date", "time")
    return [field for field in required if not fields[field]]


@app.route("/request", methods=["POST"])
def create_request():
    fields = normalize_request_fields(request.get_json(silent=True) or {})
    missing = get_missing_request_fields(fields)
    if missing:
        return jsonify({"message": "Заповніть усі обов'язкові поля", "missing": missing}), 400

    now = datetime.now().isoformat(timespec="seconds")
    with db_connection() as conn:
        client_id = find_or_create_client(
            conn, fields["name"], fields["phone"], fields["email"]
        )
        machine_id = find_or_create_machine(
            conn, client_id, fields["machine"], fields["model"]
        )
        cursor = conn.execute(
            """
            INSERT INTO repair_requests
            (client_id, machine_id, description, repair_day, repair_time, status, part_name, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, 'Нова', NULL, ?, ?)
            """,
            (
                client_id, machine_id, fields["description"], fields["date"],
                fields["time"], now, now,
            ),
        )
        request_id = cursor.lastrowid
        conn.commit()

    item = get_request_full(request_id)
    notified, notify_error = notify_new_request(item)
    response = {"status": "request created", "request": item, "master_notified": notified}
    if notify_error:
        response["notification_warning"] = notify_error
    return jsonify(response), 201


@app.route("/requests", methods=["GET"])
def get_requests():
    with db_connection() as conn:
        rows = conn.execute(
            """
            SELECT
                r.id,
                r.description,
                r.repair_day,
                r.repair_time,
                r.status,
                r.part_name,
                r.created_at,
                r.updated_at,
                c.name AS client_name,
                c.phone AS client_phone,
                c.email AS client_email,
                m.brand AS machine_brand,
                m.model AS machine_model
            FROM repair_requests r
            JOIN clients c ON c.id = r.client_id
            JOIN machines m ON m.id = r.machine_id
            ORDER BY r.id DESC
            """
        ).fetchall()
    return jsonify({"status": "ok", "requests": [dict(row) for row in rows]})


@app.route("/requests/<int:request_id>", methods=["GET"])
def request_details(request_id):
    item = get_request_full(request_id)
    if not item:
        return jsonify({"message": "Заявку не знайдено"}), 404
    return jsonify(item)


@app.route("/requests/<int:request_id>/status", methods=["PATCH", "POST"])
def update_status(request_id):
    data = request.get_json(silent=True) or request.form.to_dict()
    status = str(data.get("status", "")).strip()
    part_name = str(data.get("part_name", "")).strip()

    if status not in ALLOWED_STATUSES:
        return jsonify({"message": "Неприпустимий статус", "allowed": ALLOWED_STATUSES}), 400

    with db_connection() as conn:
        exists = conn.execute("SELECT id FROM repair_requests WHERE id = ?", (request_id,)).fetchone()
        if not exists:
            return jsonify({"message": "Заявку не знайдено"}), 404
        conn.execute(
            "UPDATE repair_requests SET status = ?, part_name = ?, updated_at = ?, parts_reminder_sent = CASE WHEN ? = '' THEN parts_reminder_sent ELSE 0 END WHERE id = ?",
            (status, part_name or None, datetime.now().isoformat(timespec="seconds"), part_name, request_id),
        )
        conn.commit()

    item = get_request_full(request_id)
    notification = None
    if status == "Потрібна запчастина" and part_name:
        success, error = send_parts_reminder(item)
        notification = {"sent": success, "error": error}
    elif status == "Готово до виїзду":
        success, error = send_repair_reminder(item)
        notification = {"sent": success, "error": error}

    return jsonify({"status": "updated", "request": get_request_full(request_id), "notification": notification})


@app.route("/requests/<int:request_id>/remind-parts", methods=["POST"])
def remind_parts_now(request_id):
    item = get_request_full(request_id)
    if not item:
        return jsonify({"message": "Заявку не знайдено"}), 404
    success, error = send_parts_reminder(item)
    if success:
        return jsonify({"status": "ok", "message": "Нагадування про запчастину надіслано"})
    return jsonify({"status": "error", "message": error}), 400


@app.route("/requests/<int:request_id>/remind-repair", methods=["POST"])
def remind_repair_now(request_id):
    item = get_request_full(request_id)
    if not item:
        return jsonify({"message": "Заявку не знайдено"}), 404
    success, error = send_repair_reminder(item)
    if success:
        return jsonify({"status": "ok", "message": "Нагадування про ремонт надіслано"})
    return jsonify({"status": "error", "message": error}), 400


@app.route("/clients", methods=["GET"])
def clients():
    with db_connection() as conn:
        client_rows = conn.execute("SELECT * FROM clients ORDER BY id DESC").fetchall()
        result = []
        for client in client_rows:
            machines = conn.execute(
                "SELECT id, brand, model, created_at FROM machines WHERE client_id = ? ORDER BY id DESC",
                (client["id"],),
            ).fetchall()
            item = dict(client)
            item["machines"] = [dict(machine) for machine in machines]
            result.append(item)
    return jsonify({"status": "ok", "clients": result})


@app.route("/master", methods=["GET"])
def master_panel():
    with db_connection() as conn:
        rows = conn.execute(
            """
            SELECT
                r.id,
                r.description,
                r.repair_day,
                r.repair_time,
                r.status,
                r.part_name,
                c.name AS client_name,
                c.phone AS client_phone,
                m.brand AS machine_brand,
                m.model AS machine_model
            FROM repair_requests r
            JOIN clients c ON c.id = r.client_id
            JOIN machines m ON m.id = r.machine_id
            ORDER BY r.id DESC
            """
        ).fetchall()

    status_options = "".join(f"<option value='{escape(status)}'>{{selected}}{escape(status)}</option>" for status in ALLOWED_STATUSES)
    cards = []
    for row in rows:
        item = dict(row)
        options = "".join(
            f"<option value='{escape(status)}' {'selected' if status == item['status'] else ''}>{escape(status)}</option>"
            for status in ALLOWED_STATUSES
        )
        model = f" {escape(item['machine_model'])}" if item.get("machine_model") else ""
        cards.append(
            f"""
            <div class="card">
              <h3>Заявка №{item['id']}</h3>
              <p><b>Клієнт:</b> {escape(item['client_name'])}</p>
              <p><b>Телефон:</b> {escape(item['client_phone'])}</p>
              <p><b>Пральна машина:</b> {escape(item['machine_brand'])}{model}</p>
              <p><b>Несправність:</b> {escape(item['description'])}</p>
              <p><b>Ремонт:</b> {escape(item['repair_day'])}, {escape(item['repair_time'])}</p>
              <form method="post" action="/master/{item['id']}/update">
                <label>Статус</label>
                <select name="status">{options}</select>
                <label>Запчастина</label>
                <input name="part_name" value="{escape(item.get('part_name') or '')}" placeholder="Напр.: зливний насос">
                <button type="submit">Зберегти</button>
              </form>
              <div class="actions">
                <form method="post" action="/master/{item['id']}/remind-parts"><button>Нагадати про запчастину</button></form>
                <form method="post" action="/master/{item['id']}/remind-repair"><button>Нагадати про ремонт</button></form>
              </div>
            </div>
            """
        )

    return f"""
    <!doctype html>
    <html lang="uk">
    <head>
      <meta charset="utf-8">
      <meta name="viewport" content="width=device-width,initial-scale=1">
      <title>Панель майстра</title>
      <style>
        body{{font-family:Arial,sans-serif;margin:0;background:#f5f6f8;color:#202124}}
        .wrap{{max-width:1100px;margin:30px auto;padding:0 16px}}
        h1{{margin-bottom:8px}}
        .top{{margin-bottom:20px;color:#5f6368}}
        .grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(320px,1fr));gap:16px}}
        .card{{background:white;border-radius:12px;padding:18px;box-shadow:0 2px 10px rgba(0,0,0,.08)}}
        p{{margin:8px 0;line-height:1.4}}
        label{{display:block;margin-top:10px;font-weight:600}}
        select,input{{width:100%;box-sizing:border-box;padding:10px;margin-top:5px;border:1px solid #ccd0d5;border-radius:8px}}
        button{{margin-top:10px;padding:10px 14px;border:0;border-radius:8px;background:#1a73e8;color:white;cursor:pointer}}
        .actions{{display:flex;gap:8px;flex-wrap:wrap}}
        .actions button{{background:#5f6368}}
      </style>
    </head>
    <body>
      <div class="wrap">
        <h1>Панель майстра</h1>
        <div class="top">Заявки, статуси, запчастини та ручні нагадування</div>
        <div class="grid">{''.join(cards) if cards else '<p>Заявок поки немає.</p>'}</div>
      </div>
    </body>
    </html>
    """


@app.route("/master/<int:request_id>/update", methods=["POST"])
def master_update(request_id):
    status = request.form.get("status", "Нова")
    part_name = request.form.get("part_name", "").strip()
    if status not in ALLOWED_STATUSES:
        return "Неприпустимий статус", 400
    with db_connection() as conn:
        conn.execute(
            "UPDATE repair_requests SET status = ?, part_name = ?, updated_at = ?, parts_reminder_sent = CASE WHEN ? = '' THEN parts_reminder_sent ELSE 0 END WHERE id = ?",
            (status, part_name or None, datetime.now().isoformat(timespec="seconds"), part_name, request_id),
        )
        conn.commit()
    item = get_request_full(request_id)
    if status == "Потрібна запчастина" and part_name:
        send_parts_reminder(item)
    elif status == "Готово до виїзду":
        send_repair_reminder(item)
    return redirect("/master")


@app.route("/master/<int:request_id>/remind-parts", methods=["POST"])
def master_remind_parts(request_id):
    item = get_request_full(request_id)
    if item:
        send_parts_reminder(item)
    return redirect("/master")


@app.route("/master/<int:request_id>/remind-repair", methods=["POST"])
def master_remind_repair(request_id):
    item = get_request_full(request_id)
    if item:
        send_repair_reminder(item)
    return redirect("/master")


init_db()

if __name__ == "__main__":
    print("========================================")
    print("СЕРВІС РЕМОНТУ ПРАЛЬНИХ МАШИН")
    print("Backend: http://127.0.0.1:5000")
    print("Панель майстра: http://127.0.0.1:5000/master")
    print("Telegram налаштований:", bool(TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID))
    print("База даних:", DATABASE_PATH)
    print("========================================")
    threading.Thread(target=reminder_worker, daemon=True).start()
    app.run(host="127.0.0.1", port=5000, debug=True, use_reloader=False)
