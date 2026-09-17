from app import db
from app.models import CalendarSlot
from datetime import date, timedelta

def init_db(app):
    with app.app_context():
        db.create_all()
        generate_calendar_slots()

def generate_calendar_slots():
    slots = ["10-12", "13-15", "16-18"]
    today = date.today()
    for i in range(3):
        current_day = today + timedelta(days=i)
        for slot in slots:
            exists = CalendarSlot.query.filter_by(date=current_day, time_range=slot).first()
            if not exists:
                new_slot = CalendarSlot(date=current_day, time_range=slot)
                db.session.add(new_slot)
    db.session.commit()
