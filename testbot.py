import threading
import requests
import os
from datetime import datetime

# ===== FASTAPI =====
from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from sqlalchemy import create_engine, Column, Integer, String
from sqlalchemy.orm import sessionmaker, declarative_base

app = FastAPI()

engine = create_engine("sqlite:///./data.db", connect_args={"check_same_thread": False})
Session = sessionmaker(bind=engine)
Base = declarative_base()

class Transaction(Base):
    __tablename__ = "transactions"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer)
    type = Column(String)
    amount = Column(Integer)
    category = Column(String)
    note = Column(String)
    date = Column(String)

Base.metadata.create_all(bind=engine)

@app.post("/add")
def add(data: dict):
    db = Session()
    t = Transaction(**data)
    db.add(t)
    db.commit()
    return {"ok": True}

@app.get("/stats/{user_id}")
def stats(user_id: int):
    db = Session()
    data = db.query(Transaction).filter(Transaction.user_id == user_id).all()

    expense = sum(x.amount for x in data if x.type == "expense")
    income = sum(x.amount for x in data if x.type == "income")

    return {
        "expense": expense,
        "income": income,
        "balance": income - expense
    }

# ===== MINI WEB =====
@app.get("/", response_class=HTMLResponse)
def web():
    return """
    <html>
    <body style="background:#0F172A;color:white;font-family:sans-serif">
    <h2>💰 Nhập chi tiêu</h2>

    <input id="amount" placeholder="Số tiền"><br><br>

    <select id="category">
      <option>🍜 Ăn uống</option>
      <option>🎮 Giải trí</option>
    </select><br><br>

    <button onclick="add()">Lưu</button>

    <script>
    async function add(){
      await fetch("/add", {
        method:"POST",
        headers:{"Content-Type":"application/json"},
        body:JSON.stringify({
          user_id: 123,
          type:"expense",
          amount:parseInt(document.getElementById("amount").value),
          category:document.getElementById("category").value,
          note:"",
          date:new Date().toISOString().slice(0,10)
        })
      })
      alert("Đã lưu 😎")
    }
    </script>

    </body>
    </html>
    """

# ===== TELEGRAM BOT =====
from aiogram import Bot, Dispatcher, types
from aiogram.utils import executor

TOKEN = os.environ.get("BOT_TOKEN")  # lấy từ Railway env
API = os.environ.get("API_URL")     # link Railway

bot = Bot(token=TOKEN)
dp = Dispatcher(bot)

@dp.message_handler(commands=['start'])
async def start(msg: types.Message):
    kb = types.InlineKeyboardMarkup()
    kb.add(types.InlineKeyboardButton(
        "💸 Nhập chi tiêu",
        web_app=types.WebAppInfo(url=API)
    ))
    await msg.answer("😈 Bot quản lí tiền", reply_markup=kb)

@dp.message_handler(commands=['stats'])
async def stats_cmd(msg: types.Message):
    res = requests.get(f"{API}/stats/{msg.from_user.id}")
    data = res.json()

    await msg.answer(
        f"📊 Báo cáo\n"
        f"💸 Chi: {data['expense']}\n"
        f"💰 Thu: {data['income']}\n"
        f"💎 Còn: {data['balance']}"
    )

# ===== RUN SONG SONG =====
def run_api():
    import uvicorn
    port = int(os.environ.get("PORT", 8000))
    uvicorn.run(app, host="0.0.0.0", port=port)

def run_bot():
    executor.start_polling(dp)

if __name__ == "__main__":
    threading.Thread(target=run_api).start()
    run_bot()
