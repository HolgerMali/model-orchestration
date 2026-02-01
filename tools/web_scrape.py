"""
PURPOSE: Tool for scraping text content from websites.
CONTEXT: Valis Core Engine / Tools Layer.
COMPONENTS: WebScrapeTool.
PHASE: Phase 5.1 (Model Management)
"""
import logging
import httpx
from typing import Dict, Any
from urllib.parse import urlparse
from bs4 import BeautifulSoup

from python_engine.tools.base import AgentTool
from python_engine.core.config import settings

logger = logging.getLogger(__name__) 

class WebScrapeTool(AgentTool):
    name = "web_scrape"
    description = "Extract text content from a webpage URL. Checks allowed/blocked domains."

    def execute(self, url: str) -> str:
        """
        Fetches and scrapes text from a URL.
        """
        try:
            # 1. Parse Domain
            parsed = urlparse(url)
            domain = parsed.netloc.split(':')[0] # Remove port
            
            # 2. Security Check
            if not settings.is_domain_allowed(domain):
                logger.warning(f"Blocked web access to {domain}")
                return f"Error: Access to domain '{domain}' is not allowed by configuration."
            
            # 3. Fetch
            logger.info(f"Scraping {url}...")
            with httpx.Client(timeout=10.0, follow_redirects=True) as client:
                response = client.get(url)
                response.raise_for_status()
                
                # 4. Parse HTML
                soup = BeautifulSoup(response.text, 'html.parser')
                
                # Remove scripts and styles
                for script in soup(["script", "style", "nav", "footer"]):
                    script.extract()
                    
                text = soup.get_text()
                
                # Clean whitespace
                lines = (line.strip() for line in text.splitlines())
                chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
                clean_text = '\n'.join(chunk for chunk in chunks if chunk)
                
                # Limit length
                MAX_CHARS = 10000
                if len(clean_text) > MAX_CHARS:
                    clean_text = clean_text[:MAX_CHARS] + "\n... (Content Truncated)"
                    
                return f"Title: {soup.title.string if soup.title else 'No Title'}\n\n{clean_text}"

        except httpx.RequestError as e:
            return f"Error fetching URL: {e}"
        except Exception as e:
            logger.error(f"Scraping failed: {e}")
            return f"Error scraping: {e}"

    @classmethod
    def get_definition(cls) -> Dict[str, Any]:
        return {
            "name": cls.name,
            "description": cls.description,
            "parameters": {
                "type": "object",
                "properties": {
                    "url": {
                        "type": "string",
                        "description": "The URL to scrape (http/https)"
                    }
                },
                "required": ["url"]
            }
        }
