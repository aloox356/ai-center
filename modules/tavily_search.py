"""
Tavily Search Module
Provides internet search capabilities for the bot
"""

import os
import sys
from typing import Dict, List, Optional
from tavily import TavilyClient

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import config

class TavilySearcher:
    """Internet search using Tavily API"""
    
    def __init__(self):
        self.api_key = config.TAVILY_API_KEY
        if not self.api_key:
            raise ValueError("TAVILY_API_KEY не найден в config.py")
        
        self.client = TavilyClient(api_key=self.api_key)
        print("✅ Tavily client initialized")
    
    async def search(self, query: str, max_results: int = 3) -> str:
        """
        Search the internet and return formatted results
        """
        try:
            # Выполняем поиск
            response = self.client.search(
                query=query,
                search_depth="basic",  # "basic" для быстрых запросов, "advanced" для глубоких
                max_results=max_results,
                include_answer=True,    # Включает краткий ответ на вопрос
                include_raw_content=False
            )
            
            # Форматируем результаты
            result_text = ""
            
            # Добавляем краткий ответ если есть
            if response.get('answer'):
                result_text += f"📌 **Краткий ответ:**\n{response['answer']}\n\n"
            
            # Добавляем результаты поиска
            if response.get('results'):
                result_text += "🔍 **Результаты поиска:**\n"
                for i, r in enumerate(response['results'][:max_results], 1):
                    title = r.get('title', 'Без заголовка')
                    content = r.get('content', '')
                    url = r.get('url', '')
                    
                    result_text += f"\n**{i}. {title}**\n"
                    result_text += f"{content[:300]}...\n"
                    result_text += f"🔗 {url}\n"
            
            return result_text
            
        except Exception as e:
            print(f"❌ Tavily search error: {e}")
            return f"Ошибка поиска: {e}"
    
    async def search_with_context(self, query: str) -> Dict:
        """
        Search and return structured data for LLM context
        """
        try:
            response = self.client.search(
                query=query,
                search_depth="basic",
                max_results=5,
                include_answer=True
            )
            
            # Подготавливаем контекст для LLM
            context = {
                'answer': response.get('answer', ''),
                'sources': []
            }
            
            for r in response.get('results', []):
                context['sources'].append({
                    'title': r.get('title'),
                    'content': r.get('content'),
                    'url': r.get('url')
                })
            
            return context
            
        except Exception as e:
            print(f"❌ Tavily search error: {e}")
            return {'answer': '', 'sources': []}