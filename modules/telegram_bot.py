import asyncio
import sys
import os
import json
import logging
from pathlib import Path
from datetime import datetime
from telegram.ext import Application, CommandHandler, MessageHandler, filters
from telegram import Update
from modules.memory import BotMemory
from telegram.ext import ContextTypes

bot_memory = BotMemory()

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Добавляем путь к корневой папке для импорта config
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import config

# Импортируем крипто-модуль
try:
    from modules.crypto_analyzer import scan_and_analyze_crypto, get_btc_analysis, get_eth_analysis, CryptoAnalyzer
    CRYPTO_AVAILABLE = True
    print("✅ Crypto module loaded successfully")
except ImportError as e:
    print(f"⚠️ Crypto module not available: {e}")
    CRYPTO_AVAILABLE = False

# Импортируем Llama курс-модуль
try:
    from modules.course_analyzer_llama import (
        scan_courses_command,
        list_courses_command,
        analyze_course_command
    )
    COURSE_ANALYZER_AVAILABLE = True
    print("✅ Llama course analyzer loaded successfully")
except ImportError as e:
    print(f"⚠️ Llama course analyzer not available: {e}")
    COURSE_ANALYZER_AVAILABLE = False

# Проверяем наличие токена
if not config.TELEGRAM_TOKEN:
    raise ValueError("TELEGRAM_TOKEN не указан в config.py! Пожалуйста, добавьте токен бота.")

BOT_TOKEN = config.TELEGRAM_TOKEN
CHAT_ID = config.TELEGRAM_CHAT_ID

# Обработчики команд
async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик команды /start"""
    await update.message.reply_text(
        '🤖 **AI Center Bot**\n\n'
        'Привет! Я бот для автоматизации Raspberry Pi с интеграцией NAS хранилища.\n\n'
        '📁 **NAS хранилище:** `/mnt/nas`\n'
        '🔧 **Доступные команды:** /help\n\n'
        '💡 *Проект с открытым исходным кодом*',
        parse_mode='Markdown'
    )

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик команды /help"""
    help_text = (
        "📚 **Доступные команды:**\n\n"
        "**Основные:**\n"
        "/start - приветствие\n"
        "/help - эта справка\n"
        "/status - статус системы\n"
        "/paths - показать пути к хранилищам\n"
        "/disk - информация о диске\n"
        "/uptime - время работы системы\n"
    )
    
    if CRYPTO_AVAILABLE:
        help_text += (
            "\n**📊 Крипто-анализ:**\n"
            "/crypto - полный анализ рынка\n"
            "/btc - анализ Bitcoin\n"
            "/eth - анализ Ethereum\n"
            "/rsi <символ> - RSI для монеты (BTC, ETH, BNB, SOL, ADA)\n"
        )
    
    if COURSE_ANALYZER_AVAILABLE:
        help_text += (
            "\n**🦙 Llama AI Анализ курсов:**\n"
            "/llamascan - AI анализ всех новых курсов\n"
            "/llamalist - список проанализированных курсов\n"
            "/llamacourse <название> - получить AI анализ курса\n"
            "/llamaanalyze <название> - принудительный AI анализ\n"
            "\n**🧠 Память и поиск:**\n"
            "/memory <курс> - показать историю анализов курса\n"
            "/search <запрос> - поиск по всем анализам\n"
            "/recent - последние 10 диалогов\n"
            "\n**🧪 Тестирование:**\n"
            "/testlang <текст> - проверить определение языка\n"
        )
    
    await update.message.reply_text(help_text, parse_mode='Markdown')

async def ai_question_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработка свободных вопросов через Llama"""
    user_id = str(update.effective_user.id)
    question = update.message.text
    
    # Сохраняем в память
    bot_memory.add_message(user_id, question, is_bot=False)
    
    # Получаем контекст
    context_info = bot_memory.get_context_for_llm(user_id)
    
    # Отправляем запрос в Llama
    analyzer = LlamaCourseAnalyzer()
    prompt = f"""Answer this question based on the course knowledge:

