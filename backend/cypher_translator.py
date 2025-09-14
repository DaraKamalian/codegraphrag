#!/usr/bin/env python3
"""
Cypher Query Translation Engine for CodeGraphRAG

This module translates natural language questions about code structure into
Cypher queries for direct graph database queries.
"""

import sys
import logging
import re
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass
from enum import Enum

# Add project root to path
sys.path.append('/Users/dara/Desktop/codegraphrag/backend')

from neo4j_connection import get_neo4j_connection

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class QueryType(Enum):
    """Types of graph queries supported"""
    FUNCTION_FIND = "function_find"
    CLASS_FIND = "class_find"
    RELATIONSHIP_FIND = "relationship_find"
    IMPORT_FIND = "import_find"
    FILE_FIND = "file_find"
    CALL_GRAPH = "call_graph"
    INHERITANCE_GRAPH = "inheritance_graph"
    VARIABLE_USAGE = "variable_usage"
    DEPENDENCY_ANALYSIS = "dependency_analysis"
    GENERAL_SEARCH = "general_search"

@dataclass
class QueryIntent:
    """Represents the intent of a natural language query"""
    query_type: QueryType
    entities: List[str]
    relationships: List[str]
    filters: Dict[str, Any]
    limit: int
    order_by: Optional[str]

@dataclass
class CypherQuery:
    """Represents a generated Cypher query"""
    query: str
    parameters: Dict[str, Any]
    description: str
    query_type: QueryType

