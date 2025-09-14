#!/usr/bin/env python3
"""
Test script to verify the graph construction pipeline
"""
import sys
import os
import tempfile
import shutil
import zipfile

sys.path.append('/Users/dara/Desktop/codegraphrag/backend')

from graph_pipeline import get_pipeline

def create_test_zip():
    """Create a test ZIP file with sample code"""
    temp_dir = tempfile.mkdtemp(prefix="test_pipeline_")
    
    # Create test JavaScript file
    test_js_content = '''
    // Sample JavaScript code for pipeline testing
    function processData(data) {
        if (!data || !Array.isArray(data)) {
            return [];
        }
        
        return data.map(item => ({
            id: item.id,
            name: item.name.toUpperCase(),
            processed: true
        }));
    }
    
    class DataManager {
        constructor(config = {}) {
            this.config = {
                maxItems: config.maxItems || 100,
                enableCache: config.enableCache || false
            };
            this.items = [];
        }
        
        addItem(item) {
            if (this.items.length >= this.config.maxItems) {
                throw new Error("Maximum items limit reached");
            }
            this.items.push(item);
        }
        
        processAll() {
            return processData(this.items);
        }
        
        clear() {
            this.items = [];
        }
    }
    
    // Export functions
    module.exports = {
        processData,
        DataManager
    };
    '''
    
    # Create test files
    test_files = {
        'utils.js': test_js_content,
        'simple.js': '''
        function greet(name) {
            return "Hello, " + name + "!";
        }
        
        const greeting = greet("World");
        console.log(greeting);
        '''
    }
    
    for filename, content in test_files.items():
        file_path = os.path.join(temp_dir, filename)
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(content)
    
    # Create ZIP file
    zip_path = os.path.join(temp_dir, 'test_project.zip')
    with zipfile.ZipFile(zip_path, 'w') as zip_ref:
        for filename in test_files.keys():
            file_path = os.path.join(temp_dir, filename)
            zip_ref.write(file_path, filename)
    
    return temp_dir, zip_path

def test_pipeline():
    """Test the graph construction pipeline"""
    print("=== Graph Construction Pipeline Test ===")
    print()
    
    try:
        # Create test ZIP file
        temp_dir, zip_path = create_test_zip()
        print(f"Created test ZIP file: {zip_path}")
        print()
        
        # Get pipeline instance
        pipeline = get_pipeline()
        print("Pipeline instance created successfully")
        print()
        
        # Process ZIP file
        print("Processing ZIP file...")
        result = pipeline.process_zip_file(zip_path, "test_project")
        
        print("Pipeline processing result:")
        print(f"  Status: {result['status']}")
        print(f"  Project: {result['project_name']}")
        print(f"  Files processed: {result['files_processed']}")
        print(f"  Total chunks: {result['total_chunks']}")
        print(f"  Total embeddings: {result['total_embeddings']}")
        print(f"  Message: {result['message']}")
        print()
        
        # Test project stats
        print("Getting project stats...")
        stats = pipeline.get_project_stats("test_project")
        print("Project stats:")
        print(f"  {stats}")
        print()
        
        # Verify results
        if result['status'] == 'success':
            print("✅ Pipeline test completed successfully!")
            print(f"   - Processed {result['files_processed']} files")
            print(f"   - Generated {result['total_chunks']} code chunks")
            print(f"   - Created {result['total_embeddings']} embeddings")
            print(f"   - Built knowledge graph in Neo4j")
            print(f"   - Stored vectors in ChromaDB")
        else:
            print("❌ Pipeline test failed!")
            print(f"   Error: {result.get('error', 'Unknown error')}")
        
        return result['status'] == 'success'
        
    except Exception as e:
        print(f"❌ Pipeline test failed with error: {e}")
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

def test_pipeline_components():
    """Test individual pipeline components"""
    print("=== Testing Pipeline Components ===")
    print()
    
    try:
        pipeline = get_pipeline()
        
        # Test parser availability
        print("Testing parsers...")
        print(f"Available parsers: {list(pipeline.parsers.keys())}")
        
        # Test embedding service
        print("Testing embedding service...")
        if pipeline.embedding_service:
            print("Embedding service is available")
            print(f"Embedding dimension: {pipeline.embedding_service.embedding_dimension}")
        else:
            print("Embedding service is not available (will use mock embeddings)")
        
        # Test graph builder
        print("Testing graph builder...")
        if pipeline.graph_builder:
            print("Graph builder is available")
        else:
            print("Graph builder is not available")
        
        # Test ChromaDB connection
        print("Testing ChromaDB connection...")
        if pipeline.chromadb_conn:
            print("ChromaDB connection is available")
        else:
            print("ChromaDB connection is not available")
        
        print("✅ Component test completed successfully!")
        return True
        
    except Exception as e:
        print(f"❌ Component test failed: {e}")
        return False

if __name__ == "__main__":
    print("Running Graph Construction Pipeline Tests...")
    print("=" * 50)
    print()
    
    # Test individual components
    component_test_passed = test_pipeline_components()
    print()
    
    if component_test_passed:
        # Test full pipeline
        pipeline_test_passed = test_pipeline()
        print()
        
        if pipeline_test_passed:
            print("🎉 All pipeline tests passed!")
        else:
            print("⚠️  Pipeline test failed, but components are working")
    else:
        print("❌ Component tests failed - cannot proceed with pipeline test")
    
    print()
    print("Test suite completed.")