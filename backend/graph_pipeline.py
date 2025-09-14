#!/usr/bin/env python3
"""
Graph Construction Pipeline for CodeGraphRAG

This module orchestrates the complete pipeline from code parsing to graph construction:
1. Parse code files using language-specific parsers
2. Generate embeddings for code chunks
3. Store embeddings in ChromaDB
4. Build knowledge graph in Neo4j
"""

import sys
import os
import logging
from typing import List, Dict, Any, Optional
from pathlib import Path
import zipfile
import tempfile
import shutil

# Add project root to path
sys.path.append('/Users/dara/Desktop/codegraphrag/backend')

from javascript_parser import JavaScriptParser, CodeChunk
from php_parser import PHPParser
from embedding_service import get_embedding_service, EmbeddingResult
from neo4j_schema import get_graph_builder
from neo4j_connection import get_neo4j_connection
from chromadb_connection import get_chroma_connection
from config import get_config

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class GraphConstructionPipeline:
    """Main pipeline for constructing knowledge graphs from code"""
    
    def __init__(self):
        self.config = get_config()
        self.js_parser = JavaScriptParser()
        self.php_parser = PHPParser()
        self.embedding_service = get_embedding_service()
        self.graph_builder = get_graph_builder()
        self.neo4j_conn = get_neo4j_connection()
        self.chromadb_conn = get_chroma_connection()
        
        # Initialize database connections
        self.neo4j_conn.connect()
        self.chromadb_conn.connect()
        
        # Supported parsers
        self.parsers = {
            # JavaScript files
            '.js': self.js_parser,
            '.jsx': self.js_parser,
            '.ts': self.js_parser,  # Basic support for TypeScript
            '.tsx': self.js_parser,  # Basic support for TSX
            # PHP files
            '.php': self.php_parser,
            '.php4': self.php_parser,
            '.php5': self.php_parser,
            '.phtml': self.php_parser,
        }
    
    def process_zip_file(self, zip_file_path: str, project_name: str, clear_db: bool = False) -> Dict[str, Any]:
        """Process a ZIP file containing code and build knowledge graph"""
        logger.info(f"Processing ZIP file: {zip_file_path}")
        
        # Clear database if requested
        if clear_db:
            logger.info("Clearing database before processing new codebase...")
            self.neo4j_conn.clear_database()
            # Also clear ChromaDB collection
            try:
                self.chromadb_conn.clear_collection()
                logger.info("ChromaDB collection cleared")
            except Exception as e:
                logger.warning(f"Could not clear ChromaDB collection: {e}")
        
        # Extract ZIP file
        extracted_path = self._extract_zip(zip_file_path)
        
        try:
            # Find and process code files
            code_files = self._find_code_files(extracted_path)
            logger.info(f"Found {len(code_files)} code files")
            
            # Process each file
            all_chunks = []
            all_embeddings = []
            
            for file_path in code_files:
                logger.info(f"Processing file: {file_path}")
                
                # Parse file
                chunks = self._parse_file(file_path)
                if not chunks:
                    continue
                
                # Generate embeddings
                embeddings = self._generate_embeddings(chunks)
                
                # Store in ChromaDB
                self._store_embeddings(chunks, embeddings, project_name)
                
                # Build graph
                self._build_graph(chunks, file_path, project_name)
                
                all_chunks.extend(chunks)
                all_embeddings.extend(embeddings)
            
            # Clean up
            self._cleanup_extracted(extracted_path)
            
            return {
                "status": "success",
                "project_name": project_name,
                "files_processed": len(code_files),
                "total_chunks": len(all_chunks),
                "total_embeddings": len(all_embeddings),
                "message": f"Successfully processed {len(code_files)} files with {len(all_chunks)} code chunks"
            }
            
        except Exception as e:
            logger.error(f"Error processing ZIP file: {e}")
            self._cleanup_extracted(extracted_path)
            return {
                "status": "error",
                "project_name": project_name,
                "files_processed": 0,
                "total_chunks": 0,
                "total_embeddings": 0,
                "error": str(e),
                "message": f"Failed to process ZIP file: {str(e)}"
            }
    
    def _extract_zip(self, zip_file_path: str) -> str:
        """Extract ZIP file to temporary directory"""
        temp_dir = tempfile.mkdtemp(prefix="codegraphrag_")
        
        with zipfile.ZipFile(zip_file_path, 'r') as zip_ref:
            zip_ref.extractall(temp_dir)
        
        logger.info(f"Extracted ZIP to: {temp_dir}")
        return temp_dir
    
    def _find_code_files(self, directory: str) -> List[str]:
        """Find all supported code files in directory"""
        code_files = []
        
        for root, dirs, files in os.walk(directory):
            for file in files:
                file_path = os.path.join(root, file)
                ext = os.path.splitext(file)[1].lower()
                
                if ext in self.parsers:
                    code_files.append(file_path)
        
        return code_files
    
    def _parse_file(self, file_path: str) -> List[CodeChunk]:
        """Parse a code file using appropriate parser"""
        try:
            ext = os.path.splitext(file_path)[1].lower()
            parser = self.parsers.get(ext)
            
            if not parser:
                logger.warning(f"No parser found for file: {file_path}")
                return []
            
            # Read file content
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Parse file
            chunks = parser.parse_file(file_path, content)
            logger.info(f"Parsed {len(chunks)} chunks from {file_path}")
            
            return chunks
            
        except Exception as e:
            logger.error(f"Error parsing file {file_path}: {e}")
            return []
    
    def _generate_embeddings(self, chunks: List[CodeChunk]) -> List[EmbeddingResult]:
        """Generate embeddings for code chunks"""
        embeddings = []
        
        for chunk in chunks:
            try:
                # Create enhanced code text for better embeddings
                enhanced_text = self.embedding_service._create_enhanced_code_text(chunk)
                
                # Generate embedding
                embedding_result = self.embedding_service.generate_embedding(
                    enhanced_text,
                    metadata={
                        "chunk_id": chunk.id,
                        "file_path": chunk.file_path,
                        "type": chunk.type,
                        "language": chunk.language,
                        "name": chunk.name,
                        "start_line": chunk.start_line,
                        "end_line": chunk.end_line
                    }
                )
                
                embeddings.append(embedding_result)
                
            except Exception as e:
                logger.error(f"Error generating embedding for chunk {chunk.id}: {e}")
                # Create mock embedding to continue processing
                embeddings.append(EmbeddingResult(
                    text=chunk.code,
                    embedding=[0.0] * self.embedding_service.embedding_dimension,
                    metadata={"chunk_id": chunk.id, "error": str(e)},
                    token_count=0
                ))
        
        logger.info(f"Generated {len(embeddings)} embeddings")
        return embeddings
    
    def _store_embeddings(self, chunks: List[CodeChunk], embeddings: List[EmbeddingResult], project_name: str):
        """Store embeddings in ChromaDB"""
        try:
            documents = []
            metadatas = []
            ids = []
            
            for chunk, embedding_result in zip(chunks, embeddings):
                documents.append(embedding_result.text)
                
                # Clean metadata - remove None values and ensure all values are ChromaDB-compatible
                clean_metadata = {
                    "project_name": project_name,
                    "chunk_code": chunk.code,
                    "chunk_name": chunk.name or "",
                    "chunk_type": chunk.type or "",
                    "file_path": chunk.file_path or "",
                    "chunk_id": chunk.id or "",
                    "language": chunk.language or "",
                    "start_line": chunk.start_line or 0,
                    "end_line": chunk.end_line or 0,
                    "token_count": embedding_result.token_count or 0
                }
                
                # Add embedding metadata if available
                if embedding_result.metadata:
                    for key, value in embedding_result.metadata.items():
                        if value is not None:
                            # Convert to string if it's not a basic type
                            if isinstance(value, bool):
                                clean_metadata[key] = value
                            elif isinstance(value, int):
                                clean_metadata[key] = value
                            elif isinstance(value, float):
                                clean_metadata[key] = value
                            else:
                                clean_metadata[key] = str(value)
                
                metadatas.append(clean_metadata)
                ids.append(f"{project_name}_{chunk.id}")
            
            # Store in ChromaDB
            self.chromadb_conn.add_documents(
                documents=documents,
                metadatas=metadatas,
                ids=ids
            )
            
            logger.info(f"Stored {len(embeddings)} embeddings in ChromaDB")
            
        except Exception as e:
            logger.error(f"Error storing embeddings: {e}")
            raise
    
    def _build_graph(self, chunks: List[CodeChunk], file_path: str, project_name: str):
        """Build knowledge graph from code chunks"""
        try:
            # Read file content for file node creation
            with open(file_path, 'r', encoding='utf-8') as f:
                file_content = f.read()
            
            # Build graph
            nodes, relationships = self.graph_builder.build_graph_from_chunks(
                chunks=chunks,
                file_path=file_path,
                file_content=file_content,
                project_name=project_name
            )
            
            logger.info(f"Built graph with {len(nodes)} nodes and {len(relationships)} relationships")
            
        except Exception as e:
            logger.error(f"Error building graph: {e}")
            raise
    
    def _cleanup_extracted(self, extracted_path: str):
        """Clean up extracted files"""
        try:
            shutil.rmtree(extracted_path)
            logger.info(f"Cleaned up extracted directory: {extracted_path}")
        except Exception as e:
            logger.warning(f"Error cleaning up extracted directory: {e}")
    
    def get_project_stats(self, project_name: str) -> Dict[str, Any]:
        """Get statistics for a processed project"""
        try:
            # Get ChromaDB stats for this project
            chromadb_stats = self.chromadb_conn.get_collection_stats()
            
            # Get project-specific ChromaDB stats
            project_chroma_results = self.chromadb_conn.collection.get(
                where={"project_name": project_name}
            )
            project_chroma_count = len(project_chroma_results.get('ids', []))
            
            # Get Neo4j stats for this project
            neo4j_stats = self._get_neo4j_project_stats(project_name)
            
            # Get file and language information
            file_stats = self._get_file_stats(project_name)
            
            return {
                "project_name": project_name,
                "total_files": file_stats.get("total_files", 0),
                "total_functions": neo4j_stats.get("functions", 0),
                "total_classes": neo4j_stats.get("classes", 0),
                "total_variables": neo4j_stats.get("variables", 0),
                "total_imports": neo4j_stats.get("imports", 0),
                "languages": file_stats.get("languages", []),
                "file_types": file_stats.get("file_types", {}),
                "chromadb_stats": {
                    "total_documents": chromadb_stats.get("total_documents", 0),
                    "project_documents": project_chroma_count
                },
                "neo4j_stats": neo4j_stats
            }
            
        except Exception as e:
            logger.error(f"Error getting project stats: {e}")
            return {"error": str(e)}
    
    def _get_neo4j_project_stats(self, project_name: str) -> Dict[str, Any]:
        """Get Neo4j statistics for a specific project"""
        try:
            # Count nodes by type for this project
            node_queries = {
                "functions": "MATCH (fn:Function {project_name: $project_name}) RETURN count(fn) as count",
                "classes": "MATCH (c:Class {project_name: $project_name}) RETURN count(c) as count",
                "variables": "MATCH (v:Variable {project_name: $project_name}) RETURN count(v) as count",
                "imports": "MATCH (imp:Import {project_name: $project_name}) RETURN count(imp) as count",
                "files": "MATCH (f:File {project_name: $project_name}) RETURN count(f) as count"
            }
            
            stats = {}
            for node_type, query in node_queries.items():
                try:
                    result = self.neo4j_conn.execute_query(query, {"project_name": project_name})
                    stats[node_type] = result[0]["count"] if result else 0
                except Exception as e:
                    logger.warning(f"Error getting {node_type} count: {e}")
                    stats[node_type] = 0
            
            # Get relationship counts
            rel_queries = {
                "relationships": "MATCH ()-[r]->() WHERE r.project_name = $project_name RETURN count(r) as count"
            }
            
            for rel_type, query in rel_queries.items():
                try:
                    result = self.neo4j_conn.execute_query(query, {"project_name": project_name})
                    stats[rel_type] = result[0]["count"] if result else 0
                except Exception as e:
                    logger.warning(f"Error getting {rel_type} count: {e}")
                    stats[rel_type] = 0
            
            return stats
            
        except Exception as e:
            logger.error(f"Error getting Neo4j project stats: {e}")
            return {}
    
    def _get_file_stats(self, project_name: str) -> Dict[str, Any]:
        """Get file statistics for a specific project"""
        try:
            # Get file information from ChromaDB metadata
            results = self.chromadb_conn.collection.get(
                where={"project_name": project_name}
            )
            
            metadatas = results.get("metadatas", [])
            
            languages = set()
            file_types = {}
            total_files = set()
            
            for metadata in metadatas:
                if "file_path" in metadata:
                    file_path = metadata["file_path"]
                    total_files.add(file_path)
                    
                    # Extract file extension
                    if "." in file_path:
                        ext = file_path.split(".")[-1].lower()
                        file_types[ext] = file_types.get(ext, 0) + 1
                
                if "language" in metadata:
                    languages.add(metadata["language"])
            
            return {
                "total_files": len(total_files),
                "languages": sorted(list(languages)),
                "file_types": file_types
            }
            
        except Exception as e:
            logger.error(f"Error getting file stats: {e}")
            return {"total_files": 0, "languages": [], "file_types": {}}

# Global instance
pipeline = GraphConstructionPipeline()

def get_pipeline():
    """Get the global pipeline instance"""
    return pipeline

if __name__ == "__main__":
    # Test the pipeline
    print("=== Graph Construction Pipeline Test ===")
    
    # Create a test ZIP file
    test_dir = "/tmp/test_codegraphrag"
    os.makedirs(test_dir, exist_ok=True)
    
    # Create test JavaScript file
    test_js_content = '''
    // Test JavaScript file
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
    
    test_js_path = os.path.join(test_dir, "test.js")
    with open(test_js_path, 'w') as f:
        f.write(test_js_content)
    
    # Create ZIP file
    test_zip_path = os.path.join(test_dir, "test.zip")
    with zipfile.ZipFile(test_zip_path, 'w') as zip_ref:
        zip_ref.write(test_js_path, "test.js")
    
    # Test pipeline
    pipeline = get_pipeline()
    result = pipeline.process_zip_file(test_zip_path, "test_project")
    
    print("Pipeline test result:")
    print(result)
    
    # Clean up
    shutil.rmtree(test_dir)