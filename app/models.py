from app.database import db

class User(db.Model):
    __tablename__ = "users"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    phone = db.Column(db.String(20), nullable=False, unique=True)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    requests = db.relationship("Request", backref="user", lazy=True)

class Request(db.Model):
    __tablename__ = "requests"
    id = db.Column(db.Integer, primary_key=True)
    machine_brand = db.Column(db.String(100), nullable=False)
    issue_description = db.Column(db.String(255), nullable=False)
    status = db.Column(db.String(50), default="new")
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    slot_id = db.Column(db.Integer, db.ForeignKey("calendar_slots.id"))
    part = db.Column(db.String(100))

class CalendarSlot(db.Model):
    __tablename__ = "calendar_slots"
    id = db.Column(db.Integer, primary_key=True)
    date = db.Column(db.Date, nullable=False)
    time_range = db.Column(db.String(20), nullable=False)  # "10-12", "13-15", "16-18"
    is_booked = db.Column(db.Boolean, default=False)
    request = db.relationship("Request", backref="calendar_slot", lazy=True, uselist=False)
