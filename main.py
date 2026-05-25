import sqlite3
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
import requests
import random



def create_tables():
    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS persons (
            id INTEGER PRIMARY KEY AUTOINCREMENT, 
            name TEXT NOT NULL,
            phone TEXT NOT NULL
        )
    """)
    conn.commit()
    conn.close()


@asynccontextmanager
async def lifespan(app: FastAPI):
    create_tables()
    yield


app = FastAPI(lifespan=lifespan)


class PersonIn(BaseModel):
    name: str
    phone: str



# 🛑 دالة جديدة لفتح صفحة index.html عند الدخول على الرابط الأساسي http://127.0.0.1:8000/
@app.get("/", response_class=HTMLResponse)
def read_index():
    with open("index.html", "r", encoding="utf-8") as f:
        return f.read()


@app.post("/add-person/")
def add_person(person: PersonIn):
    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()

    # 1. حفظ البيانات في قاعدة البيانات أولاً
    cursor.execute(
        "INSERT INTO persons (name, phone) VALUES (?, ?)",
        (person.name, person.phone),
    )
    conn.commit()

    generated_id = cursor.lastrowid
    conn.close()

    # 2. إعداد وإرسال رسالة الواتساب عبر UltraMsg
    try:
        # بيانات حسابك في UltraMsg
        ultramsg_instance = "instance162331"
        ultramsg_token = "yoyah62ijtwyfpbd"
        url = f"https://api.ultramsg.com/{ultramsg_instance}/messages/chat"

        # صياغة نص الرسالة بالمعرف الرقمي
        message_text = (
            f"مرحباً {person.name}،\n\n"
            f"تم تسجيلك في المنظومة بنجاح. نرجو أن يحالفك الحظ.\n"
            f"رقمك المعرّف هو: *{generated_id}*"
        )

        # تجهيز البيانات المرسلة لـ UltraMsg
        # ملاحظة: UltraMsg يحتاج الرقم بالصيغة الدولية (مثل 218920000000)
        # الكود أدناه يتأكد من إضافة رمز الدولة إذا لم يكتبه المستخدم (تم افتراض ليبيا 218)
        phone_number = person.phone.strip()
        if phone_number.startswith("0"):
            phone_number = "218" + phone_number[1:]
        elif not phone_number.startswith("218") and len(phone_number) == 9:
            phone_number = "218" + phone_number

        payload = {
            "token": ultramsg_token,
            "to": phone_number,
            "body": message_text,
        }

        headers = {"content-type": "application/x-www-form-urlencoded"}

        # إرسال طلب لـ UltraMsg لإرسال الرسالة في الخلفية
        response = requests.post(url, data=payload, headers=headers)

    except Exception as e:
        # طباعة الخطأ في التيرمنال لو حدثت مشكلة في شبكة الإنترنت دون إيقاف المنظومة
        print(f"❌ فشل إرسال رسالة الواتساب: {e}")

    # 3. إرجاع الرد النهائي لصفحة الـ HTML
    return {
        "status": "success",
        "message": "تم تسجيل بياناتك بنجاح في المنظومة الوطنية!",
        "data": {
            "id": generated_id,
            "name": person.name,
            "phone": person.phone,
        },
    }


# داله الاقتراع

class DrawRequest(BaseModel):
    winners_count: int

# مسار الـ POST بدون شرطة مائلة في النهاية
@app.post("/draw")
def draw_lots(req: DrawRequest):
    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()

    cursor.execute("SELECT id, name, phone FROM persons")
    all_persons = cursor.fetchall()
    conn.close()

    participants = [
        {"id": p[0], "name": p[1], "phone": p[2]} for p in all_persons
    ]

    if len(participants) < req.winners_count:
        winners = participants
        random.shuffle(winners)
    else:
        winners = random.sample(participants, req.winners_count)

    return {"status": "success", "total_participants": len(participants), "winners": winners}

@app.get("/admin-draw", response_class=HTMLResponse)
def read_draw_page():
    with open("draw.html", "r", encoding="utf-8") as f:
        return f.read()