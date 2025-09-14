import os
from neo4j import GraphDatabase
from dotenv import load_dotenv

load_dotenv()

class Neo4jConnection:
    def __init__(self):
        self.uri = os.getenv('NEO4J_URI', 'bolt://localhost:7687')
        self.username = os.getenv('NEO4J_USERNAME', 'neo4j')
        self.password = os.getenv('NEO4J_PASSWORD', 'password')
        self.driver = None
    
    def connect(self):
        try:
            self.driver = GraphDatabase.driver(self.uri, auth=(self.username, self.password))
            self.driver.verify_connectivity()
            print("Connected to Neo4j database successfully")
            return True
        except Exception as e:
            print(f"Failed to connect to Neo4j: {e}")
            return False
    
    def close(self):
        if self.driver:
            self.driver.close()
            print("Neo4j connection closed")
    
    def execute_query(self, query, parameters=None):
        if not self.driver:
            raise Exception("Not connected to Neo4j database")
        
        with self.driver.session() as session:
            result = session.run(query, parameters or {})
            return result.data()
    
    def clear_database(self):
        """Clear all nodes and relationships from the database"""
        query = "MATCH (n) DETACH DELETE n"
        self.execute_query(query)
        print("Database cleared")

# Global Neo4j connection instance
neo4j_conn = Neo4jConnection()

def get_neo4j_connection():
    return neo4j_conn