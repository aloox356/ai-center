# Base NAS path (persistent storage)
NAS_BASE = "/mnt/nas"
SQLITE_PATH = "/home/pi/ai-center/data/bot_memory"

# Knowledge and data directories stored on NAS
COURSES_PATH = f"{NAS_BASE}/courses"
KNOWLEDGE_DB_PATH = f"{NAS_BASE}/knowledge-db"
LOGS_PATH = f"{NAS_BASE}/logs"
REPORTS_PATH = f"{NAS_BASE}/reports"

# Crypto analysis storage paths
CRYPTO_DATA_PATH = f"{NAS_BASE}/crypto/data"
CRYPTO_INDICATORS_PATH = f"{NAS_BASE}/crypto/indicators"
CRYPTO_SENTIMENT_PATH = f"{NAS_BASE}/crypto/sentiment"

# Additional automation modules storage
JOBS_PATH = f"{NAS_BASE}/jobs"
NEWS_PATH = f"{NAS_BASE}/news"
SUBTITLES_PATH = f"{NAS_BASE}/subtitles"

# Telegram configuration - ВСТАВЬТЕ СВОИ ДАННЫЕ
TELEGRAM_TOKEN = ""  # Токен от @BotFather
TELEGRAM_CHAT_ID = ""  # Опционально: ваш Telegram ID для уведомлений

