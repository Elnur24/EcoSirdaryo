import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Telegram Bot Token (obtain from @BotFather)
BOT_TOKEN = os.getenv("BOT_TOKEN", "")

# Groq API Key (obtain from Groq Console for image analysis)
# If left empty, the bot will use an interactive manual selection fallback
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
GROQ_MODEL = os.getenv("GROQ_MODEL", "qwen/qwen3.6-27b")

# Admin Telegram Chat IDs
ADMIN_IDS = [
    123456789,  # Replace with actual Telegram Admin User IDs
]

# Coin Rewards Configuration
COINS_SHISHA = 5      # Glass
COINS_QOGOZ = 7       # Paper
COINS_PLASTIK = 15    # Plastic
COINS_KONSERVA = 10   # Cans

# Rewards Shop Configuration
REWARDS_SHOP = {
    "kepka": {"name": "🧢 Eko Sirdaryo Kepka", "price": 500},
    "fudbolka": {"name": "👕 Eko Sirdaryo Fudbolka", "price": 700},
    "noutbuk": {"name": "💻 HP Brendidan Noutbuk", "price": 7000},
}

# Daily Eco-Quiz Questions
# Uzbekistan/Sirdaryo context & Ecology
QUIZ_QUESTIONS = [
    {
        "question": "Plastik butilka tabiatda qancha vaqtda parchalanadi?",
        "options": ["50 yil", "100 yil", "450 yil", "10 yil"],
        "correct_index": 2,
        "explanation": "Plastik butilkalar tabiatda parchalanishi uchun taxminan 450 yil vaqt talab etiladi."
    },
    {
        "question": "Sirdaryo viloyatining ma'muriy markazi qaysi shahar?",
        "options": ["Guliston", "Shirin", "Baxt", "Yangiyer"],
        "correct_index": 0,
        "explanation": "Sirdaryo viloyatining ma'muriy markazi Guliston shahridir."
    },
    {
        "question": "Qog'ozni qayta ishlash orqali nimalarni saqlab qolish mumkin?",
        "options": ["Daraxtlarni", "Suvni", "Elektr energiyasini", "Barchasini"],
        "correct_index": 3,
        "explanation": "Qog'ozni qayta ishlash daraxtlarni asrashga, suv va elektr energiyasini tejashga yordam beradi."
    },
    {
        "question": "Qaysi turdagi chiqindi eng ko'p issiqxona gazlariga sabab bo'ladi?",
        "options": ["Oziq-ovqat chiqindilari", "Shisha", "Plastik", "Temir"],
        "correct_index": 0,
        "explanation": "Poligonlarda chiriydigan oziq-ovqat chiqindilari kuchli issiqxona gazi bo'lgan metan ajratadi."
    },
    {
        "question": "Sirdaryo daryosining umumiy uzunligi taxminan qancha?",
        "options": ["1000 km", "2212 km", "3019 km", "500 km"],
        "correct_index": 1,
        "explanation": "Sirdaryo daryosining uzunligi taxminan 2212 kilometrni tashkil etadi."
    }
]
