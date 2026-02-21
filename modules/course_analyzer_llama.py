"""
Course Analyzer with Llama - Specialized for marked transcripts
Optimized for transcripts with --- section markers
"""

import os
import sys
import json
import re
import asyncio
import aiohttp
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Any
import traceback
import subprocess
from telegram import Update
from telegram.ext import ContextTypes
from modules.memory import BotMemory
from collections import defaultdict
import hashlib
import time
from datetime import datetime, timedelta

# Добавляем путь к корневой папке для импорта config
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import config

# Создаем необходимые директории
os.makedirs(config.COURSES_PATH, exist_ok=True)
os.makedirs(f"{config.COURSES_PATH}/transcripts", exist_ok=True)
os.makedirs(f"{config.COURSES_PATH}/analysis", exist_ok=True)


class LlamaCourseAnalyzer:
    """
    Course analyzer using Llama via Ollama
    Specialized for transcripts with --- section markers
    """
    CACHE_SIZE = 100
    CACHE_TTL_SECONDS = 3600  # 1 час
    
    def __init__(self, model: str = "gemma2:2b"):
        self.model = model
        self.ollama_url = "http://127.0.0.1:11434/api/generate"
        self.ollama_available = False
        
        # Кэш с временными метками
        self.response_cache = {}  # key -> (timestamp, value)
        self.cache_keys = []
        
        # ... остальной код ...
    
    def _get_cache_key(self, text: str) -> str:
        import hashlib
        return hashlib.md5(text.lower().encode()).hexdigest()
    
    def _get_from_cache(self, key: str):
        """Получает значение из кэша, проверяя TTL"""
        if key in self.response_cache:
            timestamp, value = self.response_cache[key]
            if datetime.now().timestamp() - timestamp < self.CACHE_TTL_SECONDS:
                return value
            else:
                # Удаляем устаревшую запись
                del self.response_cache[key]
                if key in self.cache_keys:
                    self.cache_keys.remove(key)
        return None
    
    def _add_to_cache(self, key: str, value: str):
        """Добавляет в кэш с временной меткой"""
        self.response_cache[key] = (datetime.now().timestamp(), value)
        self.cache_keys.append(key)
        
        # Очистка старых записей
        while len(self.cache_keys) > self.CACHE_SIZE:
            oldest_key = self.cache_keys.pop(0)
            if oldest_key in self.response_cache:
                del self.response_cache[oldest_key]

    def __init__(self, model: str = "gemma2:2b"):
        """
        Initialize Llama analyzer
        """
        self.model = model
        self.ollama_url = "http://127.0.0.1:11434/api/generate"
        self.ollama_available = False
        
        # Кэш для ответов
        self.response_cache = {}
        self.cache_keys = []
        
        print(f"\n{'='*50}")
        print(f"🦙 Инициализация LlamaCourseAnalyzer")
        print(f"📊 Модель: {model}")
        print(f"🔍 Текущая директория: {os.getcwd()}")
        print(f"👤 Пользователь: {os.environ.get('USER', 'unknown')}")
        print(f"{'='*50}\n")
        
        # Директории
        self.transcripts_dir = f"{config.COURSES_PATH}/transcripts"
        self.analysis_dir = f"{config.COURSES_PATH}/analysis"
        
        # Создаем директории
        os.makedirs(self.transcripts_dir, exist_ok=True)
        os.makedirs(self.analysis_dir, exist_ok=True)
        
        # Проверяем Ollama
        self._check_ollama_sync()
        
    async def query_llama(self, prompt: str) -> str:
        # Проверяем кэш с учетом TTL
        cache_key = self._get_cache_key(prompt)
        cached = self._get_from_cache(cache_key)
        if cached:
            print(f"⚡ Ответ из кэша (TTL) для: {prompt[:30]}...")
            return cached
        
        # ... получение ответа от модели ...
        
        # Сохраняем в кэш
        self._add_to_cache(cache_key, final_answer)
        return final_answer
    
    def __init__(self, model: str = "gemma2:2b"):
        """
        Initialize Llama analyzer
        Args:
            model: Ollama model to use (gemma2:2b рекомендуется для Pi 4)
        """
        self.model = model
        self.ollama_url = "http://localhost:11434/api/generate"
        self.ollama_available = False
        
        # Директории
        self.transcripts_dir = f"{config.COURSES_PATH}/transcripts"
        self.analysis_dir = f"{config.COURSES_PATH}/analysis"
        
        # Создаем директории
        os.makedirs(self.transcripts_dir, exist_ok=True)
        os.makedirs(self.analysis_dir, exist_ok=True)
        
        # Проверяем Ollama
        self._check_ollama_sync()
    
    def _check_ollama_sync(self):
        """Синхронная проверка Ollama"""
        try:
            result = subprocess.run(
                ["ollama", "list"],
                capture_output=True,
                text=True,
                timeout=5
            )
            if result.returncode == 0:
                print(f"✅ Ollama found")
                if self.model in result.stdout:
                    print(f"✅ Model {self.model} is available")
                else:
                    print(f"⚠️ Model {self.model} not found. Run: ollama pull {self.model}")
                self.ollama_available = True
            else:
                print("⚠️ Ollama not responding")
                self.ollama_available = False
        except FileNotFoundError:
            print("⚠️ Ollama not installed. Install with: curl -fsSL https://ollama.com/install.sh | sh")
            self.ollama_available = False
        except Exception as e:
            print(f"⚠️ Ollama check failed: {e}")
            self.ollama_available = False
    
    async def ensure_ollama(self) -> bool:
        """Убедиться что Ollama доступна"""
        return self.ollama_available

    async def answer_question(self, question: str, context: str = "") -> str:
        """
        Ответ на общий вопрос через Llama
        """
        prompt = f"""Ты - полезный AI ассистент. Ответь на вопрос пользователя.

    Контекст: {context}

    Вопрос: {question}

    Ответ (на русском языке, кратко и по делу):"""
    
        return await self.query_llama(prompt)
    
    async def query_llama(self, prompt: str) -> str:
        """Query Gemma2 via Ollama API с улучшенной обработкой"""
        if not self.ollama_available:
            return "⚠️ AI модель не доступна. Попробуйте позже."
    
        # Определяем язык запроса
        is_russian = any(char in prompt.lower() for char in ['а','б','в','г','д','е','ё','ж','з','и','й','к','л','м','н','о','п','р','с','т','у','ф','х','ц','ч','ш','щ','ъ','ы','ь','э','ю','я'])
    
        # Увеличиваем таймаут для сложных запросов
        timeout = 60 if is_russian else 45  # Для русских запросов даем больше времени
    
        try:
            # Определяем системный промпт в зависимости от языка
            if is_russian:
                system_prompt = """Ты - полезный AI ассистент. 
    Отвечай на том языке, на котором задан вопрос.
    Будь дружелюбным и точным. Отвечай кратко (2-3 предложения)."""
            else:
                system_prompt = """You are a helpful AI assistant.
    Answer in the same language as the question.
    Be friendly and accurate. Keep answers brief (2-3 sentences)."""
        
            # Упрощенный промпт для быстрого ответа
            full_prompt = f"{prompt}\n\nBrief answer:"
        
            payload = {
                "model": self.model,
                "prompt": full_prompt,
                "system": system_prompt,
                "stream": False,
                "options": {
                    "temperature": 0.3,
                    "num_predict": 150,  # Уменьшаем длину ответа
                    "top_k": 40,
                    "top_p": 0.9,
                    "stop": ["\n\n", "User:", "Question:"]  # Останавливаемся раньше
                }
            }
        
            async with aiohttp.ClientSession() as session:
                async with session.post(self.ollama_url, json=payload, timeout=timeout) as response:
                    if response.status == 200:
                        result = await response.json()
                        answer = result.get("response", "").strip()
                    
                        # Очищаем ответ от лишнего
                        if answer:
                            # Берем только первую часть ответа
                            lines = answer.split('\n')
                            clean_answer = []
                            for line in lines:
                                line = line.strip()
                                if line and not line.startswith(('User', 'Question', 'AI', 'Assistant')):
                                    clean_answer.append(line)
                        
                            if clean_answer:
                                return ' '.join(clean_answer[:2])  # Возвращаем первые 2 строки
                            else:
                                return lines[0][:200] if lines else "OK"
                    
                        return "OK"
                    else:
                        return f"⚠️ Ошибка API: {response.status}"
                    
        except asyncio.TimeoutError:
            # При таймауте даем простой ответ
            if is_russian:
                return "⚠️ Запрос занял слишком много времени. Попробуйте задать вопрос короче."
            else:
                return "⚠️ Request timeout. Please try a shorter question."
        except Exception as e:
            print(f"❌ Ollama error: {e}")
            if is_russian:
                return "⚠️ Произошла ошибка. Попробуйте еще раз."
            else:
                return "⚠️ An error occurred. Please try again."

    def extract_sections(self, text: str) -> List[Dict]:
        """
        Extract sections based on --- markers
        Returns list of sections with title and content
        """
        sections = []
        
        # Разделяем по маркерам ---
        parts = re.split(r'\n---\s*(.*?)\s*---\n', text)
        
        # Первая часть (до первого маркера) - вступление
        if parts and parts[0].strip():
            sections.append({
                'title': 'Introduction',
                'content': parts[0].strip(),
                'type': 'intro'
            })
        
        # Остальные части - секции с заголовками
        for i in range(1, len(parts) - 1, 2):
            if i + 1 < len(parts):
                title = parts[i].strip()
                content = parts[i + 1].strip()
                if title and content:
                    sections.append({
                        'title': title,
                        'content': content,
                        'type': 'section'
                    })
        
        return sections
    
    async def analyze_section(self, section: Dict, index: int) -> Dict:
        """
        Analyze a single section with Llama
        """
        content = section['content']
        
        # Берем начало секции
        if len(content) > 800:
            content = content[:800] + "..."
        
        prompt = f"""Analyze this course section and extract key information:

SECTION TITLE: {section['title']}

CONTENT:
{content}

Extract:
1. MAIN TOPIC: What is this section about? (1 sentence)
2. KEY POINTS: List the 2-3 most important points
3. COMMANDS: Any commands or code mentioned (if none, say "None")
4. EXAMPLE: Any practical example mentioned (if none, say "None")

Format your answer exactly like this:
TOPIC: ...
POINTS: 
• ...
• ...
COMMANDS: ...
EXAMPLE: ...
"""
        
        response = await self.query_llama(prompt)
        
        # Парсим ответ
        result = {
            'index': index,
            'title': section['title'],
            'topic': '',
            'key_points': [],
            'commands': [],
            'example': ''
        }
        
        lines = response.split('\n')
        current_section = ''
        
        for line in lines:
            line = line.strip()
            if line.startswith('TOPIC:'):
                result['topic'] = line.replace('TOPIC:', '').strip()
            elif line.startswith('POINTS:'):
                current_section = 'points'
            elif line.startswith('COMMANDS:'):
                result['commands'] = [line.replace('COMMANDS:', '').strip()]
                current_section = 'commands'
            elif line.startswith('EXAMPLE:'):
                result['example'] = line.replace('EXAMPLE:', '').strip()
                current_section = 'example'
            elif line.startswith('•') and current_section == 'points':
                point = line.strip('• ').strip()
                if point:
                    result['key_points'].append(point)
        
        return result
    
    async def analyze_transcript(self, file_path: str) -> Dict:
        """
        Main method to analyze a transcript file
        """
        print(f"\n📖 Analyzing: {file_path}")
        
        # Read file
        with open(file_path, 'r', encoding='utf-8') as f:
            text = f.read()
        
        # Extract sections
        sections = self.extract_sections(text)
        print(f"📑 Found {len(sections)} sections")
        
        # Analyze each section
        analyzed_sections = []
        for i, section in enumerate(sections):
            print(f"  📝 Analyzing section {i+1}/{len(sections)}: {section['title'][:30]}...")
            analysis = await self.analyze_section(section, i+1)
            analyzed_sections.append(analysis)
        
        # Compile results
        course_name = Path(file_path).stem.replace('_', ' ').replace('-', ' ')
        
        result = {
            'course_name': course_name,
            'analysis_date': datetime.now().isoformat(),
            'model': self.model,
            'total_sections': len(analyzed_sections),
            'sections': analyzed_sections,
            'file': str(file_path)
        }
        
        # Save result
        self._save_analysis(result)
        
        return result
    
    def _save_analysis(self, analysis: Dict):
        """Save analysis to JSON file"""
        clean_name = re.sub(r'[^\w\s-]', '', analysis['course_name'])
        clean_name = re.sub(r'[-\s]+', '_', clean_name).strip('_')
        timestamp = datetime.now().strftime('%Y%m%d_%H%M')
        
        filename = f"{self.analysis_dir}/{clean_name}_{timestamp}.json"
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(analysis, f, indent=2, ensure_ascii=False)
        
        print(f"✅ Analysis saved: {filename}")
        return filename
    
    async def scan_and_analyze(self, force: bool = False) -> List[Dict]:
        """
        Scan for new transcripts and analyze them
        """
        print(f"\n🔍 Scanning for new transcripts...")
        
        # Find all transcript files
        files = []
        for ext in ['*.txt', '*.vtt', '*.srt']:
            files.extend(Path(self.transcripts_dir).glob(ext))
        
        files = [f for f in files if not f.name.startswith('._')]
        print(f"📄 Found {len(files)} transcript files")
        
        results = []
        
        for file in files:
            # Check if already analyzed
            existing = list(Path(self.analysis_dir).glob(f"{file.stem}*.json"))
            
            if force or not existing:
                print(f"\n🆕 Analyzing: {file.name}")
                try:
                    result = await self.analyze_transcript(str(file))
                    results.append(result)
                except Exception as e:
                    print(f"❌ Error: {e}")
                    traceback.print_exc()
            else:
                print(f"⏭️ Already analyzed: {file.name}")
        
        return results
    
    def list_analyses(self) -> List[Dict]:
        """List all completed analyses"""
        analyses = []
        
        for file in Path(self.analysis_dir).glob("*.json"):
            try:
                with open(file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                
                analyses.append({
                    'name': data.get('course_name', file.stem),
                    'date': data.get('analysis_date', ''),
                    'sections': data.get('total_sections', 0),
                    'file': str(file)
                })
            except:
                pass
        
        analyses.sort(key=lambda x: x['date'], reverse=True)
        return analyses
    
    def format_for_telegram(self, analysis: Dict) -> str:
        """Format analysis for Telegram message"""
        
        text = f"📚 **{analysis['course_name']}**\n\n"
        text += f"📊 **Found {analysis['total_sections']} sections**\n\n"
        
        for section in analysis['sections'][:5]:  # Show first 5 sections
            text += f"**📌 {section['index']}. {section['title']}**\n"
            
            if section.get('topic'):
                text += f"📝 *Topic:* {section['topic']}\n"
            
            if section.get('key_points'):
                text += "🔑 *Key Points:*\n"
                for point in section['key_points'][:2]:
                    text += f"  • {point}\n"
            
            if section.get('commands') and section['commands'] != ['None']:
                text += f"💻 *Commands:* {', '.join(section['commands'])}\n"
            
            text += "\n"
        
        if analysis['total_sections'] > 5:
            text += f"... and {analysis['total_sections'] - 5} more sections\n"
        
        return text


# ==================== TELEGRAM FUNCTIONS ====================

async def scan_courses_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = str(update.effective_user.id)
    memory = BotMemory()
    
    await update.message.reply_text("🦙 Запускаю Llama анализ курсов...")
    
    analyzer = LlamaCourseAnalyzer(model="gemma2:2b")
    results = await analyzer.scan_and_analyze()
    
    if results:
        # Сохраняем результаты в память
        for result in results:
            memory.save_course_analysis(result['course_name'], result)
        
        text = f"✅ **Analysis Complete!**\n\n"
        text += f"Analyzed {len(results)} courses:\n"
        for r in results:
            text += f"• {r['course_name']} ({r['total_sections']} sections)\n"
    else:
        text = "📚 No new courses to analyze."
    
    await update.message.reply_text(text, parse_mode='Markdown')

async def course_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Get course analysis"""
    if not context.args:
        await update.message.reply_text(
            "❌ Usage: /llamacourse <course name>\n"
            "Example: /llamacourse udemy"
        )
        return
    
    course_name = ' '.join(context.args)
    await update.message.reply_text(f"🔍 Looking for: {course_name}...")
    
    analyzer = LlamaCourseAnalyzer()
    analyses = analyzer.list_analyses()
    
    matches = [a for a in analyses if course_name.lower() in a['name'].lower()]
    
    if not matches:
        await update.message.reply_text(f"❌ Course '{course_name}' not found.")
        return
    
    try:
        with open(matches[0]['file'], 'r') as f:
            data = json.load(f)
        
        text = analyzer.format_for_telegram(data)
        await update.message.reply_text(text, parse_mode='Markdown')
        
    except Exception as e:
        await update.message.reply_text(f"❌ Error loading course: {e}")

async def list_courses_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """List all analyzed courses"""
    analyzer = LlamaCourseAnalyzer()
    analyses = analyzer.list_analyses()
    
    if not analyses:
        await update.message.reply_text("📚 No courses analyzed yet. Use /llamascan")
        return
    
    text = "📚 **Analyzed Courses**\n\n"
    for a in analyses[:10]:
        date = a['date'][:10] if a['date'] else 'Unknown'
        text += f"• **{a['name']}**\n"
        text += f"  📅 {date} | 📑 {a['sections']} sections\n"
    
    await update.message.reply_text(text, parse_mode='Markdown')

async def analyze_course_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Force analyze a specific course"""
    if not context.args:
        await update.message.reply_text("❌ Usage: /llamaanalyze <filename>")
        return
    
    filename = ' '.join(context.args)
    await update.message.reply_text(f"🦙 Analyzing {filename}...")
    
    analyzer = LlamaCourseAnalyzer()
    
    # Find file
    files = list(Path(analyzer.transcripts_dir).glob(f"*{filename}*.txt"))
    
    if not files:
        await update.message.reply_text(f"❌ File '{filename}' not found.")
        return
    
    try:
        result = await analyzer.analyze_transcript(str(files[0]))
        text = f"✅ Analysis complete!\n\n{analyzer.format_for_telegram(result)}"
        await update.message.reply_text(text, parse_mode='Markdown')
    except Exception as e:
        await update.message.reply_text(f"❌ Error: {e}")

# For scheduler
async def scan_courses_scheduled():
    """Version without parameters for scheduler"""
    analyzer = LlamaCourseAnalyzer()
    await analyzer.scan_and_analyze()
    return "Scheduled scan complete"