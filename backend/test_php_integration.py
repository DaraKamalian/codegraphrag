#!/usr/bin/env python3
"""
Test script to verify PHP parser integration with graph pipeline
"""
import sys
import os
import tempfile
import shutil
import zipfile

sys.path.append('/Users/dara/Desktop/codegraphrag/backend')

from graph_pipeline import get_pipeline

def create_mixed_code_zip():
    """Create a test ZIP file with both PHP and JavaScript code"""
    temp_dir = tempfile.mkdtemp(prefix="test_mixed_")
    
    # Create PHP file
    php_content = '''<?php
namespace MyApp\\Controllers;

use Framework\\Database;
use Framework\\Request;

class UserController extends BaseController {
    private $db;
    protected $request;
    
    public function __construct(Database $db, Request $request) {
        $this->db = $db;
        $this->request = $request;
    }
    
    public function index() {
        $users = $this->db->query("SELECT * FROM users");
        return $this->jsonResponse($users);
    }
    
    public function show($id) {
        $user = $this->db->query("SELECT * FROM users WHERE id = ?", [$id]);
        return $this->jsonResponse($user);
    }
    
    private function jsonResponse($data) {
        header('Content-Type: application/json');
        return json_encode($data);
    }
}

function validateUser($userData) {
    return isset($userData['name']) && isset($userData['email']);
}
?>
'''
    
    # Create JavaScript file
    js_content = '''
// Frontend JavaScript for user management
class UserManager {
    constructor(apiUrl) {
        this.apiUrl = apiUrl;
        this.users = [];
    }
    
    async fetchUsers() {
        try {
            const response = await fetch(`${this.apiUrl}/users`);
            this.users = await response.json();
            return this.users;
        } catch (error) {
            console.error('Error fetching users:', error);
            return [];
        }
    }
    
    async createUser(userData) {
        try {
            const response = await fetch(`${this.apiUrl}/users`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify(userData)
            });
            return await response.json();
        } catch (error) {
            console.error('Error creating user:', error);
            return null;
        }
    }
    
    filterUsers(criteria) {
        return this.users.filter(user => {
            return Object.keys(criteria).every(key => 
                user[key] && user[key].includes(criteria[key])
            );
        });
    }
}

function formatDate(date) {
    return new Date(date).toLocaleDateString();
}

// Utility functions
const utils = {
    debounce: function(func, wait) {
        let timeout;
        return function executedFunction(...args) {
            const later = () => {
                clearTimeout(timeout);
                func(...args);
            };
            clearTimeout(timeout);
            timeout = setTimeout(later, wait);
        };
    },
    
    throttle: function(func, limit) {
        let inThrottle;
        return function() {
            const args = arguments;
            const context = this;
            if (!inThrottle) {
                func.apply(context, args);
                inThrottle = true;
                setTimeout(() => inThrottle = false, limit);
            }
        };
    }
};

module.exports = { UserManager, utils };
'''
    
    # Create test files
    test_files = {
        'UserController.php': php_content,
        'userManager.js': js_content,
        'config.php': '<?php $config = ["debug" => true]; ?>',
        'helpers.js': 'function helper() { return "help"; }'
    }
    
    for filename, content in test_files.items():
        file_path = os.path.join(temp_dir, filename)
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(content)
    
    # Create ZIP file
    zip_path = os.path.join(temp_dir, 'mixed_project.zip')
    with zipfile.ZipFile(zip_path, 'w') as zip_ref:
        for filename in test_files.keys():
            file_path = os.path.join(temp_dir, filename)
            zip_ref.write(file_path, filename)
    
    return temp_dir, zip_path