Context from previous conversations:
{context_info}

Question: {question}

Answer concisely and helpfully:"""
    
    response = await analyzer.query_llama(prompt)
    
    # Сохраняем ответ
    bot_memory.add_message(user_id, response, is_bot=True)
    
    await update.message.reply_text(response)


async def memory_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show memory for a course"""
    user_id = str(update.effective_user.id)
    memory = BotMemory()
    
    if not context.args:
        await update.message.reply_text("Использование: /memory <название курса>")
        return
    
    course_name = ' '.join(context.args)
    analyses = memory.get_course_memory(course_name)
    
    if not analyses:
        await update.message.reply_text(f"Нет сохраненных анализов для '{course_name}'")
        return
    
    text = f"🧠 **История анализов: {course_name}**\n\n"
    for i, analysis in enumerate(analyses[-3:], 1):  # Последние 3
        date = analysis.get('analysis_date', '')[:10]
        text += f"{i}. 📅 {date}\n"
        if 'summary' in analysis:
            text += f"   {analysis['summary'][:100]}...\n"
    
    await update.message.reply_text(text, parse_mode='Markdown')

async def search_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Search through all analyses"""
    memory = BotMemory()
    
    if not context.args:
        await update.message.reply_text("Использование: /search <запрос>")
        return
    
    query = ' '.join(context.args)
    results = memory.search_courses(query)
    
    if not results:
        await update.message.reply_text(f"Ничего не найдено по запросу '{query}'")
        return
    
    text = f"🔍 **Результаты поиска: '{query}'**\n\n"
    for result in results[:5]:
        text += f"• **{result['course']}**\n"
        if 'summary' in result['analysis']:
            text += f"  {result['analysis']['summary'][:100]}...\n"
    
    await update.message.reply_text(text, parse_mode='Markdown')

async def recent_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show recent conversations"""
    user_id = str(update.effective_user.id)
    memory = BotMemory()
    
    history = memory.get_conversation_history(user_id, limit=10)
    
    if not history:
        await update.message.reply_text("Нет истории диалогов")
        return
    
    text = "📋 **Последние сообщения:**\n\n"
    for msg in history[-5:]:  # Последние 5
        role = "👤 Вы" if not msg['is_bot'] else "🤖 Бот"
        text += f"{role}: {msg['text'][:50]}...\n"
        text += f"   🕐 {msg['timestamp'][:16]}\n\n"
    
    await update.message.reply_text(text, parse_mode='Markdown')

async def status_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик команды /status"""
    try:
        import psutil
        
        cpu = psutil.cpu_percent(interval=1)
        memory = psutil.virtual_memory()
        disk = psutil.disk_usage('/')
        
        # Проверка монтирования NAS
        nas_mounted = os.path.ismount(config.NAS_BASE)
        
        status_text = (
            f"📊 **Статус Raspberry Pi**\n\n"
            f"💻 **CPU:** {cpu}%\n"
            f"🧠 **RAM:** {memory.percent}% ({memory.used//1024//1024}MB / {memory.total//1024//1024}MB)\n"
            f"💾 **Диск:** {disk.percent}% ({disk.used//1024//1024//1024}GB / {disk.total//1024//1024//1024}GB)\n"
            f"📁 **NAS:** {'✅ Подключен' if nas_mounted else '❌ Не подключен'}"
        )
        await update.message.reply_text(status_text, parse_mode='Markdown')
    except ImportError:
        await update.message.reply_text("⚠️ Установите psutil: `pip install psutil`", parse_mode='Markdown')
    except Exception as e:
        await update.message.reply_text(f"❌ Ошибка получения статуса: {e}")

async def paths_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик команды /paths - показать все настроенные пути"""
    paths_text = (
        "📂 **Настроенные пути хранения:**\n\n"
        f"📁 **NAS Base:** `{config.NAS_BASE}`\n"
        f"📚 **Курсы:** `{config.COURSES_PATH}`\n"
    )
    
    # Добавляем крипто-пути если они есть в config
    if hasattr(config, 'CRYPTO_DATA_PATH'):
        paths_text += f"📊 **Crypto Data:** `{config.CRYPTO_DATA_PATH}`\n"
    if hasattr(config, 'CRYPTO_INDICATORS_PATH'):
        paths_text += f"📈 **Crypto Indicators:** `{config.CRYPTO_INDICATORS_PATH}`\n"
    
    await update.message.reply_text(paths_text, parse_mode='Markdown')

