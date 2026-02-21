import asyncio
from apscheduler.schedulers.asyncio import AsyncIOScheduler
import sys
import os

# Добавляем путь к корневой папке для импорта config
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import config
from modules.telegram_bot import start_bot_async
from modules.crypto_analyzer import scan_and_analyze_crypto

# Импортируем Llama анализатор для планировщика
try:
    from modules.course_analyzer_llama import scan_courses_scheduled
    COURSE_AVAILABLE = True
    print("✅ Course analyzer loaded for scheduler")
except ImportError as e:
    COURSE_AVAILABLE = False
    print(f"⚠️ Course analyzer not available: {e}")

async def scheduled_jobs():
    """Настройка планировщика задач"""
    scheduler = AsyncIOScheduler()
    
    # Крипто анализ
    scheduler.add_job(scan_and_analyze_crypto, "cron", hour=9, minute=0)  # Каждый день в 9:00
    scheduler.add_job(scan_and_analyze_crypto, "cron", hour=18, minute=0)  # Каждый день в 18:00
    
    # Llama анализ курсов
    if COURSE_AVAILABLE:
        scheduler.add_job(scan_courses_scheduled, "interval", hours=6)  # Каждые 6 часов
        print("📚 Course scanner scheduled")
    
    scheduler.start()
    print("⏰ Планировщик задач запущен")
    return scheduler

async def main():
    print("🚀 Запуск AI Center...")
    print(f"📁 NAS Base: {config.NAS_BASE}")
    
    # Проверка наличия токена
    if not config.TELEGRAM_TOKEN:
        print("❌ ОШИБКА: TELEGRAM_TOKEN не указан в config.py!")
        print("📝 Пожалуйста, добавьте токен бота в файл config.py")
        return
    
    # Запуск планировщика
    scheduler = await scheduled_jobs()
    
    # Запуск бота
    print("🤖 Запуск Telegram бота...")
    bot_task = asyncio.create_task(start_bot_async())
    
    # Ожидание завершения (по Ctrl+C)
    try:
        await bot_task
    except KeyboardInterrupt:
        print("\n🛑 Получен сигнал остановки...")
    finally:
        print("🛑 Остановка планировщика...")
        scheduler.shutdown()
        print("👋 Программа завершена")

if __name__ == "__main__":
    asyncio.run(main())
