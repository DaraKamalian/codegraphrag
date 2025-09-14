#!/usr/bin/env python3
"""
Test script to verify embedding service functionality
"""
import sys
sys.path.append('/Users/dara/Desktop/codegraphrag/backend')

from embedding_service import get_embedding_service
from javascript_parser import JavaScriptParser

def test_embedding_service():
    print("Testing embedding service...")
    
    try:
        # Test the service structure without making API calls
        from embedding_service import EmbeddingService, EmbeddingResult
        
        # Test service initialization
        print("Testing service initialization...")
        
        # Test data structures
        print("Testing data structures...")
        
        # Create a mock embedding result
        mock_result = EmbeddingResult(
            text="function test() { return true; }",
            embedding=[0.1] * 3072,  # Mock 3072-dimensional embedding
            metadata={"type": "function", "language": "javascript"},
            token_count=10
        )
        
        print(f"EmbeddingResult created successfully:")
        print(f"  Text: {mock_result.text}")
        print(f"  Embedding length: {len(mock_result.embedding)}")
        print(f"  Token count: {mock_result.token_count}")
        print(f"  Metadata: {mock_result.metadata}")
        print()
        
        # Test text truncation
        print("Testing text truncation...")
        service = EmbeddingService()
        long_text = "A" * 50000  # Very long text
        truncated = service._truncate_text(long_text)
        print(f"Original length: {len(long_text)}")
        print(f"Truncated length: {len(truncated)}")
        print()
        
        # Test enhanced code text creation
        print("Testing enhanced code text creation...")
        from javascript_parser import JavaScriptParser, CodeChunk
        
        # Create a mock code chunk
        mock_chunk = CodeChunk(
            id="test_function",
            code="function greet(name) { return 'Hello, ' + name; }",
            language="javascript",
            type="function",
            name="greet",
            file_path="test.js",
            start_line=1,
            end_line=3,
            metadata={"params": ["name"]}
        )
        
        enhanced_text = service._create_enhanced_code_text(mock_chunk)
        print("Enhanced code text:")
        print(enhanced_text)
        print()
        
        # Test similarity calculation
        print("Testing similarity calculation...")
        embedding1 = [1.0, 0.0, 0.0]
        embedding2 = [0.9, 0.1, 0.0]
        similarity = service.calculate_similarity(embedding1, embedding2)
        print(f"Similarity between [1,0,0] and [0.9,0.1,0]: {similarity:.4f}")
        
        print("Embedding service structure test completed successfully!")
        return True
        
    except Exception as e:
        print(f"Error testing embedding service: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    test_embedding_service()