from app import db
from app.models import Заявка, Користувач, КалендарнийСлот
from app.services.telegram_service import notify_new_request, remind_repair, remind_parts

def створити_заявку(дані):
    try:
        користувач = Користувач.query.filter_by(телефон=дані["телефон"]).first()
        if not користувач:
            користувач = Користувач(імʼя=дані["імʼя"], телефон=дані["телефон"])
            db.session.add(користувач)
            db.session.commit()

        слот = КалендарнийСлот.query.get(дані["слот_id"])
        if слот is None or слот.заброньовано:
            return None, "Слот недоступний"

        заявка = Заявка(
            марка_машинки=дані["марка_машинки"],
            опис_поломки=дані["опис_поломки"],
            користувач_id=користувач.id,
            слот_id=слот.id,
            запчастина=дані.get("запчастина")
        )
        слот.заброньовано = True
        db.session.add(заявка)
        db.session.commit()

        notify_new_request(
            заявка.id,
            користувач.імʼя,
            користувач.телефон,
            заявка.марка_машинки,
            заявка.опис_поломки,
            слот.дата.strftime("%d.%m.%Y"),
            слот.інтервал
        )
        remind_repair(слот.дата.strftime("%d.%m.%Y"), слот.інтервал)
        if заявка.запчастина:
            remind_parts(заявка.id, заявка.запчастина)

        return заявка, None
    except Exception as e:
        return None, str(e)

def оновити_заявку(request_id, дані):
    заявка = Заявка.query.get(request_id)
    if not заявка:
        return None, "Заявка не знайдена"
    заявка.марка_машинки = дані.get("марка_машинки", заявка.марка_машинки)
    заявка.опис_поломки = дані.get("опис_поломки", заявка.опис_поломки)
    заявка.статус = дані.get("статус", заявка.статус)
    заявка.запчастина = дані.get("запчастина", заявка.запчастина)
    db.session.commit()
    return заявка, None

def видалити_заявку(request_id):
    заявка = Заявка.query.get(request_id)
    if not заявка:
        return "Заявка не знайдена"
    слот = заявка.календарний_слот
    if слот:
        слот.заброньовано = False
    db.session.delete(заявка)
    db.session.commit()
    return None
