"""
Neo4j Schema Design for CodeGraphRAG

This schema is designed to capture the semantic and syntactic relationships 
in PHP and JavaScript codebases for AI reasoning and analysis.
"""

from neo4j_connection import get_neo4j_connection
from typing import Dict, List, Any

class Neo4jSchema:
    """Manages Neo4j schema creation and constraints for code analysis"""
    
    def __init__(self):
        self.neo4j_conn = get_neo4j_connection()
    
    def create_schema(self):
        """Create the complete schema with constraints and indexes"""
        print("Creating Neo4j schema for code analysis...")
        
        # Create constraints
        self._create_constraints()
        
        # Create indexes
        self._create_indexes()
        
        print("Schema created successfully!")
    
    def _create_constraints(self):
        """Create uniqueness constraints"""
        constraints = [
            # File constraints
            "CREATE CONSTRAINT file_unique_path IF NOT EXISTS FOR (f:File) REQUIRE f.path IS UNIQUE",
            
            # Code element constraints  
            "CREATE CONSTRAINT function_unique_id IF NOT EXISTS FOR (fn:Function) REQUIRE fn.id IS UNIQUE",
            "CREATE CONSTRAINT class_unique_id IF NOT EXISTS FOR (c:Class) REQUIRE c.id IS UNIQUE",
            "CREATE CONSTRAINT method_unique_id IF NOT EXISTS FOR (m:Method) REQUIRE m.id IS UNIQUE",
            "CREATE CONSTRAINT variable_unique_id IF NOT EXISTS FOR (v:Variable) REQUIRE v.id IS UNIQUE",
            "CREATE CONSTRAINT import_unique_id IF NOT EXISTS FOR (i:Import) REQUIRE i.id IS UNIQUE",
            
            # Parameter constraints
            "CREATE CONSTRAINT parameter_unique_id IF NOT EXISTS FOR (p:Parameter) REQUIRE p.id IS UNIQUE",
        ]
        
        for constraint in constraints:
            try:
                self.neo4j_conn.execute_query(constraint)
                print(f"Created constraint: {constraint}")
            except Exception as e:
                print(f"Error creating constraint: {e}")
    
    def _create_indexes(self):
        """Create performance indexes"""
        indexes = [
            # File indexes
            "CREATE INDEX file_language_idx IF NOT EXISTS FOR (f:File) ON (f.language)",
            "CREATE INDEX file_extension_idx IF NOT EXISTS FOR (f:File) ON (f.extension)",
            
            # Code element indexes
            "CREATE INDEX function_name_idx IF NOT EXISTS FOR (fn:Function) ON (fn.name)",
            "CREATE INDEX function_language_idx IF NOT EXISTS FOR (fn:Function) ON (fn.language)",
            "CREATE INDEX class_name_idx IF NOT EXISTS FOR (c:Class) ON (c.name)",
            "CREATE INDEX class_language_idx IF NOT EXISTS FOR (c:Class) ON (c.language)",
            "CREATE INDEX method_name_idx IF NOT EXISTS FOR (m:Method) ON (m.name)",
            "CREATE INDEX variable_name_idx IF NOT EXISTS FOR (v:Variable) ON (v.name)",
            "CREATE INDEX import_source_idx IF NOT EXISTS FOR (i:Import) ON (i.source)",
            
            # Relationship indexes
            "CREATE INDEX calls_function_idx IF NOT EXISTS FOR ()-[r:CALLS]-() ON (r.line_number)",
            "CREATE INDEX inherits_class_idx IF NOT EXISTS FOR ()-[r:INHERITS]-() ON (r.line_number)",
            "CREATE INDEX uses_variable_idx IF NOT EXISTS FOR ()-[r:USES]-() ON (r.line_number)",
        ]
        
        for index in indexes:
            try:
                self.neo4j_conn.execute_query(index)
                print(f"Created index: {index}")
            except Exception as e:
                print(f"Error creating index: {e}")
    
    def clear_database(self):
        """Clear all data from the database"""
        print("Clearing database...")
        self.neo4j_conn.clear_database()
        print("Database cleared!")
    
    def get_schema_info(self) -> Dict[str, Any]:
        """Get information about the current schema"""
        info = {
            "nodes": {
                "File": "Represents source code files with metadata",
                "Function": "Function declarations and expressions",
                "Class": "Class definitions",
                "Method": "Methods within classes",
                "Variable": "Variable declarations",
                "Import": "Import/require statements",
                "Parameter": "Function/method parameters"
            },
            "relationships": {
                "CONTAINS": "File contains code elements",
                "CALLS": "Function/method calls another function/method",
                "INHERITS": "Class inherits from another class",
                "HAS_METHOD": "Class contains method",
                "HAS_PARAMETER": "Function/method has parameter",
                "USES": "Code element uses variable",
                "IMPORTS": "File imports from external source",
                "DECLARES": "File/Class declares variable",
                "OVERRIDES": "Method overrides parent method"
            },
            "properties": {
                "File": ["path", "name", "extension", "language", "size", "line_count"],
                "Function": ["id", "name", "code", "language", "start_line", "end_line", "async", "generator"],
                "Class": ["id", "name", "code", "language", "start_line", "end_line", "abstract"],
                "Method": ["id", "name", "code", "language", "start_line", "end_line", "static", "kind"],
                "Variable": ["id", "name", "code", "language", "start_line", "end_line", "type"],
                "Import": ["id", "source", "specifiers", "language", "start_line", "end_line"],
                "Parameter": ["id", "name", "type", "default_value", "position"]
            }
        }
        return info

