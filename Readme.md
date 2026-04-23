# SACCO AI Agent (Gemini + Telegram)

An AI-powered Telegram chatbot that serves as a virtual SACCO (Savings and Credit Cooperative Organization) assistant. It uses Google Gemini AI to conversationally onboard new members and provide personalized loan advisory.

---

## How It Works

### Architecture Flow

```
User ──► Telegram ──► FastAPI Webhook ──► Gemini AI ──► Response
                          │                                │
                          └──── SQLite Database ◄──────────┘
```

1. **User sends a message** on Telegram to the SACCO bot.
2. **Telegram forwards** the message to the FastAPI `/telegram` webhook endpoint.
3. **Gemini AI processes** the message with context about the user's registration status.
4. **If the user is new**, the AI conversationally collects their **Name**, **Age**, and **Monthly Income**, then registers them in the database.
5. **If the user is registered**, the AI provides personalized **loan advice** based on their savings profile.
6. **The response** is sent back to the user via the Telegram API.

### SACCO Logic

| Age Group       | Contribution Rate | Loan Limit               |
|-----------------|-------------------|---------------------------|
| Youth (< 35)    | 15% of income     | 3× annual contributions   |
| Mid-age (35–50) | 12% of income     | 3× annual contributions   |
| Senior (> 50)   | 10% of income     | 3× annual contributions   |

**Example:** A 28-year-old earning $5,000/month → $750/month contribution → $27,000 loan limit.

### Features

- **Conversational Registration** — The AI naturally guides new users through the signup process.
- **Auto Contribution Calculation** — Monthly contributions are calculated based on age and income.
- **Loan Limit Estimation** — Projected loan limits based on 3× annual savings.
- **Loan Advisory** — Registered members receive advice on loans at a 12% interest rate.

---

## Tech Stack

| Component       | Technology                     |
|-----------------|--------------------------------|
| AI Engine       | Google Gemini 1.5 Flash        |
| Bot Interface   | Telegram Bot API (webhook)     |
| Backend         | FastAPI                        |
| Database        | SQLite via SQLAlchemy          |
| HTTP Client     | httpx                          |

---

## Setup

### 1. Get API Keys

1. **Gemini:** Get a free key at [AI Studio](https://aistudio.google.com/).
2. **Telegram:** Message [@BotFather](https://t.me/botfather) on Telegram to create a bot and get a token.

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure Environment Variables

Copy the example environment file and fill in your keys:

```bash
cp .env.example .env
```

Then edit `.env` with your actual credentials:

```env
GEMINI_API_KEY=your_actual_gemini_key
TELEGRAM_TOKEN=your_actual_telegram_token
DATABASE_URL=sqlite:///./sacco_gemini.db
```

> ⚠️ **Never commit `.env` to version control.** It is already included in `.gitignore`.

### 4. Run the Server

```bash
uvicorn main:app --reload
```

### 5. Set the Telegram Webhook

Point Telegram to your server (use [ngrok](https://ngrok.com/) for local development):

```bash
# Start ngrok
ngrok http 8000

# Set the webhook (replace with your ngrok URL)
curl "https://api.telegram.org/bot<YOUR_TOKEN>/setWebhook?url=https://<YOUR_NGROK_URL>/telegram"
```

---

## Project Structure

```
Sacco-AI/
├── main.py              # Application entry point (API, AI logic, DB models)
├── requirements.txt     # Python dependencies
├── .env.example         # Template for environment variables (safe to commit)
├── .env                 # Your actual secrets (git-ignored)
├── .gitignore           # Prevents secrets and artifacts from being committed
├── sacco_gemini.db      # SQLite database (auto-created, git-ignored)
└── Readme.md
```

---

## Security

- **API keys and tokens** are loaded from a `.env` file using `python-dotenv` — never hardcoded in source.
- **`.gitignore`** blocks `.env`, `*.db`, and Python cache files from being committed.
- **`.env.example`** is provided as a safe-to-commit template for collaborators.
- The app raises an error on startup if required environment variables are missing.