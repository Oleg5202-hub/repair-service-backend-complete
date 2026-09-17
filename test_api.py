import requests

BASE_URL = "http://127.0.0.1:5000/api"

resp = requests.post(f"{BASE_URL}/users/", json={
    "імʼя": "Олег",
    "телефон": "+380991234567"
})
print("Users POST:", resp.status_code, resp.text)

resp = requests.get(f"{BASE_URL}/users/")
print("Users GET:", resp.status_code, resp.text)

resp = requests.post(f"{BASE_URL}/requests/", json={
    "марка_машинки": "Samsung",
    "опис_поломки": "Не зливає воду",
    "користувач_id": 1
})
print("Requests POST:", resp.status_code, resp.text)

resp = requests.post(f"{BASE_URL}/calendar/", json={
    "дата": "2026-09-11",
    "інтервал": "10:00-11:00"
})
print("Calendar POST:", resp.status_code, resp.text)
