import os
import chromadb
from chromadb.config import Settings
from dotenv import load_dotenv

load_dotenv()

class ChromaDBConnection:
    def __init__(self):
        self.db_path = os.getenv('CHROMA_DB_PATH', './chroma_db')
        self.client = None
        self.collection = None
        self.collection_name = "code_chunks"
    
    def connect(self):
        try:
            # Create directory if it doesn't exist
            os.makedirs(self.db_path, exist_ok=True)
            
            # Initialize ChromaDB client
            self.client = chromadb.PersistentClient(
                path=self.db_path,
                settings=Settings(anonymized_telemetry=False)
            )
            
            # Get or create collection
            try:
                self.collection = self.client.get_collection(name=self.collection_name)
                print(f"Using existing collection: {self.collection_name}")
            except:
                self.collection = self.client.create_collection(name=self.collection_name)
                print(f"Created new collection: {self.collection_name}")
            
            print("Connected to ChromaDB successfully")
            return True
        except Exception as e:
            print(f"Failed to connect to ChromaDB: {e}")
            return False
    
    def add_documents(self, documents, metadatas=None, ids=None):
        """Add documents to the vector store"""
        if not self.collection:
            raise Exception("Not connected to ChromaDB")
        
        if ids is None:
            ids = [f"doc_{i}" for i in range(len(documents))]
        
        self.collection.add(
            documents=documents,
            metadatas=metadatas,
            ids=ids
        )
        print(f"Added {len(documents)} documents to ChromaDB")
    
    def query(self, query_text, n_results=5, where=None):
        """Query the vector store for similar documents"""
        if not self.collection:
            raise Exception("Not connected to ChromaDB")
        
        results = self.collection.query(
            query_texts=[query_text],
            n_results=n_results,
            where=where
        )
        return results
    
    def clear_collection(self):
        """Clear all documents from the collection"""
        if not self.collection:
            raise Exception("Not connected to ChromaDB")
        
        # Get all document IDs
        all_ids = self.collection.get()['ids']
        if all_ids:
            self.collection.delete(ids=all_ids)
            print(f"Cleared {len(all_ids)} documents from collection")
    
    def get_collection_stats(self):
        """Get statistics about the collection"""
        if not self.collection:
            raise Exception("Not connected to ChromaDB")
        
        count = len(self.collection.get()['ids'])
        return {"total_documents": count}

# Global ChromaDB connection instance
chroma_conn = ChromaDBConnection()

def get_chroma_connection():
    return chroma_conn