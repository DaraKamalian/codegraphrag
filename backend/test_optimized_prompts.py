#!/usr/bin/env python3
"""
Test suite for Optimized Prompt Template System

This test validates the enhanced prompt template functionality:
- Template initialization and structure
- Prompt generation for different use cases
- Confidence scoring improvements
- Hallucination prevention mechanisms
- Integration with existing chat system
"""

import unittest
import json
import time
import sys

# Add backend to path
sys.path.append('/Users/dara/Desktop/codegraphrag/backend')

from app import app
from optimized_prompt_templates import OptimizedPromptTemplateManager

class TestOptimizedPromptTemplates(unittest.TestCase):
    """Test optimized prompt template system"""
    
    def setUp(self):
        """Set up test environment"""
        self.app = app
        self.app.config['TESTING'] = True
        self.client = self.app.test_client()
        
        # Initialize optimized prompt manager
        self.prompt_manager = OptimizedPromptTemplateManager()
        
        # Use existing project name
        self.project_name = "test_chat_project"
    
    def test_01_template_initialization(self):
        """Test that optimized templates initialize correctly"""
        print("\nTesting template initialization...")
        
        # Check that all expected templates are present
        expected_templates = [
            'code_explanation',
            'functionality_analysis', 
            'graph_analysis',
            'relationship_mapping',
            'hybrid_analysis',
            'code_review',
            'troubleshooting'
        ]
        
        for template_name in expected_templates:
            self.assertIn(template_name, self.prompt_manager.templates)
            template = self.prompt_manager.templates[template_name]
            
            # Check template structure
            self.assertIn('system_prompt', template)
            self.assertIn('user_prompt', template)
            self.assertIn('expected_output_format', template)
            self.assertIn('confidence_factors', template)
            self.assertIn('hallucination_prevention', template)
        
        print(f"✓ All {len(expected_templates)} templates initialized correctly")
        
        # Check system prompt
        system_prompt = self.prompt_manager.system_prompt
        self.assertIn('CodeGraphRAG', system_prompt)
        self.assertIn('ACCURACY FIRST', system_prompt)
        self.assertIn('SOURCE ATTRIBUTION', system_prompt)
        
        print("✓ Enhanced system prompt configured correctly")
    
    def test_02_code_explanation_template(self):
        """Test code explanation template generation"""
        print("\nTesting code explanation template...")
        
        template = self.prompt_manager.templates['code_explanation']
        
        # Test with sample context
        context = {
            'question': 'What does the authenticateUser function do?',
            'code_chunks': [
                {
                    'file_path': 'auth.js',
                    'content': 'function authenticateUser(username, password) { return login(username, password); }',
                    'chunk_type': 'function'
                }
            ],
            'graph_data': {
                'nodes': [{'type': 'Function', 'name': 'authenticateUser'}],
                'relationships': []
            }
        }
        
        prompt = self.prompt_manager.generate_prompt('code_explanation', context)
        
        # Verify prompt structure
        self.assertIn('You are CodeGraphRAG', prompt)
        self.assertIn('authenticateUser', prompt)
        self.assertIn('Step 1:', prompt)  # Chain-of-Thought
        self.assertIn('confidence_score', prompt.lower())
        
        print("✓ Code explanation template generates structured prompts")
    
    def test_03_graph_analysis_template(self):
        """Test graph analysis template generation"""
        print("\nTesting graph analysis template...")
        
        template = self.prompt_manager.templates['graph_analysis']
        
        # Test with sample graph context
        context = {
            'question': 'How many classes are in the codebase?',
            'graph_data': {
                'nodes': [
                    {'type': 'Class', 'name': 'User'},
                    {'type': 'Class', 'name': 'Product'}
                ],
                'relationships': [
                    {'source': 'User', 'target': 'Product', 'type': 'USES'}
                ]
            },
            'cypher_result': [{'count': 2}]
        }
        
        prompt = self.prompt_manager.generate_prompt('graph_analysis', context)
        
        # Verify graph-specific elements
        self.assertIn('GRAPH ANALYSIS', prompt)
        self.assertIn('Class nodes', prompt)
        self.assertIn('relationship', prompt.lower())
        
        print("✓ Graph analysis template includes graph-specific reasoning")
    
    def test_04_hallucination_prevention(self):
        """Test hallucination prevention mechanisms"""
        print("\nTesting hallucination prevention...")
        
        # Test with ambiguous/missing context
        context = {
            'question': 'What does the missingFunction do?',
            'code_chunks': [],  # No relevant code
            'graph_data': {'nodes': [], 'relationships': []}
        }
        
        prompt = self.prompt_manager.generate_prompt('code_explanation', context)
        
        # Should contain hallucination prevention language
        prevention_keywords = [
            'do not invent',
            'do not hallucinate', 
            'if information is missing',
            'cannot determine',
            'insufficient information'
        ]
        
        found_prevention = any(keyword in prompt.lower() for keyword in prevention_keywords)
        self.assertTrue(found_prevention, "Prompt should contain hallucination prevention")
        
        print("✓ Hallucination prevention mechanisms are active")
    
    def test_05_confidence_scoring(self):
        """Test enhanced confidence scoring"""
        print("\nTesting confidence scoring system...")
        
        # Test high confidence scenario
        high_conf_context = {
            'question': 'What functions are in auth.js?',
            'code_chunks': [
                {
                    'file_path': 'auth.js',
                    'content': 'function login() {} function logout() {}',
                    'chunk_type': 'function',
                    'similarity_score': 0.95
                }
            ],
            'graph_data': {
                'nodes': [
                    {'type': 'Function', 'name': 'login'},
                    {'type': 'Function', 'name': 'logout'}
                ],
                'relationships': []
            }
        }
        
        confidence = self.prompt_manager.calculate_confidence('code_explanation', high_conf_context)
        self.assertGreater(confidence, 0.8, "High confidence scenario should score > 0.8")
        
        # Test low confidence scenario
        low_conf_context = {
            'question': 'What does the unknown function do?',
            'code_chunks': [],  # No relevant code
            'graph_data': {'nodes': [], 'relationships': []}
        }
        
        confidence = self.prompt_manager.calculate_confidence('code_explanation', low_conf_context)
        self.assertLess(confidence, 0.3, "Low confidence scenario should score < 0.3")
        
        print(f"✓ Confidence scoring working: High={self.prompt_manager.calculate_confidence('code_explanation', high_conf_context):.2f}, Low={self.prompt_manager.calculate_confidence('code_explanation', low_conf_context):.2f}")
    
    def test_06_template_selection_logic(self):
        """Test intelligent template selection"""
        print("\nTesting template selection logic...")
        
        # Test code explanation selection
        code_question = "What does this function do?"
        selected_template = self.prompt_manager.select_template_for_question(code_question)
        self.assertIn('code_explanation', selected_template.lower())
        
        # Test graph analysis selection
        graph_question = "How many classes are there?"
        selected_template = self.prompt_manager.select_template_for_question(graph_question)
        self.assertIn('graph_analysis', selected_template.lower())
        
        # Test troubleshooting selection
        troubleshoot_question = "Why is my code not working?"
        selected_template = self.prompt_manager.select_template_for_question(troubleshoot_question)
        self.assertIn('troubleshooting', selected_template.lower())
        
        print("✓ Template selection logic chooses appropriate templates")
    
    def test_07_integration_with_chat_system(self):
        """Test integration with existing chat endpoints"""
        print("\nTesting integration with chat system...")
        
        # Test that chat endpoint works with optimized prompts
        chat_query = {
            "question": "What functions are defined in the codebase?",
            "project_name": self.project_name,
            "query_strategy": "cypher"
        }
        
        response = self.client.post(
            '/api/chat',
            data=json.dumps(chat_query),
            content_type='application/json'
        )
        
        self.assertEqual(response.status_code, 200)
        result = json.loads(response.data)
        
        # Verify response structure
        self.assertIn('response', result)
        self.assertIn('confidence', result)
        self.assertIn('sources', result)
        
        # Should still work with existing system
        self.assertIsInstance(result['response'], str)
        self.assertIsInstance(result['confidence'], (int, float))
        
        print(f"✓ Chat integration works (confidence: {result['confidence']})")
    
    def test_08_performance_comparison(self):
        """Test performance impact of optimized prompts"""
        print("\nTesting performance impact...")
        
        # Test multiple queries to measure performance
        questions = [
            "What functions are available?",
            "How many classes exist?",
            "Explain the authentication system",
            "What relationships exist between components?"
        ]
        
        times = []
        
        for question in questions:
            start_time = time.time()
            
            response = self.client.post(
                '/api/chat',
                data=json.dumps({
                    "question": question,
                    "project_name": self.project_name,
                    "query_strategy": "cypher"
                }),
                content_type='application/json'
            )
            
            end_time = time.time()
            times.append(end_time - start_time)
            
            self.assertEqual(response.status_code, 200)
        
        avg_time = sum(times) / len(times)
        max_time = max(times)
        
        print(f"Performance results:")
        print(f"  Average response time: {avg_time:.2f}s")
        print(f"  Maximum response time: {max_time:.2f}s")
        
        # Should still be performant
        self.assertLess(avg_time, 10.0, "Optimized prompts should not significantly impact performance")
        
        print("✓ Optimized prompts maintain good performance")
    
    def test_09_response_quality_improvements(self):
        """Test that optimized prompts improve response quality"""
        print("\nTesting response quality improvements...")
        
        # Test questions that should benefit from optimized prompts
        quality_test_questions = [
            "What does the authenticateUser function do?",
            "How are User and Product classes related?",
            "Explain the codebase architecture"
        ]
        
        for question in quality_test_questions:
            response = self.client.post(
                '/api/chat',
                data=json.dumps({
                    "question": question,
                    "project_name": self.project_name,
                    "query_strategy": "cypher"
                }),
                content_type='application/json'
            )
            
            self.assertEqual(response.status_code, 200)
            result = json.loads(response.data)
            
            # Check for quality indicators
            response_text = result['response'].lower()
            
            # Should contain specific references (not generic)
            quality_indicators = [
                'function', 'class', 'auth', 'user', 'product'  # Project-specific terms
            ]
            
            found_indicators = [indicator for indicator in quality_indicators if indicator in response_text]
            self.assertGreater(len(found_indicators), 0, 
                             f"Response should contain specific terms. Found: {found_indicators}")
            
            # Should have reasonable confidence
            self.assertGreater(result['confidence'], 0.3, 
                             f"Response should have reasonable confidence: {result['confidence']}")
        
        print(f"✓ Response quality tests passed for {len(quality_test_questions)} questions")
    
    def test_10_error_handling_with_optimized_prompts(self):
        """Test error handling with optimized prompt system"""
        print("\nTesting error handling...")
        
        # Test with invalid template name
        try:
            self.prompt_manager.generate_prompt('invalid_template', {})
            self.fail("Should handle invalid template names")
        except (KeyError, ValueError):
            pass  # Expected
        
        # Test with missing context
        try:
            self.prompt_manager.generate_prompt('code_explanation', {})
            # Should handle gracefully
        except Exception:
            self.fail("Should handle missing context gracefully")
        
        # Test chat with edge cases
        edge_case_queries = [
            {"question": "", "project_name": self.project_name},  # Empty question
            {"question": "test", "project_name": ""},  # Empty project name
        ]
        
        for query in edge_case_queries:
            response = self.client.post(
                '/api/chat',
                data=json.dumps(query),
                content_type='application/json'
            )
            
            # Should handle gracefully (200 with error response or 400)
            self.assertIn(response.status_code, [200, 400])
        
        print("✓ Error handling works correctly with optimized prompts")

if __name__ == '__main__':
    print("=== Optimized Prompt Template System Test Suite ===")
    print("Testing enhanced prompt templates with modern prompt engineering...")
    print()
    
    unittest.main(verbosity=2)