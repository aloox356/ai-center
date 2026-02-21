"""
SQLite Memory System for Bot
Stores conversation history in local SQLite database (avoiding NAS locking issues)
"""

import json
import os
import sqlite3
import time
import logging
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any, Optional
from contextlib import contextmanager

import config

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class BotMemory:
    """SQLite-based memory system with local storage to avoid locking issues"""
    
    def __init__(self):
        # Используем локальный путь для SQLite (избегаем NAS блокировок)
        self.memory_dir = getattr(config, 'SQLITE_PATH', '/home/pi/ai-center/data/bot_memory')
        os.makedirs(self.memory_dir, exist_ok=True)
        
        # Путь к базе данных SQLite
        self.db_path = f"{self.memory_dir}/bot_memory.db"
        
        logger.info(f"🧠 Initializing SQLite Memory: {self.db_path}")
        
        # Создаем базу данных
        self._init_database()
        
        logger.info("✅ SQLite Memory initialized successfully")
    
    def _init_database(self):
        """Initialize database with proper settings"""
        try:
            # Подключаемся с правильными параметрами
            conn = sqlite3.connect(self.db_path, timeout=30)
            
            # Важные PRAGMA для избежания блокировок
            conn.execute("PRAGMA journal_mode=WAL")  # Write-Ahead Logging
            conn.execute("PRAGMA synchronous=NORMAL")  # Баланс скорости и надежности
            conn.execute("PRAGMA cache_size=-2000")  # Кэш 2MB
            conn.execute("PRAGMA foreign_keys=ON")
            conn.execute("PRAGMA locking_mode=NORMAL")
            conn.execute("PRAGMA busy_timeout=5000")  # Таймаут при блокировке 5 секунд
            
            cursor = conn.cursor()
            
            # Таблица для пользователей
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS users (
                    user_id TEXT PRIMARY KEY,
                    username TEXT,
                    first_name TEXT,
                    last_name TEXT,
                    first_seen TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    last_seen TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # Таблица для сообщений
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id TEXT NOT NULL,
                    message TEXT NOT NULL,
                    is_bot BOOLEAN DEFAULT 0,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # Индексы
            cursor.execute('''
                CREATE INDEX IF NOT EXISTS idx_messages_user_id 
                ON messages(user_id)
            ''')
            
            cursor.execute('''
                CREATE INDEX IF NOT EXISTS idx_messages_timestamp 
                ON messages(timestamp)
            ''')
            
            conn.commit()
            conn.close()
            
            logger.info("✅ Database tables created successfully")
            
            # Проверяем, что база работает
            self._test_connection()
            
        except Exception as e:
            logger.error(f"❌ Error creating database: {e}")
            raise
    
    def _test_connection(self):
        """Test database connection"""
        try:
            conn = sqlite3.connect(self.db_path, timeout=30)
            conn.execute("SELECT 1")
            conn.close()
            logger.info("✅ Database connection test successful")
        except Exception as e:
            logger.error(f"❌ Database connection test failed: {e}")
            raise
    
    @contextmanager
    def get_db_connection(self):
        """Context manager for database connections"""
        conn = None
        try:
            conn = sqlite3.connect(
                self.db_path, 
                timeout=30,
                isolation_level=None  # Автокоммит
            )
            conn.row_factory = sqlite3.Row
            
            # Настройки для каждого соединения
            conn.execute("PRAGMA journal_mode=WAL")
            conn.execute("PRAGMA synchronous=NORMAL")
            conn.execute("PRAGMA busy_timeout=5000")
            
            yield conn
            
        except sqlite3.Error as e:
            logger.error(f"❌ Database error: {e}")
            if conn:
                conn.rollback()
            raise
        finally:
            if conn:
                conn.close()
    
    # ========== User Management ==========
    
    def update_user(self, user_id: str, username: str = None, 
                    first_name: str = None, last_name: str = None):
        """Update or insert user information"""
        try:
            with self.get_db_connection() as conn:
                cursor = conn.cursor()
                
                cursor.execute('''
                    INSERT INTO users (user_id, username, first_name, last_name, last_seen)
                    VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP)
                    ON CONFLICT(user_id) DO UPDATE SET
                        last_seen = CURRENT_TIMESTAMP,
                        username = COALESCE(EXCLUDED.username, username),
                        first_name = COALESCE(EXCLUDED.first_name, first_name),
                        last_name = COALESCE(EXCLUDED.last_name, last_name)
                ''', (user_id, username, first_name, last_name))
                
                conn.commit()
                
        except Exception as e:
            logger.error(f"⚠️ Error updating user: {e}")
    
    # ========== Message Management ==========
    
    def add_message(self, user_id: str, message: str, is_bot: bool = False):
        """Add a message to conversation history"""
        try:
            with self.get_db_connection() as conn:
                cursor = conn.cursor()
                
                cursor.execute('''
                    INSERT INTO messages (user_id, message, is_bot)
                    VALUES (?, ?, ?)
                ''', (user_id, message, is_bot))
                
                # Ограничиваем количество сообщений на пользователя
                cursor.execute('''
                    DELETE FROM messages 
                    WHERE user_id = ? AND id NOT IN (
                        SELECT id FROM messages 
                        WHERE user_id = ? 
                        ORDER BY timestamp DESC 
                        LIMIT 100
                    )
                ''', (user_id, user_id))
                
                conn.commit()
                
        except Exception as e:
            logger.error(f"⚠️ Error saving message: {e}")
    
    def get_conversation_history(self, user_id: str, limit: int = 10) -> List[Dict]:
        """Get recent conversation history for a user"""
        try:
            with self.get_db_connection() as conn:
                cursor = conn.cursor()
                
                cursor.execute('''
                    SELECT message, is_bot, timestamp 
                    FROM messages 
                    WHERE user_id = ? 
                    ORDER BY timestamp DESC 
                    LIMIT ?
                ''', (user_id, limit))
                
                results = cursor.fetchall()
                
                history = []
                for row in results:
                    history.append({
                        'text': row['message'],
                        'is_bot': bool(row['is_bot']),
                        'timestamp': row['timestamp']
                    })
                
                return list(reversed(history))  # Хронологический порядок
                
        except Exception as e:
            logger.error(f"⚠️ Error getting history: {e}")
            return []
    
    def get_context_for_llm(self, user_id: str, limit: int = 5) -> str:
        """Get context for LLM prompt"""
        history = self.get_conversation_history(user_id, limit)
        
        if not history:
            return ""
        
        context = ["Previous conversation:"]
        for msg in history:
            role = "User" if not msg['is_bot'] else "Assistant"
            context.append(f"{role}: {msg['text'][:200]}")
        
        return "\n".join(context)

    def search_messages(self, user_id: str, query: str) -> List[Dict]:
        """
        Search through user's messages for a specific query
        """
        try:
            with self.get_db_connection() as conn:
                cursor = conn.cursor()
                
                # Поиск по сообщениям пользователя
                cursor.execute('''
                    SELECT message, is_bot, timestamp 
                    FROM messages 
                    WHERE user_id = ? AND message LIKE ? 
                    ORDER BY timestamp DESC 
                    LIMIT 20
                ''', (user_id, f'%{query}%'))
                
                results = cursor.fetchall()
                
                search_results = []
                for row in results:
                    # Подсвечиваем найденное слово в контексте
                    message = row['message']
                    context = self._get_search_context(message, query)
                    
                    search_results.append({
                        'text': message,
                        'context': context,
                        'is_bot': bool(row['is_bot']),
                        'timestamp': row['timestamp']
                    })
                
                return search_results
                
        except Exception as e:
            logger.error(f"⚠️ Error searching messages: {e}")
            return []

def _get_search_context(self, text: str, query: str, context_chars: int = 50) -> str:
    """
    Extract context around the search term
    """
    query_lower = query.lower()
    text_lower = text.lower()
    
    # Находим позицию запроса в тексте
    pos = text_lower.find(query_lower)
    if pos == -1:
        return text[:100] + "..."
    
    # Вычисляем начало и конец контекста
    start = max(0, pos - context_chars)
    end = min(len(text), pos + len(query) + context_chars)
    
    # Добавляем многоточия, если нужно
    prefix = "..." if start > 0 else ""
    suffix = "..." if end < len(text) else ""
    
    return f"{prefix}{text[start:end]}{suffix}"

def get_recent_conversations(self, user_id: str, limit: int = 10) -> List[Dict]:
    """
    Get recent conversations with summary
    """
    try:
        with self.get_db_connection() as conn:
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT 
                    DATE(timestamp) as date,
                    COUNT(*) as message_count,
                    SUM(CASE WHEN is_bot = 0 THEN 1 ELSE 0 END) as user_msgs,
                    SUM(CASE WHEN is_bot = 1 THEN 1 ELSE 0 END) as bot_msgs,
                    MIN(timestamp) as first_msg,
                    MAX(timestamp) as last_msg
                FROM messages 
                WHERE user_id = ?
                GROUP BY DATE(timestamp)
                ORDER BY date DESC
                LIMIT ?
            ''', (user_id, limit))
            
            results = cursor.fetchall()
            
            conversations = []
            for row in results:
                conversations.append({
                    'date': row['date'],
                    'total_messages': row['message_count'],
                    'user_messages': row['user_msgs'],
                    'bot_messages': row['bot_msgs'],
                    'first_message': row['first_msg'],
                    'last_message': row['last_msg']
                })
            
            return conversations
            
    except Exception as e:
        logger.error(f"⚠️ Error getting recent conversations: {e}")
        return []

def search_all_users(self, query: str, limit: int = 50) -> List[Dict]:
    """
    Search across all users (admin function)
    """
    try:
        with self.get_db_connection() as conn:
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT 
                    m.user_id,
                    u.username,
                    u.first_name,
                    u.last_name,
                    m.message,
                    m.is_bot,
                    m.timestamp
                FROM messages m
                LEFT JOIN users u ON m.user_id = u.user_id
                WHERE m.message LIKE ?
                ORDER BY m.timestamp DESC
                LIMIT ?
            ''', (f'%{query}%', limit))
            
            results = cursor.fetchall()
            
            search_results = []
            for row in results:
                search_results.append({
                    'user_id': row['user_id'],
                    'username': row['username'],
                    'name': f"{row['first_name'] or ''} {row['last_name'] or ''}".strip(),
                    'message': row['message'],
                    'is_bot': bool(row['is_bot']),
                    'timestamp': row['timestamp']
                })
            
            return search_results
            
    except Exception as e:
        logger.error(f"⚠️ Error searching all users: {e}")
        return []
    
    def search_messages(self, user_id: str, query: str) -> List[Dict]:
        """Search through user's messages"""
        try:
            with self.get_db_connection() as conn:
                cursor = conn.cursor()
                
                cursor.execute('''
                    SELECT message, is_bot, timestamp 
                    FROM messages 
                    WHERE user_id = ? AND message LIKE ? 
                    ORDER BY timestamp DESC 
                    LIMIT 20
                ''', (user_id, f'%{query}%'))
                
                results = cursor.fetchall()
                
                search_results = []
                for row in results:
                    search_results.append({
                        'text': row['message'],
                        'is_bot': bool(row['is_bot']),
                        'timestamp': row['timestamp']
                    })
                
                return search_results
                
        except Exception as e:
            logger.error(f"⚠️ Error searching messages: {e}")
            return []
    
    # ========== Statistics ==========
    
    def get_user_stats(self, user_id: str) -> Dict:
        """Get statistics for a user"""
        try:
            with self.get_db_connection() as conn:
                cursor = conn.cursor()
                
                cursor.execute('''
                    SELECT 
                        COUNT(*) as total_messages,
                        SUM(CASE WHEN is_bot = 0 THEN 1 ELSE 0 END) as user_messages,
                        SUM(CASE WHEN is_bot = 1 THEN 1 ELSE 0 END) as bot_messages,
                        MIN(timestamp) as first_message,
                        MAX(timestamp) as last_message
                    FROM messages 
                    WHERE user_id = ?
                ''', (user_id,))
                
                row = cursor.fetchone()
                
                if row:
                    return {
                        'total_messages': row['total_messages'] or 0,
                        'user_messages': row['user_messages'] or 0,
                        'bot_messages': row['bot_messages'] or 0,
                        'first_message': row['first_message'],
                        'last_message': row['last_message']
                    }
                
                return {}
                
        except Exception as e:
            logger.error(f"⚠️ Error getting stats: {e}")
            return {}


