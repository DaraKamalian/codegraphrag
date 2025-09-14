#!/usr/bin/env python3
"""
Chat Functionality Tests for CodeGraphRAG

This test suite validates the chat functionality including:
- RAG (similarity search) query processing
- Cypher (graph query) translation and execution
- Query strategy selection and routing
- Error handling and response formatting
- Confidence scoring and source attribution
"""

import unittest
import json
import tempfile
import os
import zipfile
import time
import shutil
from unittest.mock import patch, MagicMock
import sys

# Add backend to path
sys.path.append('/Users/dara/Desktop/codegraphrag/backend')

from app import app
from graph_pipeline import get_pipeline
from neo4j_connection import get_neo4j_connection
from chromadb_connection import get_chroma_connection

class TestChatFunctionality(unittest.TestCase):
    """Test chat functionality with both query types"""
    
    def setUp(self):
        """Set up test environment"""
        self.app = app
        self.app.config['TESTING'] = True
        self.client = self.app.test_client()
        
        # Create test ZIP file with sample code
        self.test_zip_path = self._create_test_zip_file()
        
        # Process the test file to populate databases
        self.project_name = "test_chat_project"
        self._process_test_file()
        
        # Wait for processing to complete
        time.sleep(2)
    
    def tearDown(self):
        """Clean up test environment"""
        # Clean up test files
        if os.path.exists(self.test_zip_path):
            os.remove(self.test_zip_path)
        
        # Clean up databases (optional - comment out if you want to keep test data)
        self._cleanup_test_data()
    
    def _create_test_zip_file(self):
        """Create a test ZIP file with sample JavaScript and PHP code"""
        # Create temporary directory
        temp_dir = tempfile.mkdtemp()
        
        try:
            # Create test JavaScript file
            js_content = '''
// User authentication service
class AuthService {
    constructor(apiUrl) {
        this.apiUrl = apiUrl;
        this.users = [];
    }
    
    async login(username, password) {
        try {
            const response = await fetch(`${this.apiUrl}/login`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ username, password })
            });
            
            if (!response.ok) {
                throw new Error('Login failed');
            }
            
            return await response.json();
        } catch (error) {
            console.error('Login error:', error);
            return null;
        }
    }
    
    logout() {
        this.users = [];
        localStorage.removeItem('auth_token');
    }
    
    isAuthenticated() {
        return !!localStorage.getItem('auth_token');
    }
}

// Utility functions
function formatCurrency(amount) {
    return new Intl.NumberFormat('en-US', {
        style: 'currency',
        currency: 'USD'
    }).format(amount);
}

function validateEmail(email) {
    const re = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
    return re.test(email);
}
'''
            
            js_path = os.path.join(temp_dir, 'auth.js')
            with open(js_path, 'w') as f:
                f.write(js_content)
            
            # Create test PHP file
            php_content = '''
<?php
// User management class
class UserManager {
    private $db;
    private $table = 'users';
    
    public function __construct($db) {
        $this->db = $db;
    }
    
    public function createUser($username, $email, $password) {
        try {
            $hashedPassword = password_hash($password, PASSWORD_DEFAULT);
            
            $stmt = $this->db->prepare("
                INSERT INTO {$this->table} (username, email, password, created_at)
                VALUES (:username, :email, :password, NOW())
            ");
            
            $stmt->execute([
                ':username' => $username,
                ':email' => $email,
                ':password' => $hashedPassword
            ]);
            
            return $this->db->lastInsertId();
        } catch (PDOException $e) {
            error_log("User creation failed: " . $e->getMessage());
            return false;
        }
    }
    
    public function getUserById($id) {
        try {
            $stmt = $this->db->prepare("
                SELECT id, username, email, created_at 
                FROM {$this->table} 
                WHERE id = :id
            ");
            
            $stmt->execute([':id' => $id]);
            return $stmt->fetch(PDO::FETCH_ASSOC);
        } catch (PDOException $e) {
            error_log("User retrieval failed: " . $e->getMessage());
            return false;
        }
    }
    
    public function authenticateUser($username, $password) {
        try {
            $stmt = $this->db->prepare("
                SELECT id, username, email, password 
                FROM {$this->table} 
                WHERE username = :username
            ");
            
            $stmt->execute([':username' => $username]);
            $user = $stmt->fetch(PDO::FETCH_ASSOC);
            
            if ($user && password_verify($password, $user['password'])) {
                unset($user['password']);
                return $user;
            }
            
            return false;
        } catch (PDOException $e) {
            error_log("Authentication failed: " . $e->getMessage());
            return false;
        }
    }
}

// Utility functions
function sanitizeInput($data) {
    return htmlspecialchars(strip_tags(trim($data)), ENT_QUOTES, 'UTF-8');
}

function generateToken($length = 32) {
    return bin2hex(random_bytes($length / 2));
}
?>
'''
            
            php_path = os.path.join(temp_dir, 'usermanager.php')
            with open(php_path, 'w') as f:
                f.write(php_content)
            
            # Create ZIP file
            zip_path = os.path.join(temp_dir, 'test_chat.zip')
            with zipfile.ZipFile(zip_path, 'w') as zip_ref:
                zip_ref.write(js_path, 'auth.js')
                zip_ref.write(php_path, 'usermanager.php')
            
            # Clean up temporary files
            os.remove(js_path)
            os.remove(php_path)
            
            # Move ZIP file to final location
            final_zip_path = os.path.join(tempfile.gettempdir(), f'test_chat_{int(time.time())}.zip')
            shutil.move(zip_path, final_zip_path)
            
            return final_zip_path
            
        finally:
            # Clean up temp directory
            shutil.rmtree(temp_dir, ignore_errors=True)
    
    def _process_test_file(self):
        """Process the test ZIP file to populate databases"""
        with open(self.test_zip_path, 'rb') as f:
            response = self.client.post(
                '/api/upload',
                data={'file': (f, 'test_chat.zip')},
                content_type='multipart/form-data'
            )
        
        self.assertEqual(response.status_code, 200)
        result = json.loads(response.data)
        self.assertEqual(result['status'], 'success')
    
    def _cleanup_test_data(self):
        """Clean up test data from databases"""
        try:
            # Clean up Neo4j data
            neo4j_conn = get_neo4j_connection()
            neo4j_conn.connect()
            
            # Delete test project data
            neo4j_conn.execute_query(
                "MATCH (n) WHERE n.project_name = $project_name DELETE n",
                {"project_name": self.project_name}
            )
            
            # Clean up ChromaDB data
            chroma_conn = get_chroma_connection()
            chroma_conn.connect()
            
            # Get and delete test project documents
            results = chroma_conn.collection.get(
                where={"project_name": self.project_name}
            )
            
            if results.get('ids'):
                chroma_conn.collection.delete(ids=results['ids'])
                
        except Exception as e:
            print(f"Warning: Could not clean up test data: {e}")
    
    def test_01_rag_query_functionality(self):
        """Test RAG (similarity search) query functionality"""
        print("\nTesting RAG query functionality...")
        
        # Test RAG query about JavaScript functions
        rag_query = {
            "question": "What authentication methods are available in the JavaScript code?",
            "project_name": self.project_name,
            "query_strategy": "rag"
        }
        
        response = self.client.post(
            '/api/chat',
            data=json.dumps(rag_query),
            content_type='application/json'
        )
        
        self.assertEqual(response.status_code, 200)
        result = json.loads(response.data)
        
        # Verify response structure
        self.assertIn('response', result)
        self.assertIn('query_strategy', result)
        self.assertIn('confidence', result)
        self.assertIn('sources', result)
        
        # Verify RAG strategy was used
        self.assertEqual(result['query_strategy'], 'rag')
        
        # Verify confidence score
        self.assertIsInstance(result['confidence'], (int, float))
        self.assertGreater(result['confidence'], 0)
        
        # Verify sources
        self.assertIsInstance(result['sources'], list)
        
        print(f"RAG Query Response: {result['response'][:100]}...")
        print(f"Confidence: {result['confidence']}")
        print(f"Sources: {len(result['sources'])}")
    
    def test_02_cypher_query_functionality(self):
        """Test Cypher (graph query) functionality"""
        print("\nTesting Cypher query functionality...")
        
        # Test Cypher query about class relationships
        cypher_query = {
            "question": "What classes are defined in the codebase and what methods do they have?",
            "project_name": self.project_name,
            "query_strategy": "cypher"
        }
        
        response = self.client.post(
            '/api/chat',
            data=json.dumps(cypher_query),
            content_type='application/json'
        )
        
        self.assertEqual(response.status_code, 200)
        result = json.loads(response.data)
        
        # Verify response structure
        self.assertIn('response', result)
        self.assertIn('query_strategy', result)
        self.assertIn('confidence', result)
        self.assertIn('sources', result)
        
        # Verify Cypher strategy was used
        self.assertEqual(result['query_strategy'], 'cypher')
        
        # Verify confidence score
        self.assertIsInstance(result['confidence'], (int, float))
        self.assertGreater(result['confidence'], 0)
        
        print(f"Cypher Query Response: {result['response'][:100]}...")
        print(f"Confidence: {result['confidence']}")
        print(f"Sources: {len(result['sources'])}")
    
    def test_03_auto_query_strategy_selection(self):
        """Test automatic query strategy selection"""
        print("\nTesting auto query strategy selection...")
        
        # Test auto strategy selection
        auto_query = {
            "question": "How many functions are defined in the JavaScript files?",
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
        
        # Verify strategy was selected (either 'rag' or 'cypher')
        self.assertIn(result['query_strategy'], ['rag', 'cypher'])
        
        print(f"Auto Strategy Selected: {result['query_strategy']}")
        print(f"Response: {result['response'][:100]}...")
    
    def test_04_query_without_project_name(self):
        """Test querying without specifying project name"""
        print("\nTesting query without project name...")
        
        query_no_project = {
            "question": "What functions are available?",
            "query_strategy": "rag"
        }
        
        response = self.client.post(
            '/api/chat',
            data=json.dumps(query_no_project),
            content_type='application/json'
        )
        
        self.assertEqual(response.status_code, 200)
        result = json.loads(response.data)
        
        # Should still work, searching across all projects
        self.assertIn('response', result)
        self.assertIn('query_strategy', result)
        
        print(f"Query without project name: {result['response'][:100]}...")
    
    def test_05_query_with_language_filter(self):
        """Test querying with language filter"""
        print("\nTesting query with language filter...")
        
        # Test with JavaScript filter
        js_query = {
            "question": "What authentication methods are available?",
            "project_name": self.project_name,
            "query_strategy": "rag",
            "language_filter": "javascript"
        }
        
        response = self.client.post(
            '/api/chat',
            data=json.dumps(js_query),
            content_type='application/json'
        )
        
        self.assertEqual(response.status_code, 200)
        result = json.loads(response.data)
        
        # Verify response structure
        self.assertIn('response', result)
        self.assertIn('query_strategy', result)
        
        print(f"JavaScript filtered query: {result['response'][:100]}...")
    
    def test_06_error_handling_invalid_question(self):
        """Test error handling for invalid questions"""
        print("\nTesting error handling for invalid questions...")
        
        # Test empty question
        empty_query = {
            "question": "",
            "project_name": self.project_name,
            "query_strategy": "rag"
        }
        
        response = self.client.post(
            '/api/chat',
            data=json.dumps(empty_query),
            content_type='application/json'
        )
        
        self.assertEqual(response.status_code, 400)
        result = json.loads(response.data)
        self.assertIn('error', result)
        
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
        
        print("Error handling tests passed")
    
    def test_07_error_handling_invalid_strategy(self):
        """Test error handling for invalid query strategies"""
        print("\nTesting error handling for invalid query strategies...")
        
        # Test invalid query strategy
        invalid_strategy_query = {
            "question": "What functions are available?",
            "project_name": self.project_name,
            "query_strategy": "invalid_strategy"
        }
        
        response = self.client.post(
            '/api/chat',
            data=json.dumps(invalid_strategy_query),
            content_type='application/json'
        )
        
        # Should fall back to auto or handle gracefully
        self.assertIn(response.status_code, [200, 400])
        
        print("Invalid strategy handling test passed")
    
    def test_08_nonexistent_project_query(self):
        """Test querying a nonexistent project"""
        print("\nTesting query for nonexistent project...")
        
        nonexistent_query = {
            "question": "What functions are available?",
            "project_name": "nonexistent_project",
            "query_strategy": "rag"
        }
        
        response = self.client.post(
            '/api/chat',
            data=json.dumps(nonexistent_query),
            content_type='application/json'
        )
        
        # Should handle gracefully, possibly with empty results
        self.assertEqual(response.status_code, 200)
        result = json.loads(response.data)
        
        self.assertIn('response', result)
        self.assertIn('query_strategy', result)
        
        print("Nonexistent project query test passed")
    
    def test_09_complex_multistep_query(self):
        """Test complex multistep queries"""
        print("\nTesting complex multistep query...")
        
        complex_query = {
            "question": "Compare the authentication approaches in JavaScript and PHP code. What are the similarities and differences?",
            "project_name": self.project_name,
            "query_strategy": "auto"
        }
        
        response = self.client.post(
            '/api/chat',
            data=json.dumps(complex_query),
            content_type='application/json'
        )
        
        self.assertEqual(response.status_code, 200)
        result = json.loads(response.data)
        
        # Verify response structure
        self.assertIn('response', result)
        self.assertIn('query_strategy', result)
        self.assertIn('confidence', result)
        
        # Complex queries should have reasonable confidence
        self.assertGreater(result['confidence'], 0.3)
        
        print(f"Complex query response length: {len(result['response'])} characters")
        print(f"Strategy used: {result['query_strategy']}")
        print(f"Confidence: {result['confidence']}")
    
    def test_10_source_attribution_accuracy(self):
        """Test source attribution accuracy"""
        print("\nTesting source attribution accuracy...")
        
        # Query about specific function that should have clear sources
        source_query = {
            "question": "Show me the login function implementation",
            "project_name": self.project_name,
            "query_strategy": "rag"
        }
        
        response = self.client.post(
            '/api/chat',
            data=json.dumps(source_query),
            content_type='application/json'
        )
        
        self.assertEqual(response.status_code, 200)
        result = json.loads(response.data)
        
        # Verify sources are present and contain expected information
        self.assertIsInstance(result['sources'], list)
        
        if result['sources']:
            source = result['sources'][0]
            # Check that source contains expected fields
            self.assertIn('file_path', source)
            self.assertIn('chunk_type', source)
            self.assertIn('language', source)
            
            print(f"Source file: {source.get('file_path', 'N/A')}")
            print(f"Source type: {source.get('chunk_type', 'N/A')}")
            print(f"Source language: {source.get('language', 'N/A')}")
        
        print("Source attribution test passed")
    
    def test_11_query_performance_benchmark(self):
        """Test query performance benchmarks"""
        print("\nTesting query performance benchmarks...")
        
        # Test multiple queries and measure response times
        test_queries = [
            "What functions are defined?",
            "Show me the classes and their methods",
            "How is authentication implemented?",
            "What utility functions are available?"
        ]
        
        response_times = []
        
        for query in test_queries:
            start_time = time.time()
            
            response = self.client.post(
                '/api/chat',
                data=json.dumps({
                    "question": query,
                    "project_name": self.project_name,
                    "query_strategy": "auto"
                }),
                content_type='application/json'
            )
            
            end_time = time.time()
            response_time = end_time - start_time
            response_times.append(response_time)
            
            self.assertEqual(response.status_code, 200)
        
        # Calculate average response time
        avg_response_time = sum(response_times) / len(response_times)
        
        print(f"Average response time: {avg_response_time:.2f} seconds")
        print(f"Fastest response: {min(response_times):.2f} seconds")
        print(f"Slowest response: {max(response_times):.2f} seconds")
        
        # Performance assertion (should respond within 10 seconds)
        self.assertLess(avg_response_time, 10.0, "Average response time too slow")
        
        print("Performance benchmark test passed")
    
    def test_12_concurrent_query_handling(self):
        """Test handling of concurrent queries"""
        print("\nTesting concurrent query handling...")
        
        import threading
        import queue
        
        results_queue = queue.Queue()
        errors_queue = queue.Queue()
        
        def make_query(query_text):
            try:
                response = self.client.post(
                    '/api/chat',
                    data=json.dumps({
                        "question": query_text,
                        "project_name": self.project_name,
                        "query_strategy": "auto"
                    }),
                    content_type='application/json'
                )
                results_queue.put(response)
            except Exception as e:
                errors_queue.put(e)
        
        # Create multiple threads for concurrent queries
        queries = [
            "What functions are available?",
            "Show me the classes",
            "How is authentication done?",
            "What utility functions exist?"
        ]
        
        threads = []
        for query in queries:
            thread = threading.Thread(target=make_query, args=(query,))
            threads.append(thread)
            thread.start()
        
        # Wait for all threads to complete
        for thread in threads:
            thread.join()
        
        # Check results
        successful_responses = 0
        while not results_queue.empty():
            response = results_queue.get()
            self.assertEqual(response.status_code, 200)
            successful_responses += 1
        
        # Check for errors
        errors = []
        while not errors_queue.empty():
            errors.append(errors_queue.get())
        
        self.assertEqual(len(errors), 0, f"Concurrent query errors: {errors}")
        self.assertEqual(successful_responses, len(queries), "Not all concurrent queries succeeded")
        
        print(f"Concurrent query test passed: {successful_responses}/{len(queries)} successful")

if __name__ == '__main__':
    # Run the tests
    print("=== Chat Functionality Test Suite ===")
    print("Testing RAG and Cypher query functionality...")
    print("Make sure the Flask server is running and databases are available")
    print()
    
    unittest.main(verbosity=2)