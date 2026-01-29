"""
PURPOSE: Comprehensive unit tests for heuristic router implementation.
CONTEXT: Valis Core Engine / Testing Layer.
COMPONENTS: TestHeuristicClassifier, TestDecisionPipeline, TestEndToEndScenarios.
PHASE: Phase 5.1 (Model Management)
"""
import pytest
from unittest.mock import Mock, MagicMock

from python_engine.core.pipeline import DecisionPipeline, HeuristicClassifier
from python_engine.core.types import AgentMode
from python_engine.core.llm_client import LLMClient


class TestHeuristicClassifier:
    """Test the HeuristicClassifier rules individually."""
    
    def setup_method(self):
        self.classifier = HeuristicClassifier()
    
    # Rule 1: Simple Questions
    def test_rule1_german_questions(self):
        """Rule 1 should match German question words."""
        result, path = self.classifier.classify("Wie spät ist es?")
        assert result == AgentMode.EXECUTION
        assert path == "rule_1_simple_questions"
        
        result, path = self.classifier.classify("Erkläre mir Quantenphysik.")
        assert result == AgentMode.EXECUTION
        assert path == "rule_1_simple_questions"
    
    def test_rule1_english_questions(self):
        """Rule 1 should match English question words."""
        result, path = self.classifier.classify("What is Python?")
        assert result == AgentMode.EXECUTION
        assert path == "rule_1_simple_questions"
        
        result, path = self.classifier.classify("How does recursion work?")
        assert result == AgentMode.EXECUTION
        assert path == "rule_1_simple_questions"
    
    def test_rule1_decimal_points_allowed(self):
        """Rule 1 should allow decimal points (not file extensions)."""
        result, path = self.classifier.classify("Was ist 2.5 + 3.7?")
        assert result == AgentMode.EXECUTION
        assert path == "rule_1_simple_questions"
    
    def test_rule1_question_with_tech_keyword_accepted(self):
        """Rule 1 should accept questions about technical topics."""
        # "Was ist Git?" SHOULD match Rule 1 - it's asking ABOUT Git, not using it
        result, path = self.classifier.classify("Was ist Git?")
        assert result == AgentMode.EXECUTION
        assert path == "rule_1_simple_questions"
    
    # Rule 2: Technical Indicators
    def test_rule2_file_extensions(self):
        """Rule 2 should match file extensions."""
        result, path = self.classifier.classify("Lies ./data/config.json")
        assert result == AgentMode.PLANNING
        assert path == "rule_2_technical_indicators"
        
        result, path = self.classifier.classify("Read the file main.py")
        assert result == AgentMode.PLANNING
        assert path == "rule_2_technical_indicators"
        
        result, path = self.classifier.classify("hello.py")
        assert result == AgentMode.PLANNING
        assert path == "rule_2_technical_indicators"
    
    def test_rule2_paths(self):
        """Rule 2 should match path separators."""
        result, path = self.classifier.classify("Show me /var/log/app.log")
        assert result == AgentMode.PLANNING
        assert path == "rule_2_technical_indicators"
        
        result, path = self.classifier.classify("Check ./test")
        assert result == AgentMode.PLANNING
        assert path == "rule_2_technical_indicators"
    
    def test_rule2_urls(self):
        """Rule 2 should match URLs."""
        result, path = self.classifier.classify("Visit https://example.com")
        assert result == AgentMode.PLANNING
        assert path == "rule_2_technical_indicators"
    
    def test_rule2_sentence_end_period_not_extension(self):
        """Rule 2 should NOT match sentence-ending periods."""
        # "Handy." ends with period but shouldn't trigger file detection
        result, path = self.classifier.classify("What is Handy.")
        assert result == AgentMode.EXECUTION
        assert path == "rule_1_simple_questions"
    
    # Rule 3: Technical Keywords
    def test_rule3_git_keyword(self):
        """Rule 3 should match git keyword."""
        result, path = self.classifier.classify("git commit -m 'update'")
        assert result == AgentMode.PLANNING
        assert path == "rule_3_technical_keywords"
        
        result, path = self.classifier.classify("Führe einen git pull aus")
        assert result == AgentMode.PLANNING
        assert path == "rule_3_technical_keywords"
    
    def test_rule3_various_keywords(self):
        """Rule 3 should match various technical keywords."""
        keywords_to_test = [
            ("Install via npm", "npm"),
            ("Query the database", "database"),
            ("Execute the pytest suite", "pytest"),
            ("Use docker to run", "docker"),
            ("Connect to localhost", "localhost"),
        ]
        
        for prompt, keyword in keywords_to_test:
            result, path = self.classifier.classify(prompt)
            assert result == AgentMode.PLANNING, f"Failed for keyword: {keyword}"
            assert path == "rule_3_technical_keywords"
    
    # Rule 4: Code Block Intent
    def test_rule4_code_with_action(self):
        """Rule 4 should detect code blocks with action keywords."""
        result, path = self.classifier.classify("Run this code:\n```python\nprint('hi')\n```")
        assert result == AgentMode.PLANNING
        assert path == "rule_4_code_block_intent"
        
        result, path = self.classifier.classify("```python\nprint(1)\n``` Fix den Fehler.")
        assert result == AgentMode.PLANNING
        assert path == "rule_4_code_block_intent"
    
    def test_rule4_code_without_action(self):
        """Rule 4 vs Rule 1 priority: question words take precedence."""
        # "What does this do?" starts with question word -> Rule 1 wins
        result, path = self.classifier.classify("What does this do?\n```python\ndef foo(): pass\n```")
        assert result == AgentMode.EXECUTION
        assert path == "rule_1_simple_questions"  # Rule 1 has higher priority
        
        # "Erkläre" is also a question word -> Rule 1 wins
        result, path = self.classifier.classify("Erkläre diesen Code:\n```java\nint x = 5;\n```")
        assert result == AgentMode.EXECUTION
        assert path == "rule_1_simple_questions"
    
    # Rule 5: Multi-Step Indicators
    def test_rule5_multistep_english(self):
        """Rule 5 vs Rule 2 priority: file paths take precedence."""
        # "main.py" triggers Rule 2 before Rule 5
        result, path = self.classifier.classify("First read main.py, then analyze it")
        assert result == AgentMode.PLANNING
        assert path == "rule_2_technical_indicators"  # Rule 2 has higher priority
        
        # No file references, Rule 5 should match
        result, path = self.classifier.classify("Do X and then Y")
        assert result == AgentMode.PLANNING
        assert path == "rule_5_multistep_indicators"
    
    def test_rule5_multistep_german(self):
        """Rule 5 should detect multi-step tasks in German."""
        result, path = self.classifier.classify("Zuerst die Datei öffnen, dann anzeigen")
        assert result == AgentMode.PLANNING
        assert path == "rule_5_multistep_indicators"
    
    # Fallback Cases (no heuristic match)
    def test_fallback_no_match(self):
        """Classifier should return None for ambiguous cases."""
        # These prompts don't match any heuristic and should trigger LLM fallback
        result, path = self.classifier.classify("Recherchiere die Geschichte von Rom")
        assert result is None
        assert path is None
        
        result, path = self.classifier.classify("Finde die billigsten Flüge")
        assert result is None
        assert path is None


