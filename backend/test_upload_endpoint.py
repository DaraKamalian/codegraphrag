#!/usr/bin/env python3
"""
Test script to verify the file upload endpoint
"""
import sys
import os
import tempfile
import shutil
import zipfile
import requests
import json

def create_test_zip():
    """Create a test ZIP file with sample code"""
    temp_dir = tempfile.mkdtemp(prefix="test_upload_")
    
    # Create test JavaScript file
    test_js_content = '''
    // Test JavaScript file for upload
    function calculateTotal(items) {
        return items.reduce((sum, item) => sum + item.price, 0);
    }
    
    class Calculator {
        constructor() {
            this.history = [];
        }
        
        add(a, b) {
            const result = a + b;
            this.history.push(`${a} + ${b} = ${result}`);
            return result;
        }
        
        multiply(a, b) {
            const result = a * b;
            this.history.push(`${a} * ${b} = ${result}`);
            return result;
        }
        
        getHistory() {
            return this.history;
        }
    }
    
    module.exports = { calculateTotal, Calculator };
    '''
    
    # Create test files
    test_files = {
        'calculator.js': test_js_content,
        'utils.js': '''
        function formatDate(date) {
            return date.toISOString().split('T')[0];
        }
        
        function generateId() {
            return Math.random().toString(36).substr(2, 9);
        }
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

def test_upload_endpoint():
    """Test the file upload endpoint"""
    print("=== File Upload Endpoint Test ===")
    print()
    
    try:
        # Create test ZIP file
        temp_dir, zip_path = create_test_zip()
        print(f"Created test ZIP file: {zip_path}")
        print()
        
        # Test file upload
        print("Testing file upload...")
        
        with open(zip_path, 'rb') as f:
            files = {'file': ('test_project.zip', f, 'application/zip')}
            response = requests.post('http://localhost:5001/api/upload', files=files)
        
        print(f"Response status: {response.status_code}")
        
        if response.status_code == 200:
            result = response.json()
            print("Upload successful!")
            print(f"Project name: {result.get('project_name')}")
            print(f"Files processed: {result.get('files_processed')}")
            print(f"Total chunks: {result.get('total_chunks')}")
            print(f"Total embeddings: {result.get('total_embeddings')}")
            print()
            
            # Verify project was created
            print("Verifying project creation...")
            pipeline_response = requests.get(f"http://localhost:5001/api/project/{result.get('project_name')}/stats")
            
            if pipeline_response.status_code == 200:
                stats = pipeline_response.json()
                print("Project stats:")
                print(json.dumps(stats, indent=2))
            else:
                print(f"Could not get project stats: {pipeline_response.status_code}")
            
            return True
            
        else:
            print("Upload failed!")
            print(f"Error: {response.text}")
            return False
            
    except Exception as e:
        print(f"❌ Upload test failed: {e}")
        return False
        
    finally:
        # Clean up
        if 'temp_dir' in locals():
            try:
                shutil.rmtree(temp_dir)
                print(f"Cleaned up temporary directory: {temp_dir}")
            except Exception as e:
                print(f"Warning: Could not clean up temp directory: {e}")

def test_upload_validation():
    """Test upload validation"""
    print("=== Upload Validation Test ===")
    print()
    
    # Test invalid file type
    print("Testing invalid file type...")
    files = {'file': ('test.txt', b'not a zip file', 'text/plain')}
    response = requests.post('http://localhost:5001/api/upload', files=files)
    
    print(f"Response status: {response.status_code}")
    if response.status_code == 400:
        print("✅ Invalid file type correctly rejected")
    else:
        print(f"❌ Expected 400, got {response.status_code}")
        print(f"Response: {response.text}")
    
    # Test no file
    print("\nTesting no file...")
    response = requests.post('http://localhost:5001/api/upload', files={})
    
    print(f"Response status: {response.status_code}")
    if response.status_code == 400:
        print("✅ No file correctly rejected")
    else:
        print(f"❌ Expected 400, got {response.status_code}")
        print(f"Response: {response.text}")
    
    print()

if __name__ == "__main__":
    print("Running File Upload Endpoint Tests...")
    print("=" * 50)
    print()
    
    # Check if server is running
    try:
        health_response = requests.get('http://localhost:5001/api/health')
        if health_response.status_code == 200:
            health = health_response.json()
            print(f"Server is running: {health['status']}")
            print()
            
            # Run validation tests
            test_upload_validation()
            
            # Run upload test
            upload_success = test_upload_endpoint()
            
            if upload_success:
                print("🎉 File upload endpoint test passed!")
            else:
                print("⚠️  File upload endpoint test failed")
            
        else:
            print(f"❌ Server health check failed: {health_response.status_code}")
            
    except requests.exceptions.ConnectionError:
        print("❌ Could not connect to server at http://localhost:5001")
        print("Please make sure the Flask server is running:")
        print("  python app.py")
    
    print()
    print("Test suite completed.")