async def disk_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик команды /disk - информация о диске"""
    try:
        import shutil
        
        # Корневая ФС
        root = shutil.disk_usage('/')
        root_total = root.total // (1024**3)
        root_used = root.used // (1024**3)
        root_free = root.free // (1024**3)
        root_percent = (root.used / root.total) * 100
        
        disk_text = f"💾 **Диск (корневой):**\n"
        disk_text += f"  Всего: {root_total} GB\n"
        disk_text += f"  Использовано: {root_used} GB ({root_percent:.1f}%)\n"
        disk_text += f"  Свободно: {root_free} GB\n\n"
        
        # Информация о NAS, если смонтирован
        if os.path.ismount(config.NAS_BASE):
            try:
                nas = shutil.disk_usage(config.NAS_BASE)
                nas_total = nas.total // (1024**3)
                nas_used = nas.used // (1024**3)
                nas_free = nas.free // (1024**3)
                nas_percent = (nas.used / nas.total) * 100
                
                disk_text += f"📁 **NAS ({config.NAS_BASE}):**\n"
                disk_text += f"  Всего: {nas_total} GB\n"
                disk_text += f"  Использовано: {nas_used} GB ({nas_percent:.1f}%)\n"
                disk_text += f"  Свободно: {nas_free} GB"
            except:
                disk_text += f"❌ Не удалось получить информацию о NAS"
        else:
            disk_text += f"❌ NAS не смонтирован: {config.NAS_BASE}"
            
        await update.message.reply_text(disk_text, parse_mode='Markdown')
    except Exception as e:
        await update.message.reply_text(f"❌ Ошибка получения информации о диске: {e}")

async def uptime_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик команды /uptime - время работы системы"""
    try:
        with open('/proc/uptime', 'r') as f:
            uptime_seconds = float(f.readline().split()[0])
            
        days = int(uptime_seconds // 86400)
        hours = int((uptime_seconds % 86400) // 3600)
        minutes = int((uptime_seconds % 3600) // 60)
        
        uptime_text = f"⏱ **Время работы системы:**\n"
        if days > 0:
            uptime_text += f"  {days} дн, {hours} ч, {minutes} мин"
        else:
            uptime_text += f"  {hours} ч, {minutes} мин"
            
        await update.message.reply_text(uptime_text, parse_mode='Markdown')
    except:
        await update.message.reply_text("❌ Не удалось получить время работы")

# Крипто-команды (только если модуль доступен)
# Крипто-команды (только если модуль доступен)
if CRYPTO_AVAILABLE:
    async def crypto_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Get full crypto market summary"""
        await update.message.reply_text("🔍 Анализирую крипторынок...")
        
        try:
            analyzer = CryptoAnalyzer()
            summary = analyzer.get_market_summary()
            await update.message.reply_text(summary, parse_mode='Markdown')
        except Exception as e:
            await update.message.reply_text(f"❌ Ошибка анализа: {e}")

    async def btc_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Get BTC analysis"""
        await update.message.reply_text("🔍 Анализирую Bitcoin...")
        try:
            analyzer = CryptoAnalyzer()
            analysis = analyzer.get_btc_analysis()
            await update.message.reply_text(analysis, parse_mode='Markdown')
        except Exception as e:
            await update.message.reply_text(f"❌ Ошибка: {e}")

    async def eth_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Get ETH analysis"""
        await update.message.reply_text("🔍 Анализирую Ethereum...")
        try:
            analyzer = CryptoAnalyzer()
            analysis = analyzer.get_eth_analysis()
            await update.message.reply_text(analysis, parse_mode='Markdown')
        except Exception as e:
            await update.message.reply_text(f"❌ Ошибка: {e}")

    async def rsi_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Get RSI for specific symbol"""
        if not context.args:
            await update.message.reply_text(
                "📊 **Использование:** /rsi <символ>\n"
                "Пример: /rsi BTC\n"
                "Доступные символы: BTC, ETH, BNB, SOL, ADA",
                parse_mode='Markdown'
            )
            return
        
        symbol = context.args[0].upper()
        analyzer = CryptoAnalyzer()
        analysis = analyzer.get_rsi(symbol)
        await update.message.reply_text(analysis, parse_mode='Markdown')
        
async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик обычных сообщений"""
    # Получаем информацию о пользователе
    user = update.effective_user
    user_id = str(user.id) if user else str(update.effective_chat.id)
    text = update.message.text
    
    logger.info(f"📨 Сообщение от {user_id[:5] if user_id else 'unknown'}: {text[:50]}...")
    
    # Игнорируем команды (они начинаются с /)
    if text.startswith('/'):
        return
    
    # Сохраняем информацию о пользователе
    try:
        if user:
            bot_memory.update_user(
                user_id=user_id,
                username=user.username,
                first_name=user.first_name,
                last_name=user.last_name
            )
    except Exception as e:
        logger.error(f"⚠️ Ошибка сохранения пользователя: {e}")
    
    # Сохраняем сообщение пользователя в память
    try:
        bot_memory.add_message(user_id, text, is_bot=False)
    except Exception as e:
        logger.error(f"⚠️ Ошибка сохранения в память: {e}")
    
    # Показываем, что бот печатает
    await update.message.chat.send_action(action="typing")
    
    # Получаем контекст из памяти
    context_info = ""
    try:
        context_info = bot_memory.get_context_for_llm(user_id)
        if context_info:
            logger.info(f"🧠 Контекст найден: {len(context_info)} символов")
    except Exception as e:
        logger.error(f"⚠️ Ошибка получения контекста: {e}")
    
    # Проверяем, может это вопрос о криптовалюте
    crypto_keywords = ['биткоин', 'bitcoin', 'btc', 'эфир', 'ethereum', 'eth', 'крипт', 'crypto', 'цена']
    
    if any(keyword in text.lower() for keyword in crypto_keywords):
        try:
            if 'btc' in text.lower() or 'биткоин' in text.lower() or 'bitcoin' in text.lower():
                from modules.crypto_analyzer import get_btc_analysis
                response = await get_btc_analysis()
            elif 'eth' in text.lower() or 'эфир' in text.lower() or 'ethereum' in text.lower():
                from modules.crypto_analyzer import get_eth_analysis
                response = await get_eth_analysis()
            else:
                from modules.crypto_analyzer import scan_and_analyze_crypto
                response = await scan_and_analyze_crypto()
            
            # Сохраняем ответ в память
            try:
                bot_memory.add_message(user_id, response, is_bot=True)
            except:
                pass
            
            await update.message.reply_text(response, parse_mode='Markdown')
            return
        except Exception as e:
            logger.error(f"❌ Ошибка крипто: {e}")
    
    # Для остальных вопросов используем AI
    try:
        from modules.course_analyzer_llama import LlamaCourseAnalyzer
        
        # Создаем анализатор
        analyzer = LlamaCourseAnalyzer(model="gemma2:2b")
        
        # Проверяем доступность модели
        if not hasattr(analyzer, 'ollama_available') or not analyzer.ollama_available:
            # Пробуем переинициализировать
            logger.warning("⚠️ Ollama не доступна, пробуем переподключение...")
            analyzer = LlamaCourseAnalyzer(model="gemma2:2b")
        
        if hasattr(analyzer, 'ollama_available') and analyzer.ollama_available:
            # Формируем промпт с контекстом
            if context_info:
                full_prompt = f"{context_info}\n\nCurrent question: {text}"
            else:
                full_prompt = text
            
            # Добавляем таймаут на всю операцию
            try:
                response = await asyncio.wait_for(
                    analyzer.query_llama(full_prompt),
                    timeout=45  # Общий таймаут 45 секунд
                )
                
                # Если ответ пустой, пробуем еще раз
                if not response or len(response) < 5:
                    logger.warning("⚠️ Пустой ответ, пробуем еще раз")
                    response = await asyncio.wait_for(
                        analyzer.query_llama(text),
                        timeout=30
                    )
                
            except asyncio.TimeoutError:
                # Определяем язык для сообщения об ошибке
                is_russian = any(char in text.lower() for char in ['а','б','в','г','д','е','ё','ж','з','и','й','к','л','м','н','о','п','р','с','т','у','ф','х','ц','ч','ш','щ','ъ','ы','ь','э','ю','я'])
                if is_russian:
                    response = "⚠️ Превышено время ожидания. Попробуйте задать вопрос короче."
                else:
                    response = "⚠️ Timeout. Please try a shorter question."
        else:
            logger.error("❌ Ollama не доступна")
            response = "⚠️ AI модель не доступна. Попробуйте позже."
        
    except ImportError as e:
        logger.error(f"❌ Ошибка импорта AI: {e}")
        response = "❌ Модуль AI не загружен. Используйте /help для списка команд."
    except Exception as e:
        logger.error(f"❌ Ошибка AI: {e}")
        # Определяем язык для сообщения об ошибке
        is_russian = any(char in text.lower() for char in ['а','б','в','г','д','е','ё','ж','з','и','й','к','л','м','н','о','п','р','с','т','у','ф','х','ц','ч','ш','щ','ъ','ы','ь','э','ю','я'])
        if is_russian:
            response = "❌ Извините, произошла ошибка. Попробуйте еще раз."
        else:
            response = "❌ Sorry, an error occurred. Please try again."
    
    # Сохраняем ответ в память
    try:
        bot_memory.add_message(user_id, response, is_bot=True)
    except Exception as e:
        logger.error(f"⚠️ Ошибка сохранения ответа: {e}")
    
    # Отправляем ответ
    await update.message.reply_text(response)
async def test_lang_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Тестовая команда для проверки языка"""
    if not context.args:
        await update.message.reply_text(
            "Использование: /testlang <текст>\n"
            "Пример: /testlang Hello, how are you?"
        )
        return
    
    text = ' '.join(context.args)
    
    # Определяем язык
    is_russian = any(char in text.lower() for char in ['а','б','в','г','д','е','ё','ж','з','и','й','к','л','м','н','о','п','р','с','т','у','ф','х','ц','ч','ш','щ','ъ','ы','ь','э','ю','я'])
    
    response = f"📊 **Анализ текста:**\n"
    response += f"Текст: {text}\n"
    response += f"Язык: {'🇷🇺 Русский' if is_russian else '🇬🇧 Английский'}\n\n"
    
    # Отправляем в AI для теста
    try:
        from modules.course_analyzer_llama import LlamaCourseAnalyzer
        analyzer = LlamaCourseAnalyzer()
        
        await update.message.chat.send_action(action="typing")
        
        ai_response = await analyzer.query_llama(text)
        response += f"**Ответ AI:**\n{ai_response}"
        
    except Exception as e:
        response += f"❌ Ошибка AI: {e}"
    
    await update.message.reply_text(response, parse_mode='Markdown')

async def start_bot_async():
    """Асинхронный запуск бота"""
    print(f"🤖 Запуск Telegram бота...")
    print(f"🧠 Memory system initialized")
    print(f"🔑 Токен: {BOT_TOKEN[:8]}...{BOT_TOKEN[-8:]}")
    print(f"📊 Crypto module available: {CRYPTO_AVAILABLE}")
    print(f"🦙 Llama course module available: {COURSE_ANALYZER_AVAILABLE}")
    
    try:
        # Создаем приложение
        application = Application.builder().token(BOT_TOKEN).build()
        
        # Добавляем основные обработчики команд
        application.add_handler(CommandHandler('start', start_command))
        application.add_handler(CommandHandler('help', help_command))
        application.add_handler(CommandHandler('status', status_command))
        application.add_handler(CommandHandler('paths', paths_command))
        application.add_handler(CommandHandler('disk', disk_command))
        application.add_handler(CommandHandler('uptime', uptime_command))
        application.add_handler(CommandHandler('testlang', test_lang_command))
        application.add_handler(CommandHandler('testai', test_ai_command))
        
        # Добавляем крипто-команды если доступны
        if CRYPTO_AVAILABLE:
            application.add_handler(CommandHandler('crypto', crypto_command))
            application.add_handler(CommandHandler('btc', btc_command))
            application.add_handler(CommandHandler('eth', eth_command))
            print("✅ Crypto commands registered")

        # Добавляем Llama курс-команды если доступны
        if COURSE_ANALYZER_AVAILABLE:
            application.add_handler(CommandHandler('llamascan', scan_courses_command))
            application.add_handler(CommandHandler('llamalist', list_courses_command))
            application.add_handler(CommandHandler('llamaanalyze', analyze_course_command))
            print("✅ Llama course commands registered")

        # Обработчик текстовых сообщений
        application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
        application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, ai_question_handler))
        
        # Инициализация и запуск
        await application.initialize()
        await application.start()
        await application.updater.start_polling()
        
        print("✅ Бот успешно запущен и готов к работе!")
        
        # Держим бота работающим
        while True:
            await asyncio.sleep(1)
            
    except Exception as e:
        print(f"❌ Ошибка запуска бота: {e}")
        raise
    finally:
        # Остановка при завершении
        if 'application' in locals():
            await application.updater.stop()
            await application.stop()
            await application.shutdown()

async def crypto_question_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Специальный обработчик для вопросов о криптовалютах"""
    text = update.message.text.lower()
    
    if "биткоин" in text or "bitcoin" in text or "btc" in text:
        # Используем существующий крипто-модуль
        try:
            from modules.crypto_analyzer import get_btc_analysis
            response = await get_btc_analysis()
            await update.message.reply_text(response, parse_mode='Markdown')
            return True
        except:
            pass
    
    elif "эфир" in text or "ethereum" in text or "eth" in text:
        try:
            from modules.crypto_analyzer import get_eth_analysis
            response = await get_eth_analysis()
            await update.message.reply_text(response, parse_mode='Markdown')
            return True
        except:
            pass
    
    return False

async def test_ai_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Тестовая команда для проверки AI"""
    await update.message.reply_text("🔄 Тестирую подключение к AI...")
    
    try:
        from modules.course_analyzer_llama import LlamaCourseAnalyzer
        
        analyzer = LlamaCourseAnalyzer(model="gemma2:2b")
        
        if analyzer.ollama_available:
            await update.message.reply_text("✅ AI модель доступна!")
            
            # Тестовый запрос
            test_prompt = "Say 'Hello' in one word"
            response = await analyzer.query_llama(test_prompt)
            
            await update.message.reply_text(f"✅ Тестовый ответ: {response}")
        else:
            await update.message.reply_text("❌ AI модель НЕ доступна")
            
    except Exception as e:
        await update.message.reply_text(f"❌ Ошибка: {e}")

# Для обратной совместимости с синхронным кодом
def start_bot():
    """Синхронная версия для запуска в потоке"""
    asyncio.run(start_bot_async())
