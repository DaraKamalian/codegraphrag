#!/usr/bin/env python3
"""
Similarity Search Service for CodeGraphRAG

This module provides similarity search functionality using ChromaDB
for the RAG (Retrieval-Augmented Generation) pipeline.
"""

import sys
import logging
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass

# Add project root to path
sys.path.append('/Users/dara/Desktop/codegraphrag/backend')

from chromadb_connection import get_chroma_connection
from embedding_service import get_embedding_service

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

@dataclass
class SearchResult:
    """Represents a similarity search result"""
    id: str
    text: str
    metadata: Dict[str, Any]
    similarity: float
    chunk_type: str
    chunk_name: str
    file_path: str
    language: str
    start_line: int
    end_line: int

class SimilaritySearchService:
    """Provides similarity search functionality for code chunks"""
    
    def __init__(self):
        self.chroma_conn = get_chroma_connection()
        self.embedding_service = get_embedding_service()
        self.collection = self.chroma_conn.collection
    
    def search_similar_code(
        self, 
        query: str, 
        n_results: int = 5,
        project_name: Optional[str] = None,
        language: Optional[str] = None,
        chunk_type: Optional[str] = None,
        min_similarity: float = 0.0
    ) -> List[SearchResult]:
        """
        Search for similar code chunks based on semantic similarity
        
        Args:
            query: The search query text
            n_results: Number of results to return
            project_name: Filter by specific project
            language: Filter by programming language
            chunk_type: Filter by chunk type (function, class, etc.)
            min_similarity: Minimum similarity threshold (0.0 to 1.0)
        
        Returns:
            List of SearchResult objects
        """
        try:
            # Generate embedding for the query
            query_embedding = self._generate_query_embedding(query)
            
            # Build filter conditions
            where_filter = self._build_filter(project_name, language, chunk_type)
            
            # Perform similarity search
            results = self.collection.query(
                query_embeddings=[query_embedding],
                n_results=n_results,
                where=where_filter
            )
            
            # Convert to SearchResult objects
            search_results = []
            if results and 'documents' in results and results['documents']:
                for i in range(len(results['documents'][0])):
                    doc_text = results['documents'][0][i]
                    metadata = results['metadatas'][0][i] if 'metadatas' in results else {}
                    distance = results['distances'][0][i] if 'distances' in results else 1.0
                    
                    # Convert distance to similarity score (lower distance = higher similarity)
                    similarity = max(0.0, 1.0 - distance)
                    
                    # Apply minimum similarity threshold
                    if similarity >= min_similarity:
                        search_result = SearchResult(
                            id=results['ids'][0][i] if 'ids' in results else f"result_{i}",
                            text=doc_text,
                            metadata=metadata,
                            similarity=similarity,
                            chunk_type=metadata.get('chunk_type', 'unknown'),
                            chunk_name=metadata.get('chunk_name', 'unknown'),
                            file_path=metadata.get('file_path', 'unknown'),
                            language=metadata.get('language', 'unknown'),
                            start_line=metadata.get('start_line', 0),
                            end_line=metadata.get('end_line', 0)
                        )
                        search_results.append(search_result)
            
            logger.info(f"Found {len(search_results)} similar code chunks for query: '{query[:50]}...'")
            return search_results
            
        except Exception as e:
            logger.error(f"Error in similarity search: {e}")
            return []
    
    def search_by_functionality(
        self,
        functionality: str,
        n_results: int = 5,
        project_name: Optional[str] = None,
        language: Optional[str] = None
    ) -> List[SearchResult]:
        """
        Search for code chunks that provide specific functionality
        
        Args:
            functionality: Description of the functionality (e.g., "authentication", "database connection")
            n_results: Number of results to return
            project_name: Filter by specific project
            language: Filter by programming language
        
        Returns:
            List of SearchResult objects
        """
        # Create enhanced query for functionality search
        enhanced_query = f"""
        Code that provides {functionality} functionality.
        This includes functions, classes, or methods that implement {functionality}.
        Look for patterns related to {functionality} in the code structure and logic.
        """
        
        return self.search_similar_code(
            query=enhanced_query,
            n_results=n_results,
            project_name=project_name,
            language=language
        )
    
    def search_similar_functions(
        self,
        function_signature: str,
        n_results: int = 5,
        project_name: Optional[str] = None
    ) -> List[SearchResult]:
        """
        Search for functions with similar signatures or functionality
        
        Args:
            function_signature: Function signature or description
            n_results: Number of results to return
            project_name: Filter by specific project
        
        Returns:
            List of SearchResult objects filtered to functions only
        """
        # Create enhanced query for function similarity
        enhanced_query = f"""
        Function with signature or behavior similar to: {function_signature}
        Look for functions that take similar parameters, return similar types,
        or provide equivalent functionality.
        """
        
        results = self.search_similar_code(
            query=enhanced_query,
            n_results=n_results * 2,  # Get more results since we'll filter
            project_name=project_name,
            chunk_type="function"
        )
        
        return results[:n_results]
    
    def search_related_classes(
        self,
        class_name: str,
        n_results: int = 5,
        project_name: Optional[str] = None
    ) -> List[SearchResult]:
        """
        Search for classes that are related to the given class name
        
        Args:
            class_name: Name of the class to find related classes for
            n_results: Number of results to return
            project_name: Filter by specific project
        
        Returns:
            List of SearchResult objects filtered to classes only
        """
        # Create enhanced query for class relationships
        enhanced_query = f"""
        Classes related to {class_name}. This includes:
        - Classes that inherit from {class_name}
        - Classes that {class_name} inherits from
        - Classes that use or interact with {class_name}
        - Classes with similar functionality to {class_name}
        """
        
        results = self.search_similar_code(
            query=enhanced_query,
            n_results=n_results * 2,  # Get more results since we'll filter
            project_name=project_name,
            chunk_type="class"
        )
        
        return results[:n_results]
    
    def get_code_context(
        self,
        chunk_id: str,
        context_size: int = 3
    ) -> Dict[str, Any]:
        """
        Get context around a specific code chunk
        
        Args:
            chunk_id: ID of the code chunk
            context_size: Number of related chunks to include as context
        
        Returns:
            Dictionary containing the chunk and its context
        """
        try:
            # Get the specific chunk
            chunk_result = self.collection.get(ids=[chunk_id])
            
            if not chunk_result or not chunk_result['ids']:
                return {"error": "Chunk not found"}
            
            chunk_metadata = chunk_result['metadatas'][0]
            chunk_text = chunk_result['documents'][0]
            
            # Find related chunks from the same file
            file_path = chunk_metadata.get('file_path')
            project_name = chunk_metadata.get('project_name')
            
            related_chunks = self.search_similar_code(
                query=chunk_text,
                n_results=context_size + 1,  # +1 to include the original chunk
                project_name=project_name,
                language=chunk_metadata.get('language')
            )
            
            # Filter out the original chunk
            context_chunks = [c for c in related_chunks if c.id != chunk_id][:context_size]
            
            return {
                "chunk": {
                    "id": chunk_id,
                    "text": chunk_text,
                    "metadata": chunk_metadata
                },
                "context": context_chunks,
                "file_path": file_path,
                "project_name": project_name
            }
            
        except Exception as e:
            logger.error(f"Error getting code context: {e}")
            return {"error": str(e)}
    
    def _generate_query_embedding(self, query: str) -> List[float]:
        """Generate embedding for the search query"""
        try:
            # Use the embedding service to generate query embedding
            embedding_result = self.embedding_service.generate_embedding(query)
            return embedding_result.embedding
        except Exception as e:
            logger.error(f"Error generating query embedding: {e}")
            # Return zero embedding as fallback
            return [0.0] * self.embedding_service.embedding_dimension
    
    def _build_filter(
        self, 
        project_name: Optional[str] = None,
        language: Optional[str] = None,
        chunk_type: Optional[str] = None
    ) -> Dict[str, Any]:
        """Build ChromaDB filter conditions"""
        filters = {}
        
        if project_name:
            filters['project_name'] = project_name
        
        if language:
            filters['language'] = language
        
        if chunk_type:
            filters['chunk_type'] = chunk_type
        
        return filters if filters else None
    
    def get_collection_stats(self) -> Dict[str, Any]:
        """Get statistics about the vector collection"""
        try:
            stats = self.chroma_conn.get_collection_stats()
            
            # Get additional statistics by language
            all_data = self.collection.get()
            
            language_stats = {}
            chunk_type_stats = {}
            project_stats = {}
            
            if 'metadatas' in all_data and all_data['metadatas']:
                for metadata in all_data['metadatas']:
                    # Language statistics
                    lang = metadata.get('language', 'unknown')
                    language_stats[lang] = language_stats.get(lang, 0) + 1
                    
                    # Chunk type statistics
                    chunk_type = metadata.get('chunk_type', 'unknown')
                    chunk_type_stats[chunk_type] = chunk_type_stats.get(chunk_type, 0) + 1
                    
                    # Project statistics
                    project = metadata.get('project_name', 'unknown')
                    project_stats[project] = project_stats.get(project, 0) + 1
            
            return {
                "total_documents": stats.get('total_documents', 0),
                "languages": language_stats,
                "chunk_types": chunk_type_stats,
                "projects": project_stats,
                "embedding_dimension": self.embedding_service.embedding_dimension
            }
            
        except Exception as e:
            logger.error(f"Error getting collection stats: {e}")
            return {"error": str(e)}

