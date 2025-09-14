#!/usr/bin/env python3
"""
Validation test for Optimized Prompt Template System

This test validates that the optimized prompt templates are working correctly:
- System initialization
- Hallucination prevention
- Chat integration
- Basic functionality
"""

import unittest
import sys

# Add backend to path
sys.path.append('/Users/dara/Desktop/codegraphrag/backend')

from optimized_prompt_templates import OptimizedPromptTemplateManager, QueryType

class TestOptimizedPromptsValidation(unittest.TestCase):
    """Validation test of optimized prompt templates"""
    
    def setUp(self):
        """Set up test environment"""
        self.prompt_manager = OptimizedPromptTemplateManager()
    
    def test_01_system_initialization(self):
        """Test that the system initializes correctly"""
        print("\nTesting system initialization...")
        
        # Check that templates exist
        self.assertIsNotNone(self.prompt_manager.templates)
        self.assertIsInstance(self.prompt_manager.templates, dict)
        self.assertGreater(len(self.prompt_manager.templates), 0)
        
        # Check system prompt
        self.assertIsNotNone(self.prompt_manager.system_prompt)
        self.assertIn('CodeGraphRAG', self.prompt_manager.system_prompt)
        
        print(f"✓ System initialized with {len(self.prompt_manager.templates)} templates")
    
    def test_02_hallucination_prevention(self):
        """Test hallucination prevention in system prompt"""
        print("\nTesting hallucination prevention...")
        
        system_prompt = self.prompt_manager.system_prompt.lower()
        
        prevention_keywords = [
            'accuracy first',
            'source attribution', 
            'transparency',
            'precision',
            'do not invent',
            'do not hallucinate'
        ]
        
        found_keywords = []
        for keyword in prevention_keywords:
            if keyword in system_prompt:
                found_keywords.append(keyword)
        
        self.assertGreater(len(found_keywords), 3, 
                          f"Should find multiple prevention keywords. Found: {found_keywords}")
        
        print(f"✓ Hallucination prevention verified with {len(found_keywords)} mechanisms")
    
    def test_03_template_content_structure(self):
        """Test that templates have proper content structure"""
        print("\nTesting template content structure...")
        
        for template_name, template in self.prompt_manager.templates.items():
            # Check that template has required content
            self.assertIsInstance(template.template, str)
            self.assertGreater(len(template.template), 50, f"Template {template_name} too short")
            
            # Check that template has variables
            self.assertIsInstance(template.variables, list)
            self.assertGreater(len(template.variables), 0, f"Template {template_name} should have variables")
            
            # Check that template has description
            self.assertIsInstance(template.description, str)
            self.assertGreater(len(template.description), 10, f"Template {template_name} description too short")
            
            # Check query type
            self.assertIsInstance(template.query_type, QueryType)
        
        print("✓ All templates have proper content structure")
    
    def test_04_chat_system_integration(self):
        """Test integration with existing chat system"""
        print("\nTesting chat system integration...")
        
        from app import app
        
        with app.test_client() as client:
            # Test basic chat endpoint
            response = client.post('/api/chat', 
                                 json={
                                     'question': 'What functions are defined?',
                                     'project_name': 'test_chat_project',
                                     'query_strategy': 'cypher'
                                 })
            
            # Should work
            self.assertEqual(response.status_code, 200)
            result = response.get_json()
            self.assertIn('response', result)
            self.assertIn('confidence', result)
            
            print(f"✓ Chat system integration works (confidence: {result['confidence']})")
    
    def test_05_hallucination_prevention_in_templates(self):
        """Test hallucination prevention in individual templates"""
        print("\nTesting hallucination prevention in templates...")
        
        prevention_count = 0
        
        for template_name, template in self.prompt_manager.templates.items():
            template_text = template.template.lower()
            
            # Check for prevention mechanisms
            prevention_indicators = [
                'do not invent', 'do not hallucinate', 'never invent', 'never hallucinate',
                'only use', 'based on', 'from the provided', 'if information is missing',
                'cannot determine', 'insufficient information', 'do not assume'
            ]
            
            found_prevention = [indicator for indicator in prevention_indicators 
                              if indicator in template_text]
            
            if len(found_prevention) > 0:
                prevention_count += 1
                print(f"  ✓ {template_name}: {len(found_prevention)} prevention mechanisms")
        
        # At least some templates should have prevention
        self.assertGreater(prevention_count, 0, "Some templates should have hallucination prevention")
        
        print(f"✓ {prevention_count}/{len(self.prompt_manager.templates)} templates have hallucination prevention")
    
    def test_06_template_diversity(self):
        """Test that we have diverse templates"""
        print("\nTesting template diversity...")
        
        # Check different query types
        query_types = set()
        for template in self.prompt_manager.templates.values():
            query_types.add(template.query_type.value)
        
        # Should have multiple query types
        self.assertGreater(len(query_types), 1, f"Should have multiple query types. Found: {query_types}")
        
        print(f"✓ Template diversity: {len(query_types)} different query types")
    
    def test_07_performance_and_functionality(self):
        """Test basic performance and functionality"""
        print("\nTesting performance and functionality...")
        
        import time
        
        # Test template access performance
        start_time = time.time()
        
        for _ in range(100):
            # Access templates multiple times
            template_names = list(self.prompt_manager.templates.keys())
            for name in template_names[:5]:  # Test first 5 templates
                template = self.prompt_manager.templates[name]
                _ = template.template
        
        end_time = time.time()
        access_time = end_time - start_time
        
        # Should be fast
        self.assertLess(access_time, 0.1, "Template access should be fast")
        
        print(f"✓ Performance test passed: {access_time:.4f}s for 100 accesses")
    
    def test_08_error_handling(self):
        """Test error handling"""
        print("\nTesting error handling...")
        
        # Test accessing non-existent template
        try:
            template = self.prompt_manager.templates.get('non_existent_template')
            self.assertIsNone(template, "Non-existent template should return None")
        except Exception as e:
            self.fail(f"Should handle non-existent templates gracefully: {e}")
        
        # Test template formatting with missing variables
        template = list(self.prompt_manager.templates.values())[0]
        try:
            # This should fail gracefully or handle missing variables
            formatted = template.template.format()
            # If it works, that's fine too
            self.assertIsInstance(formatted, str)
        except KeyError:
            # This is expected - missing variables
            pass
        except Exception as e:
            self.fail(f"Should handle template formatting errors gracefully: {e}")
        
        print("✓ Error handling works correctly")

if __name__ == '__main__':
    print("=== Optimized Prompt Template System Validation ===")
    print("Validating optimized prompt template system functionality...")
    print()
    
    unittest.main(verbosity=2)