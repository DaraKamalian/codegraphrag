import os
from neo4j_connection import get_neo4j_connection
from chromadb_connection import get_chroma_connection
from dotenv import load_dotenv

load_dotenv()

class Config:
    def __init__(self):
        self.openai_api_key = os.getenv('OPENAI_API_KEY')
        self.neo4j_uri = os.getenv('NEO4J_URI', 'bolt://localhost:7687')
        self.neo4j_username = os.getenv('NEO4J_USERNAME', 'neo4j')
        self.neo4j_password = os.getenv('NEO4J_PASSWORD', 'password')
        self.chroma_db_path = os.getenv('CHROMA_DB_PATH', './chroma_db')
        self.max_file_size = 16 * 1024 * 1024  # 16MB
        self.allowed_extensions = {'zip'}
        
        # Initialize connections
        self.neo4j_conn = None
        self.chroma_conn = None
    
    def initialize_connections(self):
        """Initialize database connections"""
        success = True
        
        # Initialize Neo4j connection
        self.neo4j_conn = get_neo4j_connection()
        if not self.neo4j_conn.connect():
            print("Failed to connect to Neo4j")
            success = False
        
        # Initialize ChromaDB connection
        self.chroma_conn = get_chroma_connection()
        if not self.chroma_conn.connect():
            print("Failed to connect to ChromaDB")
            success = False
        
        return success
    
    def validate_config(self):
        """Validate configuration parameters"""
        errors = []
        
        if not self.openai_api_key:
            errors.append("OPENAI_API_KEY is required")
        
        if not self.neo4j_password:
            errors.append("NEO4J_PASSWORD is required")
        
        return errors

# Global configuration instance
config = Config()

def get_config():
    return config