# Global instance
similarity_service = SimilaritySearchService()

def get_similarity_service():
    """Get the global similarity search service instance"""
    return similarity_service

# Test function
def test_similarity_search():
    """Test the similarity search functionality"""
    print("=== Similarity Search Test ===")
    
    try:
        service = get_similarity_service()
        
        # Test basic similarity search
        print("Testing basic similarity search...")
        results = service.search_similar_code("function that validates user input")
        print(f"Found {len(results)} results:")
        for result in results:
            print(f"  - {result.chunk_type}: {result.chunk_name} ({result.similarity:.3f})")
        print()
        
        # Test functionality search
        print("Testing functionality search...")
        results = service.search_by_functionality("database connection")
        print(f"Found {len(results)} database connection related chunks:")
        for result in results:
            print(f"  - {result.chunk_type}: {result.chunk_name} in {result.file_path}")
        print()
        
        # Test filtered search
        print("Testing filtered search...")
        results = service.search_similar_code(
            "class definition",
            language="php",
            n_results=3
        )
        print(f"Found {len(results)} PHP class definitions:")
        for result in results:
            print(f"  - {result.chunk_name} (similarity: {result.similarity:.3f})")
        print()
        
        # Get collection stats
        print("Collection statistics:")
        stats = service.get_collection_stats()
        print(f"  Total documents: {stats.get('total_documents', 0)}")
        print(f"  Languages: {stats.get('languages', {})}")
        print(f"  Chunk types: {stats.get('chunk_types', {})}")
        print(f"  Projects: {stats.get('projects', {})}")
        
        return True
        
    except Exception as e:
        print(f"❌ Similarity search test failed: {e}")
        return False

if __name__ == "__main__":
    test_similarity_search()