class GraphBuilder:
    """Builds knowledge graph from parsed code chunks"""
    
    def __init__(self):
        self.neo4j_conn = get_neo4j_connection()
    
    def build_graph_from_chunks(self, chunks: List, file_path: str, file_content: str, project_name: str = None):
        """Build graph from code chunks"""
        print(f"Building graph for file: {file_path}")
        
        # Create file node
        file_node = self._create_file_node(file_path, file_content, project_name)
        
        # Process chunks and create nodes/relationships
        nodes_created = []
        relationships_created = []
        
        for chunk in chunks:
            node = self._create_code_node(chunk, file_node, project_name)
            if node:
                nodes_created.append(node)
                
                # Create relationships
                rels = self._create_relationships(chunk, node)
                relationships_created.extend(rels)
        
        print(f"Created {len(nodes_created)} nodes and {len(relationships_created)} relationships")
        return nodes_created, relationships_created
    
    def _create_file_node(self, file_path: str, content: str, project_name: str = None) -> Dict:
        """Create a file node"""
        import os
        
        file_name = os.path.basename(file_path)
        file_extension = os.path.splitext(file_name)[1].lower()
        language = self._detect_language(file_extension)
        line_count = len(content.splitlines())
        
        query = """
        MERGE (f:File {path: $path})
        SET f.name = $name,
            f.extension = $extension,
            f.language = $language,
            f.size = $size,
            f.line_count = $line_count,
            f.content_hash = $content_hash
        """
        
        if project_name:
            query += ", f.project_name = $project_name"
        
        query += "\n        RETURN f"
        
        import hashlib
        content_hash = hashlib.md5(content.encode()).hexdigest()
        
        params = {
            "path": file_path,
            "name": file_name,
            "extension": file_extension,
            "language": language,
            "size": len(content),
            "line_count": line_count,
            "content_hash": content_hash
        }
        
        if project_name:
            params["project_name"] = project_name
        
        result = self.neo4j_conn.execute_query(query, params)
        return result[0]['f'] if result else None
    
    def _create_code_node(self, chunk, file_node: Dict, project_name: str = None) -> Dict:
        """Create a code element node"""
        labels = self._get_node_labels(chunk)
        properties = self._get_node_properties(chunk)
        
        if not labels:
            return None
        
        # Add project_name to properties
        if project_name:
            properties["project_name"] = project_name
        
        # Create the node
        label_str = ":".join(labels)
        query = f"""
        CREATE (n:{label_str} $properties)
        RETURN n
        """
        
        result = self.neo4j_conn.execute_query(query, {"properties": properties})
        node = result[0]['n'] if result else None
        
        if node and file_node:
            # Create CONTAINS relationship
            contains_query = """
            MATCH (f:File {path: $file_path})
            MATCH (n) WHERE id(n) = $node_id
            MERGE (f)-[r:CONTAINS]->(n)
            SET r.start_line = $start_line,
                r.end_line = $end_line
            """
            
            self.neo4j_conn.execute_query(contains_query, {
                "file_path": file_node['path'],
                "node_id": node.get('id'),
                "start_line": chunk.start_line,
                "end_line": chunk.end_line
            })
        
        return node
    
    def _create_relationships(self, chunk, node: Dict) -> List[Dict]:
        """Create relationships for a code node"""
        relationships = []
        
        # Create different relationships based on chunk type
        if chunk.type in ['function', 'method']:
            # Function calls relationships (would need call analysis)
            pass
        
        if chunk.type == 'class':
            # Class inheritance relationships
            if chunk.metadata.get('super_class'):
                rel = self._create_inheritance_relationship(node, chunk.metadata['super_class'])
                if rel:
                    relationships.append(rel)
        
        if chunk.type in ['function', 'method']:
            # Parameter relationships
            params = chunk.metadata.get('params', [])
            for i, param_name in enumerate(params):
                rel = self._create_parameter_relationship(node, param_name, i)
                if rel:
                    relationships.append(rel)
        
        # Variable usage relationships (would need usage analysis)
        if chunk.type == 'variable':
            pass
        
        # Import relationships
        if chunk.type == 'import':
            for dep in chunk.dependencies:
                rel = self._create_import_relationship(node, dep)
                if rel:
                    relationships.append(rel)
        
        return relationships
    
    def _create_inheritance_relationship(self, class_node: Dict, parent_class_name: str) -> Dict:
        """Create inheritance relationship"""
        query = """
        MATCH (child:Class) WHERE id(child) = $child_id
        MATCH (parent:Class {name: $parent_name})
        MERGE (child)-[r:INHERITS]->(parent)
        RETURN r
        """
        
        try:
            result = self.neo4j_conn.execute_query(query, {
                "child_id": class_node.get('id'),
                "parent_name": parent_class_name
            })
            return result[0]['r'] if result else None
        except:
            return None
    
    def _create_parameter_relationship(self, function_node: Dict, param_name: str, position: int) -> Dict:
        """Create parameter relationship"""
        # First create parameter node
        param_id = f"{function_node.get('id', 'unknown')}_param_{param_name}_{position}"
        
        param_query = """
        CREATE (p:Parameter {id: $id, name: $name, position: $position})
        RETURN p
        """
        
        param_result = self.neo4j_conn.execute_query(param_query, {
            "id": param_id,
            "name": param_name,
            "position": position
        })
        
        param_node = param_result[0]['p'] if param_result else None
        
        if param_node:
            # Create HAS_PARAMETER relationship
            rel_query = """
            MATCH (fn) WHERE id(fn) = $function_id
            MATCH (p:Parameter {id: $param_id})
            MERGE (fn)-[r:HAS_PARAMETER]->(p)
            RETURN r
            """
            
            result = self.neo4j_conn.execute_query(rel_query, {
                "function_id": function_node.get('id'),
                "param_id": param_id
            })
            return result[0]['r'] if result else None
        
        return None
    
    def _create_import_relationship(self, import_node: Dict, source: str) -> Dict:
        """Create import relationship"""
        query = """
        MATCH (i:Import) WHERE id(i) = $import_id
        MERGE (i)-[r:IMPORTS_FROM]->(external:ExternalModule {name: $source})
        RETURN r
        """
        
        try:
            result = self.neo4j_conn.execute_query(query, {
                "import_id": import_node.get('id'),
                "source": source
            })
            return result[0]['r'] if result else None
        except:
            return None
    
    def _get_node_labels(self, chunk) -> List[str]:
        """Get Neo4j labels for a code chunk"""
        type_to_labels = {
            'function': ['Function'],
            'function_declaration': ['Function'],
            'function_expression': ['Function'],
            'arrow_function': ['Function'],
            'method': ['Method'],
            'class': ['Class'],
            'variable': ['Variable'],
            'import': ['Import'],
        }
        
        return type_to_labels.get(chunk.type, [])
    
    def _get_node_properties(self, chunk) -> Dict[str, Any]:
        """Get Neo4j properties for a code chunk"""
        properties = {
            "id": chunk.id,
            "name": chunk.name,
            "code": chunk.code,
            "language": chunk.language,
            "start_line": chunk.start_line,
            "end_line": chunk.end_line,
        }
        
        # Add type-specific properties
        if chunk.type in ['function', 'method', 'function_declaration', 'arrow_function']:
            properties.update({
                "async": chunk.metadata.get('async', False),
                "generator": chunk.metadata.get('generator', False)
            })
            
            if chunk.type == 'method':
                properties.update({
                    "static": chunk.metadata.get('static', False),
                    "kind": chunk.metadata.get('kind', 'method')
                })
        
        elif chunk.type == 'class':
            properties.update({
                "abstract": False,  # Could be detected from metadata
                "methods": chunk.metadata.get('methods', [])
            })
        
        elif chunk.type == 'variable':
            properties.update({
                "declaration_type": chunk.metadata.get('kind', 'var'),
                "names": chunk.metadata.get('names', [])
            })
        
        elif chunk.type == 'import':
            properties.update({
                "source": chunk.metadata.get('source', ''),
                "specifiers": chunk.metadata.get('specifiers', [])
            })
        
        return properties
    
    def _detect_language(self, file_extension: str) -> str:
        """Detect programming language from file extension"""
        extension_map = {
            '.js': 'javascript',
            '.jsx': 'javascript',
            '.ts': 'typescript',
            '.tsx': 'typescript',
            '.php': 'php',
            '.phtml': 'php',
        }
        return extension_map.get(file_extension, 'unknown')

# Global instances
neo4j_schema = Neo4jSchema()
graph_builder = GraphBuilder()

def get_neo4j_schema():
    return neo4j_schema

def get_graph_builder():
    return graph_builder