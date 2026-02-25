# modules/agent_manager.py
class AgentManager:
    """Диспетчер для управления агентами"""
    
    def __init__(self):
        self.agents = {}
        self._load_agents()
    
    def _load_agents(self):
        """Загружает всех доступных агентов"""
        try:
            from modules.crypto_analyzer import CryptoAnalyzer
            self.agents['crypto'] = {
                'name': 'Крипто-аналитик',
                'description': 'Анализирует курс криптовалют',
                'instance': CryptoAnalyzer(),
                'keywords': ['биткоин', 'bitcoin', 'btc', 'эфир', 'ethereum', 'eth']
            }
        except ImportError:
            pass
            
        try:
            from modules.tavily_search import TavilySearcher
            self.agents['search'] = {
                'name': 'Веб-поисковик',
                'description': 'Ищет информацию в интернете',
                'instance': TavilySearcher(),
                'keywords': ['найди', 'поиск', 'новости', 'курс', 'погода']
            }
        except ImportError:
            pass
    
    def get_agent_for_query(self, text: str):
        """Определяет, какой агент лучше подходит для запроса"""
        text_lower = text.lower()
        
        for agent_id, agent_info in self.agents.items():
            if any(keyword in text_lower for keyword in agent_info['keywords']):
                return agent_id, agent_info
        
        return None, None