#!/usr/bin/env python3
"""
Test script to verify Neo4j schema and graph builder
"""
import sys
sys.path.append('/Users/dara/Desktop/codegraphrag/backend')

from neo4j_schema import get_neo4j_schema, get_graph_builder
from javascript_parser import JavaScriptParser

def test_neo4j_schema():
    print("Testing Neo4j schema...")
    
    try:
        # Get schema instance
        schema = get_neo4j_schema()
        
        # Get schema information
        schema_info = schema.get_schema_info()
        
        print("Schema Information:")
        print(f"Node Types: {list(schema_info['nodes'].keys())}")
        print(f"Relationship Types: {list(schema_info['relationships'].keys())}")
        print()
        
        print("Node Descriptions:")
        for node_type, description in schema_info['nodes'].items():
            print(f"  {node_type}: {description}")
        print()
        
        print("Relationship Descriptions:")
        for rel_type, description in schema_info['relationships'].items():
            print(f"  {rel_type}: {description}")
        print()
        
        print("Schema test completed successfully!")
        return True
        
    except Exception as e:
        print(f"Error testing Neo4j schema: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_graph_builder():
    print("Testing graph builder...")
    
    try:
        # Get graph builder instance
        builder = get_graph_builder()
        
        # Test with sample JavaScript code
        js_code = '''
        // Sample code for graph building
        function calculateTotal(items) {
            return items.reduce((sum, item) => sum + item.price, 0);
        }
        
        class ShoppingCart {
            constructor(user) {
                this.user = user;
                this.items = [];
            }
            
            addItem(item) {
                this.items.push(item);
            }
            
            getTotal() {
                return calculateTotal(this.items);
            }
        }
        
        const API_URL = 'https://api.example.com/api';
        '''
        
        # Parse JavaScript code
        parser = JavaScriptParser()
        chunks = parser.parse_file('test_shopping.js', js_code)
        
        print(f"Parsed {len(chunks)} code chunks:")
        for i, chunk in enumerate(chunks, 1):
            print(f"  {i}. {chunk.type}: {chunk.name}")
        print()
        
        # Test graph building (without actually creating nodes)
        print("Testing graph building logic...")
        
        # Test node label generation
        print("Node Labels:")
        for chunk in chunks:
            labels = builder._get_node_labels(chunk)
            print(f"  {chunk.type}: {labels}")
        print()
        
        # Test property generation
        print("Node Properties Sample:")
        for chunk in chunks[:2]:  # Show first 2
            props = builder._get_node_properties(chunk)
            print(f"  {chunk.type} '{chunk.name}':")
            for key, value in props.items():
                if isinstance(value, str) and len(value) > 50:
                    print(f"    {key}: {value[:50]}...")
                else:
                    print(f"    {key}: {value}")
            print()
        
        # Test language detection
        print("Language Detection:")
        test_files = ['test.js', 'app.php', 'component.jsx', 'styles.css']
        for file in test_files:
            import os
            ext = os.path.splitext(file)[1]
            lang = builder._detect_language(ext)
            print(f"  {file} -> {lang}")
        
        print("Graph builder test completed successfully!")
        return True
        
    except Exception as e:
        print(f"Error testing graph builder: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_full_schema_creation():
    print("Testing full schema creation...")
    
    try:
        # Get schema instance
        schema = get_neo4j_schema()
        
        # Clear database first
        schema.clear_database()
        
        # Create schema
        schema.create_schema()
        
        # Verify schema was created
        print("Verifying schema creation...")
        
        # Check constraints
        constraints_query = "SHOW CONSTRAINTS"
        constraints = schema.neo4j_conn.execute_query(constraints_query)
        print(f"Created {len(constraints)} constraints:")
        for constraint in constraints:
            print(f"  - {constraint['name']}: {constraint['type']}")
        print()
        
        # Check indexes
        indexes_query = "SHOW INDEXES"
        indexes = schema.neo4j_conn.execute_query(indexes_query)
        print(f"Created {len(indexes)} indexes:")
        for index in indexes:
            print(f"  - {index['name']}: {index['type']}")
        
        print("Full schema creation test completed successfully!")
        return True
        
    except Exception as e:
        print(f"Error testing full schema creation: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    print("=== Neo4j Schema Test Suite ===")
    print()
    
    # Test schema information
    if not test_neo4j_schema():
        print("Schema test failed!")
        exit(1)
    print()
    
    # Test graph builder
    if not test_graph_builder():
        print("Graph builder test failed!")
        exit(1)
    print()
    
    # Test full schema creation (optional - requires database)
    print("Note: Full schema creation test requires Neo4j database connection.")
    print("Skipping actual database creation for safety.")
    print()
    
    print("All Neo4j schema tests completed successfully!")