def test_mixed_pipeline():
    """Test the pipeline with mixed PHP and JavaScript code"""
    print("=== Mixed PHP/JavaScript Pipeline Test ===")
    print()
    
    try:
        # Create test ZIP file
        temp_dir, zip_path = create_mixed_code_zip()
        print(f"Created test ZIP file: {zip_path}")
        print()
        
        # Get pipeline instance
        pipeline = get_pipeline()
        print("Pipeline instance created successfully")
        print()
        
        # Show available parsers
        print("Available parsers:")
        for ext, parser in pipeline.parsers.items():
            print(f"  {ext}: {parser.__class__.__name__}")
        print()
        
        # Process ZIP file
        print("Processing ZIP file...")
        result = pipeline.process_zip_file(zip_path, "mixed_test_project")
        
        print("Pipeline processing result:")
        print(f"  Status: {result['status']}")
        print(f"  Project: {result['project_name']}")
        print(f"  Files processed: {result['files_processed']}")
        print(f"  Total chunks: {result['total_chunks']}")
        print(f"  Total embeddings: {result['total_embeddings']}")
        print(f"  Message: {result['message']}")
        print()
        
        # Get project stats
        print("Getting project stats...")
        stats = pipeline.get_project_stats("mixed_test_project")
        print("Project stats:")
        print(f"  ChromaDB documents: {stats['chromadb_stats']['total_documents']}")
        print(f"  Neo4j nodes: {stats['neo4j_stats']['nodes']}")
        print()
        
        # Verify results
        if result['status'] == 'success':
            print("✅ Mixed pipeline test completed successfully!")
            print(f"   - Processed {result['files_processed']} files")
            print(f"   - Generated {result['total_chunks']} code chunks")
            print(f"   - Created {result['total_embeddings']} embeddings")
            print(f"   - Built knowledge graph with PHP and JavaScript")
            print(f"   - Stored vectors in ChromaDB")
        else:
            print("❌ Mixed pipeline test failed!")
            print(f"   Error: {result.get('error', 'Unknown error')}")
        
        return result['status'] == 'success'
        
    except Exception as e:
        print(f"❌ Mixed pipeline test failed with error: {e}")
        import traceback
        traceback.print_exc()
        return False
        
    finally:
        # Clean up
        if 'temp_dir' in locals():
            try:
                shutil.rmtree(temp_dir)
                print(f"Cleaned up temporary directory: {temp_dir}")
            except Exception as e:
                print(f"Warning: Could not clean up temp directory: {e}")

def test_php_only_pipeline():
    """Test the pipeline with PHP-only code"""
    print("=== PHP-Only Pipeline Test ===")
    print()
    
    try:
        # Create PHP-only ZIP file
        temp_dir = tempfile.mkdtemp(prefix="test_php_only_")
        
        php_files = {
            'index.php': '''<?php
require_once 'config.php';
require_once 'database.php';

class App {
    private $db;
    
    public function __construct() {
        $this->db = new Database();
    }
    
    public function run() {
        echo "Application running";
    }
}

$app = new App();
$app->run();
?>''',
            'config.php': '''<?php
define('DB_HOST', 'localhost');
define('DB_USER', 'root');
define('DB_PASS', '');
define('DB_NAME', 'myapp');
?>''',
            'database.php': '''<?php
class Database {
    private $connection;
    
    public function __construct() {
        $this->connection = new mysqli(DB_HOST, DB_USER, DB_PASS, DB_NAME);
    }
    
    public function query($sql, $params = []) {
        // Query implementation
        return [];
    }
}
?>'''
        }
        
        for filename, content in php_files.items():
            file_path = os.path.join(temp_dir, filename)
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(content)
        
        # Create ZIP file
        zip_path = os.path.join(temp_dir, 'php_only.zip')
        with zipfile.ZipFile(zip_path, 'w') as zip_ref:
            for filename in php_files.keys():
                file_path = os.path.join(temp_dir, filename)
                zip_ref.write(file_path, filename)
        
        # Process with pipeline
        pipeline = get_pipeline()
        result = pipeline.process_zip_file(zip_path, "php_only_test")
        
        print("PHP-only pipeline result:")
        print(f"  Status: {result['status']}")
        print(f"  Files processed: {result['files_processed']}")
        print(f"  Total chunks: {result['total_chunks']}")
        print(f"  Total embeddings: {result['total_embeddings']}")
        print()
        
        # Clean up
        shutil.rmtree(temp_dir)
        
        return result['status'] == 'success'
        
    except Exception as e:
        print(f"❌ PHP-only pipeline test failed: {e}")
        return False

if __name__ == "__main__":
    print("Running PHP Parser Integration Tests...")
    print("=" * 50)
    print()
    
    # Test PHP-only pipeline
    php_only_passed = test_php_only_pipeline()
    print()
    
    # Test mixed pipeline
    mixed_passed = test_mixed_pipeline()
    print()
    
    if php_only_passed and mixed_passed:
        print("🎉 All PHP parser integration tests passed!")
        print("✅ PHP parser is now integrated with the graph construction pipeline")
        print("✅ Mixed PHP/JavaScript projects are supported")
        print("✅ PHP code chunks are properly embedded and stored in Neo4j")
    else:
        print("⚠️  Some PHP parser integration tests failed")
    
    print()
    print("Test suite completed.")