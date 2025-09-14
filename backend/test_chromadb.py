#!/usr/bin/env python3
"""
Test script to verify ChromaDB functionality
"""
import sys
sys.path.append('/Users/dara/Desktop/codegraphrag/backend')

from chromadb_connection import get_chroma_connection

def test_chromadb():
    print("Testing ChromaDB functionality...")
    
    # Get ChromaDB connection
    chroma_conn = get_chroma_connection()
    
    # Connect to ChromaDB
    if not chroma_conn.connect():
        print("Failed to connect to ChromaDB")
        return False
    
    # Test adding documents
    test_documents = [
        "function helloWorld() { console.log('Hello, World!'); }",
        "class User { constructor(name) { this.name = name; } }",
        "<?php function greet($name) { return 'Hello, ' . $name; } ?>"
    ]
    
    test_metadatas = [
        {"language": "javascript", "type": "function", "file": "test.js"},
        {"language": "javascript", "type": "class", "file": "test.js"},
        {"language": "php", "type": "function", "file": "test.php"}
    ]
    
    test_ids = ["js_1", "js_2", "php_1"]
    
    # Clear any existing test data
    chroma_conn.clear_collection()
    
    # Add test documents
    chroma_conn.add_documents(test_documents, test_metadatas, test_ids)
    
    # Test querying
    query_result = chroma_conn.query("javascript function", n_results=2)
    print(f"Query results for 'javascript function': {query_result}")
    
    # Test filtering by language
    filtered_result = chroma_conn.query("function", n_results=5, where={"language": "php"})
    print(f"Filtered results for PHP functions: {filtered_result}")
    
    # Get collection stats
    stats = chroma_conn.get_collection_stats()
    print(f"Collection stats: {stats}")
    
    print("ChromaDB test completed successfully!")
    return True

if __name__ == "__main__":
    test_chromadb()