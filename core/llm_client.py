"""
PURPOSE: Low-level client for interacting with the OpenRouter API.
CONTEXT: Valis Core Engine / Communication Layer.
COMPONENTS: LLMClient.
PHASE: Phase 5.1 (Model Management)
"""
import os
import json
import logging
from typing import List, Dict, Any, Optional
import urllib.request
import urllib.error

from python_engine.core.types import LLMResponse
from python_engine.core.config_manager import get_dynamic_settings

logger = logging.getLogger(__name__)

class LLMClient:
    """
    A robust client for making requests to the OpenRouter API with built-in resilience.
    """
    def __init__(self, api_key: Optional[str] = None) -> None:
        """
        Initializes the LLMClient with an optional API key.
        """
        settings = get_dynamic_settings()
        self.api_key = api_key or settings.openrouter_api_key
        if not self.api_key:
            logger.warning("OPENROUTER_API_KEY is not set.")

    def chat_completion(
        self, 
        messages: List[Dict[str, str]], 
        model: Optional[str] = None,
        interactive: bool = True
    ) -> LLMResponse:
        """
        Send a chat completion request with an optional fail-fast fallback for interactive use.
        """
        settings = get_dynamic_settings()
        primary_model = model or settings.default_chat_model
        
        try:
            return self._execute_request(messages, primary_model)
        except (urllib.error.HTTPError, Exception) as e:
            # Detect retryable errors: 429 (Rate Limit), 500+ (Server Error)
            is_retryable = False
            if isinstance(e, urllib.error.HTTPError) and (e.code == 429 or e.code >= 500):
                is_retryable = True
            elif "timeout" in str(e).lower():
                is_retryable = True

            if interactive and is_retryable and settings.router_fallback_model:
                logger.warning(f"Primary model '{primary_model}' failed with {e}. Switching to Fail-Fast fallback: {settings.router_fallback_model}")
                return self._execute_request(messages, settings.router_fallback_model)
            
            # If not interactive or not retryable, re-raise
            raise

    def _execute_request(self, messages: List[Dict[str, str]], model: str) -> LLMResponse:
        """
        Executes a raw chat completion request against the OpenRouter API.
        
        Args:
            messages: A list of chat messages.
            model: The identifier of the model to use.
            
        Returns:
            The parsed LLMResponse object.
        """
        settings = get_dynamic_settings()
        
        # Enforce free model restriction if configured
        if settings.model_free:
            is_free = False
            if model.endswith(":free"):
                is_free = True
            else:
                from python_engine.core.model_manager import ModelManager
                manager = ModelManager()
                m_info = manager.get_model(model)
                if m_info and m_info.get('is_free'):
                    is_free = True
            
            if not is_free:
                raise ValueError(f"Model '{model}' is not a free model, but MODEL_FREE is enabled.")

        if not self.api_key:
            raise ValueError("Missing OpenRouter API Key")

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://valis.local",
            "X-Title": "VALIS Python Engine"
        }
        
        data = {
            "model": model,
            "messages": messages
        }
        
        req = urllib.request.Request(
            settings.openrouter_base_url,
            data=json.dumps(data).encode('utf-8'),
            headers=headers,
            method="POST"
        )
        
        try:
            with urllib.request.urlopen(req, timeout=30) as response:
                result = json.loads(response.read().decode('utf-8'))
                choice = result['choices'][0]
                content = choice['message']['content']
                usage = result.get('usage', {})
                
                return LLMResponse(
                    content=content, usage=usage,
                    metadata={"model": model, "id": result.get("id")}
                )
        except urllib.error.HTTPError as e:
            logger.error(f"LLM Request failed for {model}: {e.code} - {e.reason}")
            raise
        except Exception as e:
            logger.error(f"LLM Client Unexpected Error for {model}: {e}")
            raise
