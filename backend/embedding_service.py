import openai
import os
import numpy as np
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
from config import get_config

@dataclass
class EmbeddingResult:
    """Represents the result of embedding generation"""
    text: str
    embedding: List[float]
    metadata: Dict[str, Any]
    token_count: int

class EmbeddingService:
    """Service for generating embeddings using OpenAI's text-embedding-3-large model"""
    
    def __init__(self):
        self.config = get_config()
        self.model = "text-embedding-3-large"
        self.max_tokens = 8191  # Maximum tokens for text-embedding-3-large
        self.embedding_dimension = 3072  # Dimension for text-embedding-3-large
        
        # Initialize OpenAI client
        if self.config.openai_api_key:
            try:
                self.client = openai.OpenAI(api_key=self.config.openai_api_key)
            except Exception as e:
                print(f"Warning: Could not initialize OpenAI client: {e}")
                self.client = None
        else:
            raise ValueError("OpenAI API key is required for embedding service")
    
    def generate_embedding(self, text: str, metadata: Optional[Dict[str, Any]] = None) -> EmbeddingResult:
        """Generate embedding for a single text"""
        try:
            # Truncate text if it's too long
            truncated_text = self._truncate_text(text)
            
            # Check if client is available
            if self.client is None:
                print("Warning: OpenAI client not available, returning mock embedding")
                return EmbeddingResult(
                    text=truncated_text,
                    embedding=[0.0] * self.embedding_dimension,
                    metadata=metadata or {},
                    token_count=0
                )
            
            # Generate embedding
            response = self.client.embeddings.create(
                model=self.model,
                input=truncated_text
            )
            
            embedding = response.data[0].embedding
            token_count = response.usage.total_tokens
            
            return EmbeddingResult(
                text=truncated_text,
                embedding=embedding,
                metadata=metadata or {},
                token_count=token_count
            )
            
        except Exception as e:
            print(f"Error generating embedding: {e}")
            # Return mock embedding on error
            return EmbeddingResult(
                text=truncated_text,
                embedding=[0.0] * self.embedding_dimension,
                metadata=metadata or {},
                token_count=0
            )
    
    def generate_embeddings_batch(self, texts: List[str], metadatas: Optional[List[Dict[str, Any]]] = None) -> List[EmbeddingResult]:
        """Generate embeddings for multiple texts efficiently"""
        if not texts:
            return []
        
        if metadatas is None:
            metadatas = [{} for _ in texts]
        elif len(metadatas) != len(texts):
            raise ValueError("Number of metadatas must match number of texts")
        
        # Process in batches to avoid API limits
        batch_size = 100  # OpenAI allows up to 2048 embeddings per request
        results = []
        
        for i in range(0, len(texts), batch_size):
            batch_texts = texts[i:i + batch_size]
            batch_metadatas = metadatas[i:i + batch_size]
            
            # Truncate texts in batch
            truncated_texts = [self._truncate_text(text) for text in batch_texts]
            
            try:
                # Generate embeddings for batch
                response = self.client.embeddings.create(
                    model=self.model,
                    input=truncated_texts
                )
                
                # Process results
                for j, (text, metadata) in enumerate(zip(truncated_texts, batch_metadatas)):
                    embedding = response.data[j].embedding
                    token_count = response.usage.total_tokens
                    
                    result = EmbeddingResult(
                        text=text,
                        embedding=embedding,
                        metadata=metadata,
                        token_count=token_count
                    )
                    results.append(result)
                    
            except Exception as e:
                print(f"Error generating embeddings for batch {i//batch_size}: {e}")
                # Add empty results for failed batch
                for text, metadata in zip(truncated_texts, batch_metadatas):
                    result = EmbeddingResult(
                        text=text,
                        embedding=[0.0] * self.embedding_dimension,
                        metadata=metadata,
                        token_count=0
                    )
                    results.append(result)
        
        return results
    
    def generate_code_embeddings(self, code_chunks: List) -> List[EmbeddingResult]:
        """Generate embeddings for code chunks with enhanced metadata"""
        texts = []
        metadatas = []
        
        for chunk in code_chunks:
            # Create enhanced text for better embedding context
            enhanced_text = self._create_enhanced_code_text(chunk)
            texts.append(enhanced_text)
            
            # Create enhanced metadata
            enhanced_metadata = {
                'original_code': chunk.code,
                'language': chunk.language,
                'type': chunk.type,
                'name': chunk.name,
                'file_path': chunk.file_path,
                'start_line': chunk.start_line,
                'end_line': chunk.end_line,
                'dependencies': chunk.dependencies,
                **chunk.metadata
            }
            metadatas.append(enhanced_metadata)
        
        return self.generate_embeddings_batch(texts, metadatas)
    
    def _truncate_text(self, text: str) -> str:
        """Truncate text to fit within token limits"""
        # Simple approximation: 1 token ≈ 4 characters
        max_chars = self.max_tokens * 4
        
        if len(text) <= max_chars:
            return text
        
        # Try to truncate at a reasonable point
        truncated = text[:max_chars]
        
        # Try to end at a sentence or line break
        for delimiter in ['\n', '.', ';', '}']:
            last_pos = truncated.rfind(delimiter)
            if last_pos > max_chars * 0.8:  # Don't truncate too early
                return truncated[:last_pos + 1]
        
        return truncated
    
    def _create_enhanced_code_text(self, code_chunk) -> str:
        """Create enhanced text representation for better code embeddings"""
        parts = []
        
        # Add type and name context
        if code_chunk.type and code_chunk.name:
            parts.append(f"{code_chunk.type}: {code_chunk.name}")
        elif code_chunk.type:
            parts.append(f"{code_chunk.type}")
        
        # Add language context
        if code_chunk.language:
            parts.append(f"Language: {code_chunk.language}")
        
        # Add file context
        if code_chunk.file_path:
            parts.append(f"File: {code_chunk.file_path}")
        
        # Add parameter context for functions
        if code_chunk.type in ['function', 'method', 'function_declaration', 'arrow_function']:
            params = code_chunk.metadata.get('params', [])
            if params:
                parts.append(f"Parameters: {', '.join(params)}")
        
        # Add class context
        if code_chunk.type == 'class':
            methods = code_chunk.metadata.get('methods', [])
            if methods:
                parts.append(f"Methods: {', '.join(methods)}")
            
            super_class = code_chunk.metadata.get('super_class')
            if super_class:
                parts.append(f"Extends: {super_class}")
        
        # Add variable context
        if code_chunk.type == 'variable':
            names = code_chunk.metadata.get('names', [])
            if names:
                parts.append(f"Variables: {', '.join(names)}")
            
            kind = code_chunk.metadata.get('kind')
            if kind:
                parts.append(f"Declaration: {kind}")
        
        # Add import context
        if code_chunk.type == 'import':
            source = code_chunk.metadata.get('source')
            if source:
                parts.append(f"Import from: {source}")
        
        # Add the actual code
        parts.append("Code:")
        parts.append(code_chunk.code)
        
        return '\n'.join(parts)
    
    def calculate_similarity(self, embedding1: List[float], embedding2: List[float]) -> float:
        """Calculate cosine similarity between two embeddings"""
        try:
            # Convert to numpy arrays
            vec1 = np.array(embedding1)
            vec2 = np.array(embedding2)
            
            # Calculate cosine similarity
            dot_product = np.dot(vec1, vec2)
            norm1 = np.linalg.norm(vec1)
            norm2 = np.linalg.norm(vec2)
            
            if norm1 == 0 or norm2 == 0:
                return 0.0
            
            return dot_product / (norm1 * norm2)
            
        except Exception as e:
            print(f"Error calculating similarity: {e}")
            return 0.0
    
    def find_similar_embeddings(self, query_embedding: List[float], 
                               candidate_embeddings: List[List[float]], 
                               top_k: int = 5) -> List[tuple]:
        """Find most similar embeddings to a query embedding"""
        similarities = []
        
        for i, candidate_embedding in enumerate(candidate_embeddings):
            similarity = self.calculate_similarity(query_embedding, candidate_embedding)
            similarities.append((i, similarity))
        
        # Sort by similarity score (descending)
        similarities.sort(key=lambda x: x[1], reverse=True)
        
        return similarities[:top_k]

# Global embedding service instance
embedding_service = None

def get_embedding_service():
    """Get or create the global embedding service instance"""
    global embedding_service
    if embedding_service is None:
        embedding_service = EmbeddingService()
    return embedding_service