"""
PURPOSE: Decision logic for choosing between fast heuristics and smart LLM-based routing.
CONTEXT: Valis Core Engine / Orchestration Layer.
COMPONENTS: HeuristicClassifier, DecisionPipeline.
PHASE: Phase 5.1 (Model Management)
"""
import logging
import re
import time
from typing import Dict, Any, Optional

from python_engine.core.types import AgentMode
from python_engine.core.llm_client import LLMClient
from python_engine.core.config_manager import get_dynamic_settings
from python_engine.core.telemetry import get_tracker

logger = logging.getLogger(__name__)


class HeuristicClassifier:
    """
    Fast, deterministic classifier using pattern matching and keyword detection.
    Falls back to LLM for ambiguous cases.
    """
    
    # Compiled regexes for performance
    QUESTION_WORDS_REGEX = re.compile(
        r'^(wer|was|wie|warum|wann|wo|erkläre|erzähl|who|what|how|why|when|where|explain|tell|translate|summarize)\b',
        re.IGNORECASE
    )
    PATH_REGEX = re.compile(r'(/|\\|\.\/|\.\.\/)')
    FILE_EXTENSION_REGEX = re.compile(
        r'\b\w+\.(py|js|json|md|csv|txt|yml|yaml|sh|sql|log|xml|html|css|ts|tsx|jsx|rs|go|java|cpp|c|h)\b'
    )
    URL_REGEX = re.compile(r'https?://')
    
    # Hard technical keywords (language-independent)
    TECH_KEYWORDS = {
        'git', 'docker', 'kubernetes', 'k8s', 'pip', 'npm', 'brew', 'apt', 'yum',
        'grep', 'curl', 'wget', 'ssh', 'rsync', 'sed', 'awk',
        'sql', 'database', 'db', 'postgresql', 'mysql', 'mongodb',
        'pytest', 'jest', 'mocha', 'unittest',
        'bash', 'shell', 'zsh', 'powershell',
        'localhost', 'port', 'nginx', 'apache'
    }
    
    # Code block action keywords
    CODE_ACTION_KEYWORDS = {
        'run', 'exec', 'execute', 'test', 'fix', 'deploy', 'build', 'compile',
        'ausführen', 'testen', 'beheben', 'korrigieren', 'reparieren'
    }
    
    # Multi-step indicators
    MULTISTEP_PHRASES = [
        'and then', 'after that', 'next', 'also', 'first', 'then',
        'dann', 'danach', 'zuerst'
    ]
    
    def rule_1_simple_questions(self, prompt: str) -> Optional[AgentMode]:
        """
        Rule 1: Detects safe, conversational questions.
        
        Args:
            prompt: User input to evaluate.
            
        Returns:
            EXECUTION mode if conversational, otherwise None.
        """
        prompt_lower = prompt.lower()
        
        # Check if starts with question word
        if not self.QUESTION_WORDS_REGEX.match(prompt):
            return None
        
        # Check for path separators (but allow decimal points like "2.5")
        if self.PATH_REGEX.search(prompt):
            return None
        
        # If it starts with a question word and has no paths, it's conversational
        return AgentMode.EXECUTION
    
    def rule_2_technical_indicators(self, prompt: str) -> Optional[AgentMode]:
        """
        Rule 2: Detects technical indicators like paths, file extensions, and URLs.
        
        Args:
            prompt: User input to evaluate.
            
        Returns:
            PLANNING mode if technical indicators found, otherwise None.
        """
        # Check for paths
        if self.PATH_REGEX.search(prompt):
            return AgentMode.PLANNING
        
        # Check for file extensions (with word boundaries to avoid "Satzende.")
        if self.FILE_EXTENSION_REGEX.search(prompt):
            return AgentMode.PLANNING
        
        # Check for URLs
        if self.URL_REGEX.search(prompt):
            return AgentMode.PLANNING
        
        return None
    
    def rule_3_technical_keywords(self, prompt: str) -> Optional[AgentMode]:
        """
        Rule 3: Hard technical keywords (git, docker, etc.).
        Returns PLANNING if found.
        """
        prompt_lower = prompt.lower()
        
        if any(keyword in prompt_lower for keyword in self.TECH_KEYWORDS):
            return AgentMode.PLANNING
        
        return None
    
    def rule_4_code_block_intent(self, prompt: str) -> Optional[AgentMode]:
        """
        Rule 4: Code block intent detection.
        Code block + action keyword -> PLANNING (execute code)
        Code block without action -> EXECUTION (explain code)
        """
        if '```' not in prompt:
            return None
        
        prompt_lower = prompt.lower()
        has_action = any(keyword in prompt_lower for keyword in self.CODE_ACTION_KEYWORDS)
        
        if has_action:
            return AgentMode.PLANNING
        else:
            return AgentMode.EXECUTION
    
    def rule_5_multistep_indicators(self, prompt: str) -> Optional[AgentMode]:
        """
        Rule 5: Multi-step task indicators.
        Returns PLANNING if detected.
        """
        prompt_lower = prompt.lower()
        
        if any(phrase in prompt_lower for phrase in self.MULTISTEP_PHRASES):
            return AgentMode.PLANNING
        
        return None
    
    def classify(self, prompt: str) -> tuple[Optional[AgentMode], Optional[str]]:
        """
        Runs all heuristic rules sequentially.
        
        Args:
            prompt: User input to evaluate.
            
        Returns:
            A tuple of (AgentMode, decision_rule_name).
        """
        rules = [
            ("rule_1_simple_questions", self.rule_1_simple_questions),
            ("rule_2_technical_indicators", self.rule_2_technical_indicators),
            ("rule_3_technical_keywords", self.rule_3_technical_keywords),
            ("rule_4_code_block_intent", self.rule_4_code_block_intent),
            ("rule_5_multistep_indicators", self.rule_5_multistep_indicators),
        ]
        
        for rule_name, rule_func in rules:
            result = rule_func(prompt)
            if result is not None:
                logger.debug(f"Decision: {result.value} via {rule_name}")
                return result, rule_name
        
        # No heuristic matched
        return None, None


