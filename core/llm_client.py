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
import httpx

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
        
        # Use a persistent client for connection pooling
        self.client = httpx.Client(timeout=60.0)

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
        except (httpx.HTTPStatusError, httpx.RequestError, Exception) as e:
            # Detect retryable errors: 429 (Rate Limit), 500+ (Server Error)
            is_retryable = False
            if isinstance(e, httpx.HTTPStatusError):
                if e.response.status_code == 429 or e.response.status_code >= 500:
                    is_retryable = True
            elif isinstance(e, httpx.TimeoutException):
                is_retryable = True

            if interactive and is_retryable and settings.router_fallback_model:
                logger.warning(f"Primary model '{primary_model}' failed with {e}. Switching to Fail-Fast fallback: {settings.router_fallback_model}")
                return self._execute_request(messages, settings.router_fallback_model)
            
            # If not interactive or not retryable, re-raise
            raise

    def _execute_request(self, messages: List[Dict[str, str]], model: str) -> LLMResponse:
        """
        Executes a raw chat completion request against the OpenRouter API with retries.
        """
        settings = get_dynamic_settings()
        
        # Enforce free model restriction
        if settings.model_free:
            is_free = model.endswith(":free")
            if not is_free:
                from python_engine.core.model_manager import ModelManager
                m_info = ModelManager().get_model(model)
                is_free = m_info and m_info.get('is_free')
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
        
        payload = {"model": model, "messages": messages}
        
        max_retries = settings.sync_retry_limit # e.g. 3
        backoff = settings.sync_backoff_factor # e.g. 2.0
        
        for attempt in range(max_retries + 1):
            try:
                response = self.client.post(
                    settings.openrouter_base_url,
                    json=payload,
                    headers=headers
                )
                response.raise_for_status()
                result = response.json()
                
                if 'choices' not in result:
                    logger.error(f"OpenRouter Response missing 'choices': {json.dumps(result)}")
                    # If it's a known transient error, we allow retry
                    if attempt < max_retries:
                        raise httpx.RequestError("Incomplete response, retrying...")
                    raise ValueError("Incomplete API response (missing 'choices')")

                choice = result['choices'][0]
                content = choice['message']['content']
                return LLMResponse(
                    content=content, usage=result.get('usage', {}),
                    metadata={"model": model, "id": result.get("id")}
                )

            except (httpx.HTTPStatusError, httpx.RequestError, ValueError) as e:
                # Decide if we should retry
                is_transient = True
                if isinstance(e, httpx.HTTPStatusError):
                    # Only retry 429, 404 (Provider issues), 5xx
                    if e.response.status_code not in [404, 429, 500, 502, 503, 504]:
                        is_transient = False
                
                if attempt < max_retries and is_transient:
                    wait_time = backoff ** (attempt + 1)
                    logger.warning(f"LLM Request failed (Attempt {attempt+1}/{max_retries+1}): {e}. Retrying in {wait_time}s...")
                    import time
                    time.sleep(wait_time)
                    continue
                else:
                    logger.error(f"LLM Client permanently failed for {model}: {e}")
                    raise
        
        raise ValueError("Max retries exceeded")
