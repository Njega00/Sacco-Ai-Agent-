import os
import httpx
import google.generativeai as genai
from dotenv import load_dotenv
from fastapi import FastAPI, Depends, Request
from sqlalchemy import create_engine, Column, Integer, String, Float
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session

# --- 1. CONFIGURATION ---
load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./sacco_gemini.db")

if not GEMINI_API_KEY or not TELEGRAM_TOKEN:
    raise ValueError("Missing required environment variables. Copy .env.example to .env and fill in your keys.")

# Setup Gemini
genai.configure(api_key=GEMINI_API_KEY)
model = genai.GenerativeModel('gemini-1.5-flash')

TELEGRAM_SEND_URL = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"

# --- 2. DATABASE SETUP ---
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class Member(Base):
    __tablename__ = "members"
    id = Column(Integer, primary_key=True, index=True)
    chat_id = Column(String, unique=True)
    name = Column(String)
    age = Column(Integer)
    income = Column(Float)
    contribution = Column(Float)
    loan_limit = Column(Float)

Base.metadata.create_all(bind=engine)

# --- 3. SACCO LOGIC ---
def calculate_sacco_metrics(age, income):
    # 15% for youth, 12% for mid-age, 10% for seniors
    rate = 0.15 if age < 35 else (0.12 if age <= 50 else 0.10)
    monthly_contribution = income * rate
    loan_limit = (monthly_contribution * 12) * 3 
    return monthly_contribution, loan_limit

# --- 4. AI AGENT ENGINE ---
async def process_gemini_logic(user_input, chat_id, db: Session):
    member = db.query(Member).filter(Member.chat_id == str(chat_id)).first()
    
    # System Instructions
    system_instr = f"""
    You are the SACCO AI Assistant. 
    Rules:
    1. If user is NOT registered, ask for Name, Age, and Monthly Income.
    2. Once you have Name, Age, and Income, output exactly: 'REGISTER: Name=[Name], Age=[Age], Income=[Income]'
    3. If user IS registered, advise on loans: 12% interest rate, limit is 3x their savings.
    Current User Status: {'Registered as ' + member.name if member else 'New User'}
    """

    chat = model.start_chat(history=[])
    full_prompt = f"{system_instr}\n\nUser says: {user_input}"
    response = chat.send_message(full_prompt)
    reply_text = response.text

    # Check for Registration Trigger
    if "REGISTER:" in reply_text:
        try:
            # Simple parsing of Gemini's output
            data_part = reply_text.split("REGISTER:")[1]
            name = data_part.split("Name=")[1].split(",")[0].strip()
            age = int(data_part.split("Age=")[1].split(",")[0].strip())
            income = float(data_part.split("Income=")[1].strip().replace("$",""))
            
            contrib, limit = calculate_sacco_metrics(age, income)
            
            new_member = Member(chat_id=str(chat_id), name=name, age=age, income=income, contribution=contrib, loan_limit=limit)
            db.add(new_member)
            db.commit()
            
            return f"✅ Registration Successful, {name}!\n\nBased on your income of ${income}, your monthly contribution is ${contrib:.2f}.\nYour projected loan limit is ${limit:.2f}. How can I help you today?"
        except Exception as e:
            return "I almost had that! Could you please repeat your Name, Age, and Income clearly?"

    return reply_text

# --- 5. API ENDPOINTS ---
app = FastAPI()

def get_db():
    db = SessionLocal()
    try: yield db
    finally: db.close()

@app.post("/telegram")
async def telegram_webhook(request: Request, db: Session = Depends(get_db)):
    data = await request.json()
    if "message" in data:
        chat_id = data["message"]["chat"]["id"]
        text = data["message"].get("text", "")
        
        # Get AI Response
        ai_reply = await process_gemini_logic(text, chat_id, db)
        
        # Send to Telegram
        async with httpx.AsyncClient() as client:
            await client.post(TELEGRAM_SEND_URL, json={"chat_id": chat_id, "text": ai_reply})
            
    return {"status": "ok"}