class DecisionPipeline:
    """
    Orchestrates the decision process between heuristics and LLM fallback.
    """
    def __init__(self, llm_client: LLMClient, enable_telemetry: bool = True) -> None:
        """
        Initializes the DecisionPipeline.
        """
        self.llm = llm_client
        self.heuristic_classifier = HeuristicClassifier()
        self.enable_telemetry = enable_telemetry

    def decide_mode(self, prompt: str) -> AgentMode:
        """
        Decide whether to verify/plan (loop) or just execute (simple).
        Uses heuristics first, falls back to LLM for ambiguous cases.
        """
        start_time = time.time()
        decision_path = None
        llm_called = False
        
        # Try heuristic classification first
        heuristic_result, heuristic_path = self.heuristic_classifier.classify(prompt)
        
        if heuristic_result is not None:
            decision = heuristic_result
            decision_path = heuristic_path
        else:
            # Fallback to LLM for ambiguous cases
            logger.debug("No heuristic match, using LLM fallback")
            decision_path = "rule_6_llm_fallback"
            llm_called = True
            
            settings = get_dynamic_settings()
            messages = [
                {"role": "system", "content": "You are a classifier."},
                {"role": "user", "content": settings.fallback_classification_prompt.format(prompt=prompt)}
            ]
            
            try:
                response = self.llm.chat_completion(messages=messages, model=settings.router_fallback_model)
                decision_text = response.content.strip().upper()
                usage = response.usage
                model_used = settings.router_fallback_model
                
                if "AGENT" in decision_text:
                    decision = AgentMode.PLANNING
                else:
                    decision = AgentMode.EXECUTION
                    
                logger.debug(f"Decision: {decision.value} via {decision_path}")
                    
            except Exception as e:
                logger.warning(f"LLM fallback failed, defaulting to PLANNING (safer): {e}")
                decision = AgentMode.PLANNING
                usage = None
                model_used = None
        
        # Record telemetry
        duration_ms = (time.time() - start_time) * 1000
        if self.enable_telemetry:
            try:
                tracker = get_tracker()
                tracker.record_decision(
                    prompt=prompt,
                    decision=decision,
                    decision_path=decision_path or "unknown",
                    duration_ms=duration_ms,
                    llm_called=llm_called,
                    model_used=model_used if llm_called else None,
                    usage=usage if llm_called else None
                )
            except Exception as e:
                logger.warning(f"Failed to record telemetry: {e}")
        
        return decision