class CypherQueryTranslator:
    """Translates natural language questions to Cypher queries"""
    
    def __init__(self):
        self.neo4j_conn = get_neo4j_connection()
        
        # Query patterns and keywords
        self.query_patterns = {
            QueryType.FUNCTION_FIND: {
                'keywords': ['function', 'method', 'find', 'search', 'look for'],
                'patterns': [
                    r'find.*function[s]?\s+(?:called|named)\s+([a-zA-Z_][a-zA-Z0-9_]*)',
                    r'function[s]?\s+(?:called|named)\s+([a-zA-Z_][a-zA-Z0-9_]*)',
                    r'show me.*function[s]?\s+([a-zA-Z_][a-zA-Z0-9_]*)',
                    r'what.*function[s]?\s+(?:are|is)\s+([a-zA-Z_][a-zA-Z0-9_]*)',
                    r'find.*method[s]?\s+(?:called|named)\s+([a-zA-Z_][a-zA-Z0-9_]*)'
                ]
            },
            QueryType.CLASS_FIND: {
                'keywords': ['class', 'find', 'search', 'look for'],
                'patterns': [
                    r'find.*class[es]?\s+(?:called|named)\s+([a-zA-Z_][a-zA-Z0-9_]*)',
                    r'class[es]?\s+(?:called|named)\s+([a-zA-Z_][a-zA-Z0-9_]*)',
                    r'show me.*class[es]?\s+([a-zA-Z_][a-zA-Z0-9_]*)',
                    r'what.*class[es]?\s+(?:are|is)\s+([a-zA-Z_][a-zA-Z0-9_]*)'
                ]
            },
            QueryType.RELATIONSHIP_FIND: {
                'keywords': ['relationship', 'connection', 'link', 'related', 'depends'],
                'patterns': [
                    r'what.*(?:class|function).*(?:uses|calls|imports)\s+([a-zA-Z_][a-zA-Z0-9_]*)',
                    r'show.*(?:class|function).*(?:uses|calls|imports)\s+([a-zA-Z_][a-zA-Z0-9_]*)',
                    r'find.*(?:class|function).*(?:related|connected)\s+to\s+([a-zA-Z_][a-zA-Z0-9_]*)'
                ]
            },
            QueryType.IMPORT_FIND: {
                'keywords': ['import', 'require', 'include', 'use'],
                'patterns': [
                    r'what.*(?:imports|requires|includes)\s+([a-zA-Z_][a-zA-Z0-9_]*)',
                    r'show.*(?:imports|requires|includes)\s+([a-zA-Z_][a-zA-Z0-9_]*)',
                    r'find.*(?:imports|requires|includes)\s+([a-zA-Z_][a-zA-Z0-9_]*)'
                ]
            },
            QueryType.FILE_FIND: {
                'keywords': ['file', 'find', 'search', 'look for'],
                'patterns': [
                    r'find.*file[s]?\s+(?:called|named)\s+([a-zA-Z_][a-zA-Z0-9_]*)',
                    r'file[s]?\s+(?:called|named)\s+([a-zA-Z_][a-zA-Z0-9_]*)',
                    r'show me.*file[s]?\s+([a-zA-Z_][a-zA-Z0-9_]*)',
                    r'what.*file[s]?\s+(?:are|is)\s+([a-zA-Z_][a-zA-Z0-9_]*)'
                ]
            },
            QueryType.CALL_GRAPH: {
                'keywords': ['call graph', 'call flow', 'function calls', 'who calls'],
                'patterns': [
                    r'call.*graph.*(?:for|of)\s+([a-zA-Z_][a-zA-Z0-9_]*)',
                    r'who.*calls\s+([a-zA-Z_][a-zA-Z0-9_]*)',
                    r'show.*call.*(?:graph|flow).*(?:for|of)\s+([a-zA-Z_][a-zA-Z0-9_]*)',
                    r'what.*function[s]?.*call\s+([a-zA-Z_][a-zA-Z0-9_]*)'
                ]
            },
            QueryType.INHERITANCE_GRAPH: {
                'keywords': ['inheritance', 'extends', 'inherits', 'parent', 'child'],
                'patterns': [
                    r'inheritance.*(?:for|of)\s+([a-zA-Z_][a-zA-Z0-9_]*)',
                    r'who.*inherits.*(?:from|of)\s+([a-zA-Z_][a-zA-Z0-9_]*)',
                    r'show.*inheritance.*(?:for|of)\s+([a-zA-Z_][a-zA-Z0-9_]*)',
                    r'what.*class[es]?.*inherit.*(?:from|of)\s+([a-zA-Z_][a-zA-Z0-9_]*)'
                ]
            },
            QueryType.VARIABLE_USAGE: {
                'keywords': ['variable', 'uses', 'usage', 'where used'],
                'patterns': [
                    r'where.*(?:is|are).*\$([a-zA-Z_][a-zA-Z0-9_]*).*used',
                    r'show.*usage.*of.*\$([a-zA-Z_][a-zA-Z0-9_]*)',
                    r'what.*function[s]?.*use.*\$([a-zA-Z_][a-zA-Z0-9_]*)',
                    r'find.*usage.*of.*\$([a-zA-Z_][a-zA-Z0-9_]*)'
                ]
            },
            QueryType.DEPENDENCY_ANALYSIS: {
                'keywords': ['dependency', 'depends', 'coupling', 'analysis'],
                'patterns': [
                    r'dependency.*(?:analysis|graph).*(?:for|of)\s+([a-zA-Z_][a-zA-Z0-9_]*)',
                    r'what.*does\s+([a-zA-Z_][a-zA-Z0-9_]*).*depend.*on',
                    r'show.*dependencies.*(?:for|of)\s+([a-zA-Z_][a-zA-Z0-9_]*)'
                ]
            }
        }
    
    def translate_query(self, natural_language_query: str) -> CypherQuery:
        """
        Translate a natural language query to Cypher
        
        Args:
            natural_language_query: The natural language question
            
        Returns:
            CypherQuery object with the translated query and parameters
        """
        try:
            # Parse query intent
            intent = self._parse_query_intent(natural_language_query)
            
            # Generate Cypher query based on intent
            cypher_query = self._generate_cypher_query(intent, natural_language_query)
            
            logger.info(f"Translated query: '{natural_language_query}' -> {cypher_query.query}")
            return cypher_query
            
        except Exception as e:
            logger.error(f"Error translating query: {e}")
            # Return a fallback query
            return self._generate_fallback_query(natural_language_query)
    
    def _parse_query_intent(self, query: str) -> QueryIntent:
        """Parse the intent from a natural language query"""
        query_lower = query.lower()
        
        # Determine query type
        query_type = QueryType.GENERAL_SEARCH
        entities = []
        relationships = []
        filters = {}
        limit = 10
        order_by = None
        
        # Check each query type
        for qtype, patterns in self.query_patterns.items():
            if any(keyword in query_lower for keyword in patterns['keywords']):
                query_type = qtype
                
                # Extract entities using patterns
                for pattern in patterns['patterns']:
                    matches = re.findall(pattern, query_lower)
                    if matches:
                        entities.extend(matches)
                        break
                
                break
        
        # Extract limit
        limit_match = re.search(r'(?:top|first|limit)\s+(\d+)', query_lower)
        if limit_match:
            limit = int(limit_match.group(1))
        
        # Extract language filter
        if 'php' in query_lower:
            filters['language'] = 'php'
        elif 'javascript' in query_lower or 'js' in query_lower:
            filters['language'] = 'javascript'
        elif 'typescript' in query_lower or 'ts' in query_lower:
            filters['language'] = 'typescript'
        
        # Extract file type filter
        if 'php' in query_lower:
            filters['file_extension'] = '.php'
        elif 'javascript' in query_lower or 'js' in query_lower:
            filters['file_extension'] = '.js'
        
        return QueryIntent(
            query_type=query_type,
            entities=list(set(entities)),  # Remove duplicates
            relationships=relationships,
            filters=filters,
            limit=limit,
            order_by=order_by
        )
    
    def _generate_cypher_query(self, intent: QueryIntent, original_query: str) -> CypherQuery:
        """Generate Cypher query based on intent"""
        
        if intent.query_type == QueryType.FUNCTION_FIND:
            return self._generate_function_query(intent)
        elif intent.query_type == QueryType.CLASS_FIND:
            return self._generate_class_query(intent)
        elif intent.query_type == QueryType.RELATIONSHIP_FIND:
            return self._generate_relationship_query(intent)
        elif intent.query_type == QueryType.IMPORT_FIND:
            return self._generate_import_query(intent)
        elif intent.query_type == QueryType.FILE_FIND:
            return self._generate_file_query(intent)
        elif intent.query_type == QueryType.CALL_GRAPH:
            return self._generate_call_graph_query(intent)
        elif intent.query_type == QueryType.INHERITANCE_GRAPH:
            return self._generate_inheritance_query(intent)
        elif intent.query_type == QueryType.VARIABLE_USAGE:
            return self._generate_variable_usage_query(intent)
        elif intent.query_type == QueryType.DEPENDENCY_ANALYSIS:
            return self._generate_dependency_query(intent)
        else:
            return self._generate_general_search_query(intent)
    
    def _generate_function_query(self, intent: QueryIntent) -> CypherQuery:
        """Generate query for finding functions"""
        query = """
        MATCH (fn:Function)
        """
        
        where_clauses = []
        params = {}
        
        if intent.entities:
            entity_conditions = []
            for i, entity in enumerate(intent.entities):
                param_name = f"entity_{i}"
                entity_conditions.append(f"fn.name =~ ${param_name}")
                params[param_name] = f"(?i).*{entity}.*"
            
            if entity_conditions:
                where_clauses.append(f"({' OR '.join(entity_conditions)})")
        
        if intent.filters.get('language'):
            where_clauses.append("fn.language = $language")
            params['language'] = intent.filters['language']
        
        if where_clauses:
            query += "WHERE " + " AND ".join(where_clauses) + "\n"
        
        query += """
        RETURN fn.name as function_name, 
               fn.language as language,
               fn.start_line as start_line,
               fn.end_line as end_line,
               fn.code as code
        ORDER BY fn.name
        LIMIT $limit
        """
        
        params['limit'] = intent.limit
        
        return CypherQuery(
            query=query.strip(),
            parameters=params,
            description=f"Find functions matching: {intent.entities}",
            query_type=QueryType.FUNCTION_FIND
        )
    
    def _generate_class_query(self, intent: QueryIntent) -> CypherQuery:
        """Generate query for finding classes"""
        query = """
        MATCH (c:Class)
        """
        
        where_clauses = []
        params = {}
        
        if intent.entities:
            entity_conditions = []
            for i, entity in enumerate(intent.entities):
                param_name = f"entity_{i}"
                entity_conditions.append(f"c.name =~ ${param_name}")
                params[param_name] = f"(?i).*{entity}.*"
            
            if entity_conditions:
                where_clauses.append(f"({' OR '.join(entity_conditions)})")
        
        if intent.filters.get('language'):
            where_clauses.append("c.language = $language")
            params['language'] = intent.filters['language']
        
        if where_clauses:
            query += "WHERE " + " AND ".join(where_clauses) + "\n"
        
        query += """
        RETURN c.name as class_name,
               c.language as language,
               c.start_line as start_line,
               c.end_line as end_line,
               c.code as code
        ORDER BY c.name
        LIMIT $limit
        """
        
        params['limit'] = intent.limit
        
        return CypherQuery(
            query=query.strip(),
            parameters=params,
            description=f"Find classes matching: {intent.entities}",
            query_type=QueryType.CLASS_FIND
        )
    
    def _generate_relationship_query(self, intent: QueryIntent) -> CypherQuery:
        """Generate query for finding relationships"""
        query = """
        MATCH (a)-[r]->(b)
        WHERE type(r) IN ['CALLS', 'USES', 'IMPORTS', 'INHERITS']
        """
        
        params = {}
        
        if intent.entities:
            entity_conditions = []
            for i, entity in enumerate(intent.entities):
                param_name = f"entity_{i}"
                entity_conditions.append(f"(a.name =~ ${param_name} OR b.name =~ ${param_name})")
                params[param_name] = f"(?i).*{entity}.*"
            
            if entity_conditions:
                query += "AND (" + " OR ".join(entity_conditions) + ")\n"
        
        query += """
        RETURN a.name as source,
               type(r) as relationship,
               b.name as target,
               a.language as language
        ORDER BY a.name, type(r)
        LIMIT $limit
        """
        
        params['limit'] = intent.limit
        
        return CypherQuery(
            query=query.strip(),
            parameters=params,
            description=f"Find relationships involving: {intent.entities}",
            query_type=QueryType.RELATIONSHIP_FIND
        )
    
    def _generate_import_query(self, intent: QueryIntent) -> CypherQuery:
        """Generate query for finding imports"""
        query = """
        MATCH (i:Import)-[r:IMPORTS_FROM]->(external)
        """
        
        where_clauses = []
        params = {}
        
        if intent.entities:
            entity_conditions = []
            for i, entity in enumerate(intent.entities):
                param_name = f"entity_{i}"
                entity_conditions.append(f"i.source =~ ${param_name}")
                params[param_name] = f"(?i).*{entity}.*"
            
            if entity_conditions:
                where_clauses.append(f"({' OR '.join(entity_conditions)})")
        
        if where_clauses:
            query += "WHERE " + " AND ".join(where_clauses) + "\n"
        
        query += """
        RETURN i.source as import_source,
               external.name as external_module,
               i.language as language,
               i.start_line as line_number
        ORDER BY i.source
        LIMIT $limit
        """
        
        params['limit'] = intent.limit
        
        return CypherQuery(
            query=query.strip(),
            parameters=params,
            description=f"Find imports matching: {intent.entities}",
            query_type=QueryType.IMPORT_FIND
        )
    
    def _generate_file_query(self, intent: QueryIntent) -> CypherQuery:
        """Generate query for finding files"""
        query = """
        MATCH (f:File)
        """
        
        where_clauses = []
        params = {}
        
        if intent.entities:
            entity_conditions = []
            for i, entity in enumerate(intent.entities):
                param_name = f"entity_{i}"
                entity_conditions.append(f"f.name =~ ${param_name}")
                params[param_name] = f"(?i).*{entity}.*"
            
            if entity_conditions:
                where_clauses.append(f"({' OR '.join(entity_conditions)})")
        
        if intent.filters.get('language'):
            where_clauses.append("f.language = $language")
            params['language'] = intent.filters['language']
        
        if intent.filters.get('file_extension'):
            where_clauses.append("f.extension = $file_extension")
            params['file_extension'] = intent.filters['file_extension']
        
        if where_clauses:
            query += "WHERE " + " AND ".join(where_clauses) + "\n"
        
        query += """
        RETURN f.name as file_name,
               f.path as file_path,
               f.language as language,
               f.extension as extension,
               f.line_count as line_count
        ORDER BY f.name
        LIMIT $limit
        """
        
        params['limit'] = intent.limit
        
        return CypherQuery(
            query=query.strip(),
            parameters=params,
            description=f"Find files matching: {intent.entities}",
            query_type=QueryType.FILE_FIND
        )
    
    def _generate_call_graph_query(self, intent: QueryIntent) -> CypherQuery:
        """Generate query for call graph analysis"""
        if not intent.entities:
            # General call graph
            query = """
            MATCH (caller:Function)-[r:CALLS]->(callee:Function)
            RETURN caller.name as caller_function,
                   callee.name as callee_function,
                   caller.language as language
            ORDER BY caller.name, callee.name
            LIMIT $limit
            """
            params = {'limit': intent.limit}
            description = "Show function call relationships"
        else:
            # Specific function call graph
            entity = intent.entities[0]
            query = """
            MATCH (func:Function {name: $function_name})-[r:CALLS]->(callee:Function)
            RETURN func.name as caller_function,
                   callee.name as callee_function,
                   func.language as language
            ORDER BY callee.name
            LIMIT $limit
            """
            params = {'function_name': entity, 'limit': intent.limit}
            description = f"Show call graph for function: {entity}"
        
        return CypherQuery(
            query=query.strip(),
            parameters=params,
            description=description,
            query_type=QueryType.CALL_GRAPH
        )
    
    def _generate_inheritance_query(self, intent: QueryIntent) -> CypherQuery:
        """Generate query for inheritance graph analysis"""
        if not intent.entities:
            # General inheritance graph
            query = """
            MATCH (child:Class)-[r:INHERITS]->(parent:Class)
            RETURN child.name as child_class,
                   parent.name as parent_class,
                   child.language as language
            ORDER BY child.name, parent.name
            LIMIT $limit
            """
            params = {'limit': intent.limit}
            description = "Show class inheritance relationships"
        else:
            # Specific class inheritance
            entity = intent.entities[0]
            query = """
            MATCH (class:Class {name: $class_name})-[r:INHERITS]->(parent:Class)
            RETURN class.name as child_class,
                   parent.name as parent_class,
                   class.language as language
            UNION
            MATCH (child:Class)-[r:INHERITS]->(class:Class {name: $class_name})
            RETURN child.name as child_class,
                   class.name as parent_class,
                   child.language as language
            ORDER BY child_class, parent_class
            LIMIT $limit
            """
            params = {'class_name': entity, 'limit': intent.limit}
            description = f"Show inheritance graph for class: {entity}"
        
        return CypherQuery(
            query=query.strip(),
            parameters=params,
            description=description,
            query_type=QueryType.INHERITANCE_GRAPH
        )
    
    def _generate_variable_usage_query(self, intent: QueryIntent) -> CypherQuery:
        """Generate query for variable usage analysis"""
        if not intent.entities:
            # General variable usage
            query = """
            MATCH (v:Variable)<-[r:USES]-(user)
            RETURN v.name as variable_name,
               labels(user)[0] as user_type,
               user.name as user_name,
               user.language as language
            ORDER BY v.name, user_name
            LIMIT $limit
            """
            params = {'limit': intent.limit}
            description = "Show variable usage patterns"
        else:
            # Specific variable usage
            entity = intent.entities[0]
            query = """
            MATCH (v:Variable {name: $variable_name})<-[r:USES]-(user)
            RETURN v.name as variable_name,
               labels(user)[0] as user_type,
               user.name as user_name,
               user.language as language
            ORDER BY user_name
            LIMIT $limit
            """
            params = {'variable_name': entity, 'limit': intent.limit}
            description = f"Show usage of variable: {entity}"
        
        return CypherQuery(
            query=query.strip(),
            parameters=params,
            description=description,
            query_type=QueryType.VARIABLE_USAGE
        )
    
    def _generate_dependency_query(self, intent: QueryIntent) -> CypherQuery:
        """Generate query for dependency analysis"""
        if not intent.entities:
            # General dependency analysis
            query = """
            MATCH (a)-[r:IMPORTS_FROM|CALLS]->(b)
            WHERE a:File OR a:Function OR a:Class
            RETURN a.name as source,
               type(r) as relationship_type,
               b.name as target,
               labels(a)[0] as source_type
            ORDER BY source, relationship_type
            LIMIT $limit
            """
            params = {'limit': intent.limit}
            description = "Show dependency relationships"
        else:
            # Specific entity dependencies
            entity = intent.entities[0]
            query = """
            MATCH (a {name: $entity_name})-[r:IMPORTS_FROM|CALLS]->(b)
            WHERE a:File OR a:Function OR a:Class
            RETURN a.name as source,
               type(r) as relationship_type,
               b.name as target,
               labels(a)[0] as source_type
            ORDER BY relationship_type, target
            LIMIT $limit
            """
            params = {'entity_name': entity, 'limit': intent.limit}
            description = f"Show dependencies for: {entity}"
        
        return CypherQuery(
            query=query.strip(),
            parameters=params,
            description=description,
            query_type=QueryType.DEPENDENCY_ANALYSIS
        )
    
    def _generate_general_search_query(self, intent: QueryIntent) -> CypherQuery:
        """Generate a general search query"""
        query = """
        MATCH (n)
        WHERE n.name IS NOT NULL
        """
        
        params = {}
        
        if intent.entities:
            entity_conditions = []
            for i, entity in enumerate(intent.entities):
                param_name = f"entity_{i}"
                entity_conditions.append(f"n.name =~ ${param_name}")
                params[param_name] = f"(?i).*{entity}.*"
            
            if entity_conditions:
                query += "AND (" + " OR ".join(entity_conditions) + ")\n"
        
        query += """
        RETURN labels(n)[0] as node_type,
               n.name as name,
               n.language as language,
               n.start_line as line_number
        ORDER BY node_type, name
        LIMIT $limit
        """
        
        params['limit'] = intent.limit
        
        return CypherQuery(
            query=query.strip(),
            parameters=params,
            description=f"General search for: {intent.entities}",
            query_type=QueryType.GENERAL_SEARCH
        )
    
    def _generate_fallback_query(self, original_query: str) -> CypherQuery:
        """Generate a fallback query when translation fails"""
        query = """
        MATCH (n)
        WHERE n.name IS NOT NULL
        RETURN labels(n)[0] as node_type,
               n.name as name,
               n.language as language
        ORDER BY node_type, name
        LIMIT 10
        """
        
        return CypherQuery(
            query=query.strip(),
            parameters={},
            description=f"Fallback query for: {original_query}",
            query_type=QueryType.GENERAL_SEARCH
        )
    
    def execute_query(self, cypher_query: CypherQuery) -> List[Dict[str, Any]]:
        """Execute a Cypher query and return results"""
        try:
            results = self.neo4j_conn.execute_query(
                cypher_query.query, 
                cypher_query.parameters
            )
            return results
        except Exception as e:
            logger.error(f"Error executing Cypher query: {e}")
            return [{"error": str(e), "query": cypher_query.query}]
    
    def get_query_examples(self) -> Dict[str, List[str]]:
        """Get example queries for each query type"""
        return {
            "Function Finding": [
                "find functions called 'validate'",
                "show me functions that validate user input",
                "find all PHP functions",
                "what functions are in the UserController"
            ],
            "Class Finding": [
                "find classes called 'User'",
                "show me JavaScript classes",
                "what classes extend BaseController",
                "find all PHP classes"
            ],
            "Relationship Analysis": [
                "what functions use the database connection",
                "show me classes that import Logger",
                "find relationships involving User class"
            ],
            "Import Analysis": [
                "what imports Database",
                "show me all PHP imports",
                "find files that require config"
            ],
            "Call Graph": [
                "show call graph for calculateTotal function",
                "who calls the validate function",
                "what functions does UserController call"
            ],
            "Inheritance Analysis": [
                "show inheritance graph for User class",
                "what classes inherit from BaseController",
                "who inherits from User"
            ],
            "Variable Usage": [
                "where is $db variable used",
                "show usage of $config variable",
                "what functions use $request"
            ],
            "Dependency Analysis": [
                "show dependencies for UserController",
                "what does User class depend on",
                "dependency analysis for the project"
            ]
        }

