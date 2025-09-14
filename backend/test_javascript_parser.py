#!/usr/bin/env python3
"""
Test script to verify JavaScript AST parser
"""
import sys
sys.path.append('/Users/dara/Desktop/codegraphrag/backend')

from javascript_parser import JavaScriptParser

def test_javascript_parser():
    print("Testing JavaScript AST parser...")
    
    # Sample JavaScript code
    js_code = '''
// Utility functions
function greet(name) {
    return "Hello, " + name + "!";
}

// Arrow function
const multiply = function(a, b) {
    return a * b;
};

// Class definition
class User {
    constructor(name, email) {
        this.name = name;
        this.email = email;
    }
    
    getInfo() {
        return this.name + " (" + this.email + ")";
    }
}

// Variable declarations
var counter = 0;
var API_URL = 'https://api.example.com';
'''
    
    # Create parser instance
    parser = JavaScriptParser()
    
    # Parse the code
    chunks = parser.parse_file('test.js', js_code)
    
    print(f"Found {len(chunks)} code chunks:")
    print()
    
    for i, chunk in enumerate(chunks, 1):
        print(f"Chunk {i}:")
        print(f"  Type: {chunk.type}")
        print(f"  Name: {chunk.name}")
        print(f"  Language: {chunk.language}")
        print(f"  Lines: {chunk.start_line}-{chunk.end_line}")
        print(f"  Code: {chunk.code[:100]}...")
        if chunk.metadata:
            print(f"  Metadata: {chunk.metadata}")
        print()
    
    return True

if __name__ == "__main__":
    test_javascript_parser()