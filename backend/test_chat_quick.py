#!/usr/bin/env python3
"""
Quick Chat Functionality Test for CodeGraphRAG

This test validates the core chat functionality quickly:
- Tests that both RAG and Cypher endpoints work
- Verifies response structure
- Checks basic error handling
"""

import unittest
import json
import time
import sys

# Add backend to path
sys.path.append('/Users/dara/Desktop/codegraphrag/backend')

from app import app

class TestChatFunctionalityQuick(unittest.TestCase):
    """Quick test of chat functionality"""
    
    def setUp(self):
        """Set up test environment"""
        self.app = app
        self.app.config['TESTING'] = True
        self.client = self.app.test_client()
        
        # Use existing project name
        self.project_name = "test_chat_project"
    
    def test_01_cypher_query_works(self):
        """Test that Cypher queries work correctly"""
        print("\nTesting Cypher query functionality...")
        
        cypher_query = {
            "question": "What classes are defined in the codebase?",
            "project_name": self.project_name,
            "query_strategy": "cypher"
        }
        
        start_time = time.time()
        response = self.client.post(
            '/api/chat',
            data=json.dumps(cypher_query),
            content_type='application/json'
        )
        response_time = time.time() - start_time
        
        self.assertEqual(response.status_code, 200)
        result = json.loads(response.data)
        
        # Verify response structure
        self.assertIn('response', result)
        self.assertIn('query_strategy', result)
        self.assertIn('confidence', result)
        self.assertIn('sources', result)
        
        # Verify Cypher strategy was used
        self.assertEqual(result['query_strategy'], 'cypher')
        
        # Verify reasonable performance
        self.assertLess(response_time, 30.0, "Cypher query took too long")
        
        print(f"Cypher query successful in {response_time:.2f}s")
        print(f"Response: {result['response'][:100]}...")
        print(f"Confidence: {result['confidence']}")
    
    def test_02_rag_query_handles_error(self):
        """Test that RAG queries handle embedding dimension mismatch gracefully"""
        print("\nTesting RAG query error handling...")
        
        rag_query = {
            "question": "What functions are available?",
            "project_name": self.project_name,
            "query_strategy": "rag"
        }
        
        start_time = time.time()
        response = self.client.post(
            '/api/chat',
            data=json.dumps(rag_query),
            content_type='application/json'
        )
        response_time = time.time() - start_time
        
        self.assertEqual(response.status_code, 200)
        result = json.loads(response.data)
        
        # Verify response structure (should still work even with embedding issues)
        self.assertIn('response', result)
        self.assertIn('query_strategy', result)
        self.assertIn('confidence', result)
        self.assertIn('sources', result)
        
        # Verify RAG strategy was used
        self.assertEqual(result['query_strategy'], 'rag')
        
        print(f"RAG query handled in {response_time:.2f}s")
        print(f"Response: {result['response'][:100]}...")
        print(f"Confidence: {result['confidence']} (may be 0 due to embedding mismatch)")
    
    def test_03_auto_strategy_selection(self):
        """Test auto strategy selection"""
        print("\nTesting auto strategy selection...")
        
        auto_query = {
            "question": "How many functions are defined?",
            "project_name": self.project_name,
            "query_strategy": "auto"
        }
        
        response = self.client.post(
            '/api/chat',
            data=json.dumps(auto_query),
            content_type='application/json'
        )
        
        self.assertEqual(response.status_code, 200)
        result = json.loads(response.data)
        
        # Verify response structure
        self.assertIn('response', result)
        self.assertIn('query_strategy', result)
        self.assertIn('confidence', result)
        self.assertIn('sources', result)
        
        # Verify strategy was selected
        self.assertIn(result['query_strategy'], ['rag', 'cypher'])
        
        print(f"Auto strategy selected: {result['query_strategy']}")
        print(f"Response: {result['response'][:100]}...")
    
    def test_04_error_handling(self):
        """Test basic error handling"""
        print("\nTesting error handling...")
        
        # Test missing question
        no_question_query = {
            "project_name": self.project_name,
            "query_strategy": "rag"
        }
        
        response = self.client.post(
            '/api/chat',
            data=json.dumps(no_question_query),
            content_type='application/json'
        )
        
        self.assertEqual(response.status_code, 400)
        result = json.loads(response.data)
        self.assertIn('error', result)
        
        print("Error handling works correctly")
    
    def test_05_query_without_project(self):
        """Test querying without project name"""
        print("\nTesting query without project name...")
        
        query_no_project = {
            "question": "What functions are available?",
            "query_strategy": "cypher"
        }
        
        response = self.client.post(
            '/api/chat',
            data=json.dumps(query_no_project),
            content_type='application/json'
        )
        
        self.assertEqual(response.status_code, 200)
        result = json.loads(response.data)
        
        # Should still work
        self.assertIn('response', result)
        self.assertIn('query_strategy', result)
        
        print("Query without project name works correctly")

if __name__ == '__main__':
    print("=== Quick Chat Functionality Test ===")
    print("Testing core chat functionality...")
    print()
    
    unittest.main(verbosity=2)