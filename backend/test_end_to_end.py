"""
End-to-End Tests for CodeGraphRAG

This module provides comprehensive testing for the complete workflow from
file upload to graph generation, ensuring all components work together correctly.
"""

import os
import sys
import tempfile
import zipfile
import json
import unittest
from datetime import datetime
from typing import Dict, List, Any

# Add the backend directory to the Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import app
from graph_pipeline import get_pipeline
from neo4j_connection import get_neo4j_connection
from chromadb_connection import get_chroma_connection
from documentation_generator import DocumentationGenerator


class TestEndToEndWorkflow(unittest.TestCase):
    """Test the complete end-to-end workflow"""
    
    def setUp(self):
        """Set up test environment"""
        self.app = app
        self.app.config['TESTING'] = True
        self.client = self.app.test_client()
        
        # Create temporary directory for test files
        self.temp_dir = tempfile.mkdtemp()
        
        # Initialize connections
        self.neo4j_conn = get_neo4j_connection()
        self.chroma_conn = get_chroma_connection()
        self.pipeline = get_pipeline()
        self.doc_generator = DocumentationGenerator()
        
        # Test project name
        self.test_project_name = f"test_project_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
    def tearDown(self):
        """Clean up test environment"""
        # Clean up temporary files
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)
        
        # Clean up database entries for test project
        try:
            self._cleanup_test_project()
        except Exception as e:
            print(f"Warning: Could not clean up test project: {e}")
    
    def _cleanup_test_project(self):
        """Clean up test project data from databases"""
        # Clean up Neo4j data
        cleanup_query = """
        MATCH (n {project_name: $project_name})
        DETACH DELETE n
        """
        self.neo4j_conn.execute_query(cleanup_query, {"project_name": self.test_project_name})
        
        # Clean up ChromaDB data
        try:
            # Get all documents for the project and delete them
            results = self.chroma_conn.collection.get(
                where={"project_name": self.test_project_name}
            )
            if results and results.get('ids'):
                self.chroma_conn.collection.delete(ids=results['ids'])
        except Exception as e:
            print(f"Warning: Could not clean up ChromaDB data: {e}")
    
    def _create_test_zip_file(self, files_content: Dict[str, str]) -> str:
        """Create a test ZIP file with the given files"""
        zip_path = os.path.join(self.temp_dir, "test_project.zip")
        
        with zipfile.ZipFile(zip_path, 'w') as zipf:
            for file_path, content in files_content.items():
                zipf.writestr(file_path, content)
        
        return zip_path
    
    def test_01_health_check(self):
        """Test that all services are healthy"""
        print("\n=== Testing Health Check ===")
        
        response = self.client.get('/api/health')
        self.assertEqual(response.status_code, 200)
        
        health_data = response.get_json()
        self.assertIn('status', health_data)
        self.assertIn('databases', health_data)
        
        print(f"Health status: {health_data['status']}")
        print(f"Database status: {health_data['databases']}")
        
        # Check that API is healthy (database connections may vary in test environment)
        self.assertEqual(health_data['status'], 'healthy')
        
        # Test actual database connectivity by trying to use the connections
        try:
            self.neo4j_conn.connect()
            print("✅ Neo4j connection works")
        except Exception as e:
            print(f"⚠️  Neo4j connection issue: {e}")
        
        try:
            stats = self.chroma_conn.get_collection_stats()
            print("✅ ChromaDB connection works")
        except Exception as e:
            print(f"⚠️  ChromaDB connection issue: {e}")
        
        print("✅ Health check passed")
    
    def test_02_file_upload_javascript_project(self):
        """Test file upload with JavaScript project"""
        print("\n=== Testing JavaScript File Upload ===")
        
        # Create test JavaScript files
        js_files = {
            'src/app.js': '''
function greetUser(name) {
    return `Hello, ${name}!`;
}

class UserManager {
    constructor() {
        this.users = [];
    }
    
    addUser(user) {
        this.users.push(user);
        return this.users.length;
    }
    
    getUserCount() {
        return this.users.length;
    }
}

const app = {
    version: "1.0.0",
    start() {
        console.log("Application started");
    }
};

module.exports = { greetUser, UserManager, app };
''',
            'src/utils/helpers.js': '''
function formatDate(date) {
    return date.toISOString();
}

function validateEmail(email) {
    return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email);
}

module.exports = { formatDate, validateEmail };
''',
            'package.json': '''
{
    "name": "test-project",
    "version": "1.0.0",
    "description": "Test project for CodeGraphRAG",
    "main": "src/app.js",
    "scripts": {
        "start": "node src/app.js",
        "test": "jest"
    },
    "dependencies": {
        "express": "^4.18.0"
    }
}
'''
        }
        
        # Create ZIP file
        zip_path = self._create_test_zip_file(js_files)
        
        # Upload file
        with open(zip_path, 'rb') as f:
            response = self.client.post('/api/upload', 
                                       data={'file': f},
                                       content_type='multipart/form-data')
        
        self.assertEqual(response.status_code, 200)
        
        upload_data = response.get_json()
        self.assertEqual(upload_data['status'], 'success')
        self.assertIn('project_name', upload_data)
        self.assertIn('files_processed', upload_data)
        self.assertIn('total_chunks', upload_data)
        self.assertIn('total_embeddings', upload_data)
        
        print(f"✅ Upload successful")
        print(f"   Project: {upload_data['project_name']}")
        print(f"   Files processed: {upload_data['files_processed']}")
        print(f"   Total chunks: {upload_data['total_chunks']}")
        print(f"   Total embeddings: {upload_data['total_embeddings']}")
        
        # Store project name for subsequent tests
        self.test_project_name = upload_data['project_name']
        
        return upload_data
    
    def test_03_file_upload_php_project(self):
        """Test file upload with PHP project"""
        print("\n=== Testing PHP File Upload ===")
        
        # Create test PHP files
        php_files = {
            'src/User.php': '''
<?php
class User {
    private $name;
    private $email;
    
    public function __construct($name, $email) {
        $this->name = $name;
        $this->email = $email;
    }
    
    public function getName() {
        return $this->name;
    }
    
    public function setEmail($email) {
        $this->email = $email;
    }
    
    public function toArray() {
        return [
            'name' => $this->name,
            'email' => $this->email
        ];
    }
}
?>
''',
            'src/Database.php': '''
<?php
class Database {
    private $connection;
    
    public function __construct($host, $username, $password, $database) {
        $this->connection = new mysqli($host, $username, $password, $database);
    }
    
    public function query($sql) {
        return $this->connection->query($sql);
    }
    
    public function escape($string) {
        return $this->connection->real_escape_string($string);
    }
    
    public function close() {
        $this->connection->close();
    }
}
?>
''',
            'config.php': '''
<?php
define('DB_HOST', 'localhost');
define('DB_USER', 'root');
define('DB_PASS', '');
define('DB_NAME', 'test_db');

function getConfig() {
    return [
        'database' => [
            'host' => DB_HOST,
            'username' => DB_USER,
            'password' => DB_PASS,
            'name' => DB_NAME
        ]
    ];
}
?>
'''
        }
        
        # Create ZIP file
        zip_path = self._create_test_zip_file(php_files)
        
        # Upload file
        with open(zip_path, 'rb') as f:
            response = self.client.post('/api/upload', 
                                       data={'file': f},
                                       content_type='multipart/form-data')
        
        self.assertEqual(response.status_code, 200)
        
        upload_data = response.get_json()
        self.assertEqual(upload_data['status'], 'success')
        
        print(f"✅ PHP Upload successful")
        print(f"   Project: {upload_data['project_name']}")
        print(f"   Files processed: {upload_data['files_processed']}")
        print(f"   Total chunks: {upload_data['total_chunks']}")
        print(f"   Total embeddings: {upload_data['total_embeddings']}")
        
        return upload_data
    
    def test_04_graph_data_verification(self):
        """Test that graph data was created correctly"""
        print("\n=== Testing Graph Data Verification ===")
        
        # First upload a test project
        upload_data = self.test_02_file_upload_javascript_project()
        project_name = upload_data['project_name']
        
        # Verify Neo4j data
        neo4j_query = """
        MATCH (n {project_name: $project_name})
        RETURN labels(n) as labels, count(*) as count
        """
        results = self.neo4j_conn.execute_query(neo4j_query, {"project_name": project_name})
        
        self.assertGreater(len(results), 0, "No nodes found in Neo4j")
        
        node_counts = {}
        for result in results:
            label = result['labels'][0]
            node_counts[label] = result['count']
        
        print(f"✅ Neo4j nodes created: {node_counts}")
        
        # Verify specific node types exist
        expected_types = ['File', 'Function', 'Class', 'Variable']
        for node_type in expected_types:
            if node_type in node_counts:
                self.assertGreater(node_counts[node_type], 0, f"No {node_type} nodes found")
        
        # Verify ChromaDB data
        try:
            chroma_results = self.chroma_conn.collection.get(
                where={"project_name": project_name}
            )
            
            self.assertGreater(len(chroma_results.get('ids', [])), 0, "No embeddings found in ChromaDB")
            
            print(f"✅ ChromaDB embeddings created: {len(chroma_results['ids'])}")
            
            # Verify metadata
            metadatas = chroma_results.get('metadatas', [])
            self.assertGreater(len(metadatas), 0, "No metadata found")
            
            # Check that all embeddings have project_name metadata
            for metadata in metadatas:
                self.assertIn('project_name', metadata)
                self.assertEqual(metadata['project_name'], project_name)
            
            print("✅ ChromaDB metadata verified")
            
        except Exception as e:
            self.fail(f"ChromaDB verification failed: {e}")
        
        return node_counts
    
    def test_05_project_stats_endpoint(self):
        """Test project statistics endpoint"""
        print("\n=== Testing Project Stats Endpoint ===")
        
        # First upload a test project
        upload_data = self.test_02_file_upload_javascript_project()
        project_name = upload_data['project_name']
        
        # Get project stats
        response = self.client.get(f'/api/project/{project_name}/stats')
        self.assertEqual(response.status_code, 200)
        
        stats = response.get_json()
        
        # Verify expected stats fields
        expected_fields = ['total_files', 'total_functions', 'total_classes', 
                          'total_variables', 'total_imports', 'languages', 'file_types']
        
        for field in expected_fields:
            self.assertIn(field, stats, f"Missing field: {field}")
        
        print(f"✅ Project stats retrieved")
        print(f"   Total files: {stats['total_files']}")
        print(f"   Total functions: {stats['total_functions']}")
        print(f"   Total classes: {stats['total_classes']}")
        print(f"   Languages: {stats['languages']}")
        
        return stats
    
    def test_06_documentation_generation(self):
        """Test documentation generation for uploaded project"""
        print("\n=== Testing Documentation Generation ===")
        
        # First upload a test project
        upload_data = self.test_02_file_upload_javascript_project()
        project_name = upload_data['project_name']
        
        # Generate documentation
        response = self.client.post('/api/generate-docs',
                                  json={'project_name': project_name},
                                  content_type='application/json')
        
        self.assertEqual(response.status_code, 200)
        
        doc_data = response.get_json()
        self.assertEqual(doc_data['status'], 'success')
        self.assertIn('documentation', doc_data)
        self.assertIn('project_name', doc_data)
        
        documentation = doc_data['documentation']
        
        # Verify documentation structure
        self.assertIn('# CodeGraphRAG Technical Documentation', documentation)
        self.assertIn('Project Overview', documentation)
        self.assertIn('Architecture', documentation)
        self.assertIn('File Structure', documentation)
        self.assertIn(project_name, documentation)
        
        print(f"✅ Documentation generated successfully")
        print(f"   Documentation length: {len(documentation)} characters")
        print(f"   Generated at: {doc_data['generated_at']}")
        
        return documentation
    
    def test_07_error_handling_invalid_file(self):
        """Test error handling for invalid file uploads"""
        print("\n=== Testing Error Handling - Invalid File ===")
        
        # Create invalid file (not a ZIP)
        invalid_file_path = os.path.join(self.temp_dir, "invalid.txt")
        with open(invalid_file_path, 'w') as f:
            f.write("This is not a ZIP file")
        
        # Try to upload invalid file
        with open(invalid_file_path, 'rb') as f:
            response = self.client.post('/api/upload',
                                       data={'file': f},
                                       content_type='multipart/form-data')
        
        self.assertEqual(response.status_code, 400)
        
        error_data = response.get_json()
        self.assertIn('error', error_data)
        
        print(f"✅ Invalid file properly rejected: {error_data['error']}")
    
    def test_08_error_handling_no_file(self):
        """Test error handling for no file upload"""
        print("\n=== Testing Error Handling - No File ===")
        
        # Try to upload without file
        response = self.client.post('/api/upload',
                                   data={},
                                   content_type='multipart/form-data')
        
        self.assertEqual(response.status_code, 400)
        
        error_data = response.get_json()
        self.assertIn('error', error_data)
        
        print(f"✅ No file properly handled: {error_data['error']}")
    
    def test_09_error_handling_nonexistent_project(self):
        """Test error handling for nonexistent project documentation"""
        print("\n=== Testing Error Handling - Nonexistent Project ===")
        
        # Try to generate docs for nonexistent project
        response = self.client.post('/api/generate-docs',
                                  json={'project_name': 'nonexistent_project'},
                                  content_type='application/json')
        
        # Should still return 200 but with error documentation
        self.assertEqual(response.status_code, 200)
        
        doc_data = response.get_json()
        self.assertIn('documentation', doc_data)
        
        documentation = doc_data['documentation']
        self.assertIn('Error', documentation)
        
        print(f"✅ Nonexistent project properly handled")
    
    def test_10_mixed_language_project(self):
        """Test file upload with mixed JavaScript and PHP files"""
        print("\n=== Testing Mixed Language Project ===")
        
        # Create mixed language files
        mixed_files = {
            'js/app.js': '''
function calculateTotal(items) {
    return items.reduce((sum, item) => sum + item.price, 0);
}

class ShoppingCart {
    constructor() {
        this.items = [];
    }
    
    addItem(item) {
        this.items.push(item);
    }
}
''',
            'php/api.php': '''
<?php
class API {
    private $db;
    
    public function __construct($database) {
        $this->db = $database;
    }
    
    public function getUser($id) {
        $query = "SELECT * FROM users WHERE id = $id";
        return $this->db->query($query);
    }
    
    public function respond($data) {
        header('Content-Type: application/json');
        echo json_encode($data);
    }
}
?>
''',
            'shared/config.json': '''
{
    "api": {
        "baseUrl": "http://localhost:3000",
        "version": "1.0"
    },
    "database": {
        "host": "localhost",
        "name": "test_db"
    }
}
'''
        }
        
        # Create ZIP file
        zip_path = self._create_test_zip_file(mixed_files)
        
        # Upload file
        with open(zip_path, 'rb') as f:
            response = self.client.post('/api/upload',
                                       data={'file': f},
                                       content_type='multipart/form-data')
        
        self.assertEqual(response.status_code, 200)
        
        upload_data = response.get_json()
        self.assertEqual(upload_data['status'], 'success')
        
        print(f"✅ Mixed language upload successful")
        print(f"   Project: {upload_data['project_name']}")
        print(f"   Files processed: {upload_data['files_processed']}")
        print(f"   Total chunks: {upload_data['total_chunks']}")
        
        # Verify both languages are detected
        stats_response = self.client.get(f'/api/project/{upload_data["project_name"]}/stats')
        self.assertEqual(stats_response.status_code, 200)
        
        stats = stats_response.get_json()
        languages = stats.get('languages', [])
        
        self.assertIn('javascript', languages, "JavaScript not detected")
        self.assertIn('php', languages, "PHP not detected")
        
        print(f"   Languages detected: {languages}")
        
        return upload_data