class TestDecisionPipeline:
    """Test the full DecisionPipeline with mocked LLM."""
    
    def setup_method(self):
        # Mock LLM client
        self.mock_llm = Mock(spec=LLMClient)
        self.mock_response = Mock()
        self.mock_response.content = "AGENT"
        self.mock_llm.chat_completion.return_value = self.mock_response
        
        # Pipeline with telemetry disabled for testing
        self.pipeline = DecisionPipeline(self.mock_llm, enable_telemetry=False)
    
    def test_heuristic_fast_path(self):
        """Pipeline should use heuristics without calling LLM."""
        result = self.pipeline.decide_mode("What is Python?")
        assert result == AgentMode.EXECUTION
        assert not self.mock_llm.chat_completion.called
    
    def test_llm_fallback_path(self):
        """Pipeline should call LLM for ambiguous cases."""
        self.mock_response.content = "AGENT"
        result = self.pipeline.decide_mode("Recherchiere die Geschichte von Rom")
        assert result == AgentMode.PLANNING
        assert self.mock_llm.chat_completion.called
    
    def test_llm_fallback_simple_response(self):
        """Pipeline should return EXECUTION for SIMPLE LLM response."""
        self.mock_response.content = "SIMPLE"
        result = self.pipeline.decide_mode("Schreibe eine Geschichte über einen Hund")
        assert result == AgentMode.EXECUTION
        assert self.mock_llm.chat_completion.called
    
    def test_llm_fallback_error_defaults_planning(self):
        """Pipeline should default to PLANNING on LLM error."""
        self.mock_llm.chat_completion.side_effect = Exception("API error")
        result = self.pipeline.decide_mode("Some ambiguous prompt")
        assert result == AgentMode.PLANNING


class TestEndToEndScenarios:
    """End-to-end tests matching the test matrix from implementation plan."""
    
    def setup_method(self):
        mock_llm = Mock(spec=LLMClient)
        mock_response = Mock()
        mock_response.content = "AGENT"
        mock_llm.chat_completion.return_value = mock_response
        self.pipeline = DecisionPipeline(mock_llm, enable_telemetry=False)
    
    def test_matrix_cases(self):
        """Test cases from implementation plan matrix."""
        test_cases = [
            # (prompt, expected_mode)
            ("Wie spät ist es?", AgentMode.EXECUTION),
            ("Erkläre mir Quantenphysik.", AgentMode.EXECUTION),
            ("What is Python?", AgentMode.EXECUTION),
            ("Was ist 2.5 + 3.7?", AgentMode.EXECUTION),
            ("Lies ./data/config.json", AgentMode.PLANNING),
            ("Read the file main.py", AgentMode.PLANNING),
            ("Show me /var/log/app.log", AgentMode.PLANNING),
            ("Visit https://example.com", AgentMode.PLANNING),
            ("git commit -m 'update'", AgentMode.PLANNING),
            ("Führe einen git pull aus", AgentMode.PLANNING),
            ("Install via npm", AgentMode.PLANNING),
            ("Query the database", AgentMode.PLANNING),
            ("Execute the pytest suite", AgentMode.PLANNING),
            ("Was ist Git?", AgentMode.EXECUTION),  # Rule 1 wins
            ("First read main.py, then analyze it", AgentMode.PLANNING),
            ("Zuerst die Datei öffnen, dann anzeigen", AgentMode.PLANNING),
            ("Do X and then Y", AgentMode.PLANNING),
            ("hello.py", AgentMode.PLANNING),
        ]
        
        for prompt, expected_mode in test_cases:
            result = self.pipeline.decide_mode(prompt)
            assert result == expected_mode, f"Failed for prompt: {prompt}"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
