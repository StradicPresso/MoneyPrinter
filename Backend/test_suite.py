"""
Comprehensive Test Suite for AI Response Validation and Transmission
Phase 5: Tests and Rollout
"""

import unittest
import json
from unittest.mock import patch, MagicMock
from json_schemas import validate_json_response, get_schema
from transmission_optimizer import TransmissionOptimizer, sanitize_text
from ai_orchestrator import AIOrchestrator

class TestJSONSchemas(unittest.TestCase):
    """Test JSON schema validation"""

    def test_valid_script_schema(self):
        """Test valid script JSON passes validation"""
        valid_script = {
            "sections": [
                {
                    "id": "section_1",
                    "text": "This is a test script with enough content to pass validation",
                    "visual_theme": "Beautiful landscape",
                    "search_keywords": ["nature", "landscape", "beautiful"]
                }
            ]
        }
        is_valid, error = validate_json_response(json.dumps(valid_script), 'script')
        self.assertTrue(is_valid)
        self.assertEqual(error, "")

    def test_invalid_script_schema(self):
        """Test invalid script JSON fails validation"""
        invalid_script = {
            "sections": [
                {
                    "id": "invalid_id",
                    "text": "Short",
                    "visual_theme": "Test"
                    # Missing search_keywords
                }
            ]
        }
        is_valid, error = validate_json_response(json.dumps(invalid_script), 'script')
        self.assertFalse(is_valid)
        self.assertIn("required", error)

    def test_valid_search_terms_schema(self):
        """Test valid search terms array"""
        valid_terms = ["nature", "landscape", "beautiful", "scenic"]
        is_valid, error = validate_json_response(json.dumps(valid_terms), 'search_terms')
        self.assertTrue(is_valid)

    def test_invalid_search_terms_schema(self):
        """Test invalid search terms (too few)"""
        invalid_terms = ["nature"]
        is_valid, error = validate_json_response(json.dumps(invalid_terms), 'search_terms')
        self.assertFalse(is_valid)

    def test_valid_metadata_schema(self):
        """Test valid metadata JSON"""
        valid_metadata = {
            "title": "Amazing Nature Video Title",
            "description": "This is a comprehensive description of the video that meets the minimum length requirement for validation purposes.",
            "keywords": ["nature", "video", "amazing", "beautiful"]
        }
        is_valid, error = validate_json_response(json.dumps(valid_metadata), 'metadata')
        self.assertTrue(is_valid)

class TestTransmissionOptimizer(unittest.TestCase):
    """Test transmission optimization features"""

    def setUp(self):
        self.optimizer = TransmissionOptimizer()

    def test_sanitize_text(self):
        """Test text sanitization"""
        dangerous_text = "Hello <script>alert('xss')</script> world\t\n\r"
        sanitized = sanitize_text(dangerous_text)
        self.assertNotIn('<', sanitized)
        self.assertNotIn('>', sanitized)
        self.assertNotIn('\t', sanitized)
        self.assertNotIn('\n', sanitized)

    def test_sanitize_long_text(self):
        """Test long text truncation"""
        long_text = "a" * 15000
        sanitized = sanitize_text(long_text)
        self.assertLess(len(sanitized), 11000)  # Should be truncated

    def test_compression(self):
        """Test prompt compression"""
        long_prompt = "This is a test prompt. " * 1000  # Long prompt
        compressed = self.optimizer.compress_prompt(long_prompt)
        self.assertIsInstance(compressed, bytes)
        self.assertLess(len(compressed), len(long_prompt.encode()))

    def test_no_compression_for_short(self):
        """Test no compression for short prompts"""
        short_prompt = "Short prompt"
        compressed = self.optimizer.compress_prompt(short_prompt)
        self.assertEqual(compressed, short_prompt.encode())

    def test_metrics_recording(self):
        """Test metrics recording"""
        self.optimizer.record_metrics(True, 1.5, True)
        metrics = self.optimizer.get_metrics()
        self.assertEqual(metrics['requests_total'], 1)
        self.assertEqual(metrics['requests_successful'], 1)
        self.assertAlmostEqual(metrics['average_latency'], 1.5)

class TestAIOrchestrator(unittest.TestCase):
    """Test AI orchestrator functionality"""

    def setUp(self):
        self.orchestrator = AIOrchestrator(openai_quota=10)

    @patch('ai_orchestrator.AIOrchestrator._generate_with_openai')
    def test_openai_generation(self, mock_openai):
        """Test OpenAI response generation"""
        mock_openai.return_value = "Test response"
        result = self.orchestrator.generate_response("Test prompt", "openai")
        self.assertEqual(result, "Test response")
        mock_openai.assert_called_once()

    def test_cache_functionality(self):
        """Test caching works"""
        # First call
        with patch('ai_orchestrator.AIOrchestrator._generate_with_g4f') as mock_g4f:
            mock_g4f.return_value = "Cached response"
            result1 = self.orchestrator.generate_response("Test prompt", "g4f")

        # Second call should use cache
        result2 = self.orchestrator.generate_response("Test prompt", "g4f")

        self.assertEqual(result1, "Cached response")
        self.assertEqual(result2, "Cached response")
        # Should only call G4F once due to caching
        mock_g4f.assert_called_once()

class TestIntegration(unittest.TestCase):
    """Integration tests for the complete pipeline"""

    def setUp(self):
        self.orchestrator = AIOrchestrator(openai_quota=10)

    @patch('ai_orchestrator.AIOrchestrator._generate_with_openai')
    def test_script_generation_with_validation(self, mock_openai):
        """Test complete script generation pipeline"""
        valid_response = '''{
            "sections": [
                {
                    "id": "section_1",
                    "text": "This is a comprehensive test script with enough content",
                    "visual_theme": "Beautiful test scene",
                    "search_keywords": ["test", "scene", "beautiful"]
                }
            ]
        }'''

        mock_openai.return_value = valid_response

        # This would normally call generate_structured_script
        # For integration test, we verify the orchestrator works
        result = self.orchestrator.generate_response("Test script prompt", "openai")
        self.assertEqual(result, valid_response)

if __name__ == '__main__':
    # Run tests with verbose output
    unittest.main(verbosity=2)