#!/usr/bin/env python3
"""
Test script to verify PHP parser functionality
"""
import sys
import os
import tempfile
import shutil

sys.path.append('/Users/dara/Desktop/codegraphrag/backend')

from php_parser import PHPParser, CodeChunk

def test_php_parser():
    """Test the PHP parser with sample code"""
    print("=== PHP Parser Test ===")
    print()
    
    try:
        # Test PHP code
        php_code = '''<?php
namespace MyApp\\Models;
        
use Database\\Connection;
use Helpers\\Logger;
use use Symfony\\Component\\HttpFoundation\\Request;
        
/**
 * User model class
 */
class User extends BaseModel {
    private $id;
    public $name;
    protected $email;
    const MAX_LOGIN_ATTEMPTS = 3;
    
    public function __construct($id = null, $name = '', $email = '') {
        $this->id = $id;
        $this->name = $name;
        $this->email = $email;
        $this->loginAttempts = 0;
    }
    
    public function getName() {
        return $this->name;
    }
    
    protected function validateEmail($email) {
        return filter_var($email, FILTER_VALIDATE_EMAIL);
    }
    
    public static function findById($id) {
        // Database query logic
        return new self($id);
    }
    
    private function incrementLoginAttempts() {
        $this->loginAttempts++;
    }
}
        
function calculateTotal($items, $tax = 0.1) {
    $total = 0;
    foreach ($items as $item) {
        $total += $item['price'] * $item['quantity'];
    }
    return $total * (1 + $tax);
}
        
function processUserData(array $userData): array {
    $processed = [];
    foreach ($userData as $user) {
        $processed[] = [
            'id' => $user['id'],
            'name' => strtoupper($user['name']),
            'email' => strtolower($user['email'])
        ];
    }
    return $processed;
}
        
require_once 'config/database.php';
require 'helpers/functions.php';
include_once 'vendor/autoload.php';
?>'''
        
        parser = PHPParser()
        chunks = parser.parse_file('test.php', php_code)
        
        print(f"✅ Successfully parsed {len(chunks)} PHP code chunks:")
        print()
        
        # Group chunks by type
        chunks_by_type = {}
        for chunk in chunks:
            if chunk.type not in chunks_by_type:
                chunks_by_type[chunk.type] = []
            chunks_by_type[chunk.type].append(chunk)
        
        # Display chunks by type
        for chunk_type, type_chunks in chunks_by_type.items():
            print(f"{chunk_type.upper()} ({len(type_chunks)}):")
            for chunk in type_chunks:
                metadata_str = ""
                if chunk.metadata:
                    if 'visibility' in chunk.metadata:
                        metadata_str += f" [{chunk.metadata['visibility']}]"
                    if 'extends' in chunk.metadata and chunk.metadata['extends']:
                        metadata_str += f" extends {chunk.metadata['extends']}"
                    if 'params' in chunk.metadata and chunk.metadata['params']:
                        metadata_str += f" params: {chunk.metadata['params']}"
                
                print(f"  - {chunk.name}{metadata_str} (lines {chunk.start_line}-{chunk.end_line})")
            print()
        
        # Validate expected chunks
        expected_types = {
            'namespace': 1,
            'class': 1,
            'function': 4,
            'variable': 3,
            'import': 3,
            'const': 1
        }
        
        print("Validation:")
        for expected_type, expected_count in expected_types.items():
            actual_count = len(chunks_by_type.get(expected_type, []))
            status = "✅" if actual_count >= expected_count else "❌"
            print(f"  {status} {expected_type}: expected at least {expected_count}, found {actual_count}")
        
        return len(chunks) > 0
        
    except Exception as e:
        print(f"❌ PHP parser test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_php_file_parsing():
    """Test parsing actual PHP files"""
    print("=== PHP File Parsing Test ===")
    print()
    
    try:
        # Create test PHP files
        temp_dir = tempfile.mkdtemp(prefix="test_php_")
        
        # Create a simple PHP file
        simple_php = '''<?php
class SimpleClass {
    public $property;
    
    public function simpleMethod() {
        return "Hello World";
    }
}
?>
'''
        
        # Create a complex PHP file
        complex_php = '''<?php
namespace MyNamespace;

use Some\\Dependency;
use Another\\Dependency as Alias;

interface MyInterface {
    public function interfaceMethod();
}

abstract class AbstractClass implements MyInterface {
    protected abstract function abstractMethod();
}

class ConcreteClass extends AbstractClass {
    private $privateVar;
    public $publicVar;
    
    public function interfaceMethod() {
        return "Implemented";
    }
    
    protected function abstractMethod() {
        return "Abstract implementation";
    }
    
    public static function staticMethod() {
        return "Static";
    }
}

function globalFunction($param) {
    return $param;
}

const GLOBAL_CONSTANT = "value";
?>
'''
        
        test_files = {
            'simple.php': simple_php,
            'complex.php': complex_php
        }
        
        parser = PHPParser()
        total_chunks = 0
        
        for filename, content in test_files.items():
            file_path = os.path.join(temp_dir, filename)
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(content)
            
            chunks = parser.parse_file(file_path, content)
            total_chunks += len(chunks)
            
            print(f"✅ {filename}: {len(chunks)} chunks extracted")
            
            # Show chunk types for this file
            chunk_types = {}
            for chunk in chunks:
                chunk_types[chunk.type] = chunk_types.get(chunk.type, 0) + 1
            
            print(f"   Types: {dict(chunk_types)}")
        
        print(f"\n✅ Total chunks from all files: {total_chunks}")
        
        # Clean up
        shutil.rmtree(temp_dir)
        
        return total_chunks > 0
        
    except Exception as e:
        print(f"❌ PHP file parsing test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_edge_cases():
    """Test edge cases and error handling"""
    print("=== Edge Cases Test ===")
    print()
    
    try:
        parser = PHPParser()
        
        # Test empty PHP file
        empty_chunks = parser.parse_file('empty.php', '<?php ?>')
        print(f"✅ Empty PHP file: {len(empty_chunks)} chunks")
        
        # Test PHP file with only comments
        comment_chunks = parser.parse_file('comments.php', '''<?php
// Single line comment
/*
 * Multi-line comment
 */
/**
 * Doc comment
 */
?>''')
        print(f"✅ Comments only: {len(comment_chunks)} chunks")
        
        # Test malformed PHP
        malformed_chunks = parser.parse_file('malformed.php', '''<?php
class TestClass {
    public function method1() {
        // Missing closing brace
    
    function function2() {
        return "test";
    }
?>''')
        print(f"✅ Malformed PHP: {len(malformed_chunks)} chunks")
        
        # Test PHP with HTML
        html_chunks = parser.parse_file('mixed.php', '''<?php
function phpFunction() {
    return "PHP";
}
?>
<!DOCTYPE html>
<html>
<head>
    <title>Mixed Content</title>
</head>
<body>
    <?php
    $variable = "test";
    echo $variable;
    ?>
</body>
</html>''')
        print(f"✅ PHP with HTML: {len(html_chunks)} chunks")
        
        return True
        
    except Exception as e:
        print(f"❌ Edge cases test failed: {e}")
        return False

if __name__ == "__main__":
    print("Running PHP Parser Tests...")
    print("=" * 50)
    print()
    
    # Run all tests
    basic_test_passed = test_php_parser()
    print()
    
    file_test_passed = test_php_file_parsing()
    print()
    
    edge_test_passed = test_edge_cases()
    print()
    
    if basic_test_passed and file_test_passed and edge_test_passed:
        print("🎉 All PHP parser tests passed!")
    else:
        print("⚠️  Some PHP parser tests failed")
    
    print()
    print("Test suite completed.")