# Global instance
cypher_translator = CypherQueryTranslator()

def get_cypher_translator():
    """Get the global Cypher query translator instance"""
    return cypher_translator

# Test function
def test_cypher_translation():
    """Test the Cypher query translation engine"""
    print("=== Cypher Query Translation Test ===")
    
    try:
        translator = get_cypher_translator()
        
        # Test queries
        test_queries = [
            "find functions called 'validate'",
            "show me PHP classes",
            "what functions use the database",
            "show call graph for UserController",
            "where is $db variable used",
            "find all JavaScript files",
            "show inheritance relationships",
            "what imports Database"
        ]
        
        print("Testing query translation:")
        for query in test_queries:
            print(f"\nQuery: '{query}'")
            
            # Translate query
            cypher_query = translator.translate_query(query)
            print(f"Type: {cypher_query.query_type.value}")
            print(f"Description: {cypher_query.description}")
            print(f"Cypher Query: {cypher_query.query}")
            print(f"Parameters: {cypher_query.parameters}")
            
            # Execute query (if Neo4j is available)
            try:
                results = translator.execute_query(cypher_query)
                print(f"Results: {len(results)} records found")
                if results and len(results) > 0:
                    print("Sample result:", results[0])
            except Exception as e:
                print(f"Query execution failed: {e}")
            
            print("-" * 50)
        
        # Show query examples
        print("\nQuery Examples:")
        examples = translator.get_query_examples()
        for category, queries in examples.items():
            print(f"\n{category}:")
            for example in queries[:2]:  # Show first 2 examples
                print(f"  - {example}")
        
        return True
        
    except Exception as e:
        print(f"❌ Cypher translation test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    test_cypher_translation()