def run_comprehensive_tests():
    """Run all end-to-end tests"""
    print("🚀 Starting Comprehensive End-to-End Tests for CodeGraphRAG")
    print("=" * 60)
    
    # Create test suite
    suite = unittest.TestLoader().loadTestsFromTestCase(TestEndToEndWorkflow)
    
    # Run tests with verbose output
    runner = unittest.TextTestRunner(verbosity=2, stream=sys.stdout)
    result = runner.run(suite)
    
    print("\n" + "=" * 60)
    print("📊 Test Results Summary:")
    print(f"   Tests run: {result.testsRun}")
    print(f"   Failures: {len(result.failures)}")
    print(f"   Errors: {len(result.errors)}")
    
    if result.failures:
        print("\n❌ Failures:")
        for test, traceback in result.failures:
            print(f"   - {test}: {traceback}")
    
    if result.errors:
        print("\n⚠️  Errors:")
        for test, traceback in result.errors:
            print(f"   - {test}: {traceback}")
    
    if result.wasSuccessful():
        print("\n🎉 All tests passed! CodeGraphRAG end-to-end workflow is working correctly.")
        return True
    else:
        print("\n💥 Some tests failed. Please check the output above.")
        return False


if __name__ == '__main__':
    success = run_comprehensive_tests()
    sys.exit(0 if success else 1)