# JSON версия для NAS (если нужно хранить на NAS)
class BotMemoryNAS:
    """JSON-based memory for NAS storage (no locking issues)"""
    
    def __init__(self):
        self.memory_dir = f"{config.NAS_BASE}/bot_memory"
        os.makedirs(self.memory_dir, exist_ok=True)
        self.conversations_file = f"{self.memory_dir}/conversations.json"
        self.conversations = self._load_json(self.conversations_file, {})
        logger.info(f"🧠 JSON Memory initialized on NAS: {self.memory_dir}")
    
    def _load_json(self, file_path: str, default: Any) -> Any:
        if os.path.exists(file_path):
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except:
                return default
        return default
    
    def _save_json(self, file_path: str, data: Any):
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
    
    def add_message(self, user_id: str, message: str, is_bot: bool = False):
        if user_id not in self.conversations:
            self.conversations[user_id] = []
        
        self.conversations[user_id].append({
            'text': message,
            'is_bot': is_bot,
            'timestamp': datetime.now().isoformat()
        })
        
        if len(self.conversations[user_id]) > 20:
            self.conversations[user_id] = self.conversations[user_id][-20:]
        
        self._save_json(self.conversations_file, self.conversations)
    
    def get_conversation_history(self, user_id: str, limit: int = 5) -> List[Dict]:
        return self.conversations.get(user_id, [])[-limit:]
    
    def get_context_for_llm(self, user_id: str, limit: int = 5) -> str:
        history = self.get_conversation_history(user_id, limit)
        
        if not history:
            return ""
        
        context = ["Previous conversation:"]
        for msg in history:
            role = "User" if not msg['is_bot'] else "Assistant"
            context.append(f"{role}: {msg['text'][:200]}")
        
        return "\n".join(context)