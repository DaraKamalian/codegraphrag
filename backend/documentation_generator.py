"""
Technical Documentation Generator for CodeGraphRAG

This module generates comprehensive technical documentation from code knowledge graphs
by analyzing the structure, relationships, and semantics of the codebase.
"""

from typing import Dict, List, Any, Optional
from dataclasses import dataclass
from datetime import datetime
import re
from collections import defaultdict

from neo4j_connection import get_neo4j_connection
from similarity_search import get_similarity_service


@dataclass
class DocumentationSection:
    """Represents a section of the generated documentation"""
    title: str
    content: str
    level: int = 1
    metadata: Optional[Dict[str, Any]] = None


class DocumentationGenerator:
    """Generates technical documentation from code knowledge graphs"""
    
    def __init__(self):
        self.neo4j_conn = get_neo4j_connection()
        self.similarity_search = get_similarity_service()
    
    def generate_project_documentation(self, project_name: str) -> str:
        """Generate comprehensive documentation for a project"""
        
        try:
            # Test database connection
            self.neo4j_conn.connect()
        except Exception as e:
            return self._generate_error_documentation(project_name, f"Database connection failed: {str(e)}")
        
        # Get project overview
        overview = self._generate_project_overview(project_name)
        
        # Generate documentation sections
        sections = [
            DocumentationSection("Project Overview", overview, 1),
            DocumentationSection("Architecture", self._generate_architecture_section(project_name), 1),
            DocumentationSection("File Structure", self._generate_file_structure_section(project_name), 1),
            DocumentationSection("Classes and Objects", self._generate_classes_section(project_name), 1),
            DocumentationSection("Functions and Methods", self._generate_functions_section(project_name), 1),
            DocumentationSection("Dependencies and Imports", self._generate_dependencies_section(project_name), 1),
            DocumentationSection("Data Flow", self._generate_data_flow_section(project_name), 1),
            DocumentationSection("API Endpoints", self._generate_api_section(project_name), 1),
            DocumentationSection("Configuration", self._generate_configuration_section(project_name), 1),
            DocumentationSection("Testing", self._generate_testing_section(project_name), 1),
        ]
        
        # Combine all sections
        documentation = self._combine_sections(sections)
        
        return documentation
    
    def _generate_project_overview(self, project_name: str) -> str:
        """Generate project overview section"""
        
        # Get basic project statistics
        stats_query = f"""
        MATCH (f:File {{project_name: $project_name}})
        OPTIONAL MATCH (f)-[:CONTAINS]->(fn:Function)
        OPTIONAL MATCH (f)-[:CONTAINS]->(c:Class)
        OPTIONAL MATCH (f)-[:CONTAINS]->(v:Variable)
        OPTIONAL MATCH (f)-[:CONTAINS]->(imp:Import)
        RETURN 
            count(DISTINCT f) as file_count,
            count(DISTINCT fn) as function_count,
            count(DISTINCT c) as class_count,
            count(DISTINCT v) as variable_count,
            count(DISTINCT imp) as import_count,
            collect(DISTINCT f.language) as languages
        """
        
        result = self.neo4j_conn.execute_query(stats_query, {"project_name": project_name})
        
        if not result:
            return f"No data found for project: {project_name}"
        
        stats = result[0]
        languages = ", ".join(filter(None, stats.get("languages", [])))
        
        # Get file extensions distribution
        extensions_query = f"""
        MATCH (f:File {{project_name: $project_name}})
        RETURN f.extension as extension, count(*) as count
        ORDER BY count DESC
        """
        
        extensions_result = self.neo4j_conn.execute_query(extensions_query, {"project_name": project_name})
        extensions = "\n".join([f"- {row['extension']}: {row['count']} files" for row in extensions_result])
        
        overview = f"""
# Project Overview

This is a comprehensive technical documentation for **{project_name}**, generated automatically from code analysis.

## Project Statistics

- **Total Files**: {stats['file_count']}
- **Functions**: {stats['function_count']}
- **Classes**: {stats['class_count']}
- **Variables**: {stats['variable_count']}
- **Imports**: {stats['import_count']}
- **Languages**: {languages}

## File Type Distribution

{extensions}

## Documentation Structure

This documentation covers the following aspects of the project:

1. **Architecture**: High-level system design and components
2. **File Structure**: Organization and hierarchy of code files
3. **Classes and Objects**: Object-oriented design and class relationships
4. **Functions and Methods**: Functional components and their signatures
5. **Dependencies and Imports**: External and internal dependencies
6. **Data Flow**: How data moves through the system
7. **API Endpoints**: Available interfaces and their specifications
8. **Configuration**: Setup and configuration options
9. **Testing**: Test coverage and testing strategies

*Generated on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*
"""
        
        return overview
    
    def _generate_architecture_section(self, project_name: str) -> str:
        """Generate architecture overview section"""
        
        # Get entry points and main files
        entry_points_query = f"""
        MATCH (f:File {{project_name: $project_name}})
        WHERE f.path CONTAINS 'index' OR f.path CONTAINS 'main' OR f.path CONTAINS 'app'
        RETURN f.path as path, f.language as language, f.size as size
        ORDER BY size DESC
        LIMIT 5
        """
        
        entry_points = self.neo4j_conn.execute_query(entry_points_query, {"project_name": project_name})
        
        # Get main directories/structure
        structure_query = f"""
        MATCH (f:File {{project_name: $project_name}})
        RETURN DISTINCT split(f.path, '/')[0] as main_directory, count(*) as file_count
        ORDER BY file_count DESC
        LIMIT 10
        """
        
        structure = self.neo4j_conn.execute_query(structure_query, {"project_name": project_name})
        
        entry_points_text = "\n".join([f"- **{row['path']}** ({row['language']}, {row['size']} bytes)" for row in entry_points])
        structure_text = "\n".join([f"- **{row['main_directory']}/** ({row['file_count']} files)" for row in structure])
        
        architecture = f"""
# Architecture

## Entry Points

The main entry points for this project include:

{entry_points_text}

## Directory Structure

The project is organized into the following main directories:

{structure_text}

## System Components

Based on the code analysis, this project appears to be a web application with the following components:

- **Backend**: Server-side logic and API endpoints
- **Frontend**: User interface components
- **Database**: Data storage and retrieval systems
- **Configuration**: Application settings and environment variables
"""
        
        return architecture
    
    def _generate_file_structure_section(self, project_name: str) -> str:
        """Generate detailed file structure section"""
        
        # Get all files with their details
        files_query = f"""
        MATCH (f:File {{project_name: $project_name}})
        OPTIONAL MATCH (f)-[:CONTAINS]->(fn:Function)
        OPTIONAL MATCH (f)-[:CONTAINS]->(c:Class)
        RETURN 
            f.path as path,
            f.language as language,
            f.size as size,
            count(DISTINCT fn) as functions,
            count(DISTINCT c) as classes
        ORDER BY path
        """
        
        files = self.neo4j_conn.execute_query(files_query, {"project_name": project_name})
        
        # Group by directory
        directory_structure = defaultdict(list)
        for file in files:
            path_parts = file['path'].split('/')
            if len(path_parts) > 1:
                directory = path_parts[0]
                directory_structure[directory].append(file)
        
        # Generate markdown structure
        structure_text = ""
        for directory, dir_files in sorted(directory_structure.items()):
            structure_text += f"\n## {directory}/\n\n"
            
            for file in dir_files:
                file_info = f"**{file['path'].split('/')[-1]}**"
                file_info += f" ({file['language']}, {file['size']} bytes)"
                
                if file['functions'] > 0 or file['classes'] > 0:
                    components = []
                    if file['functions'] > 0:
                        components.append(f"{file['functions']} functions")
                    if file['classes'] > 0:
                        components.append(f"{file['classes']} classes")
                    file_info += f" - {', '.join(components)}"
                
                structure_text += f"- {file_info}\n"
        
        return f"""# File Structure

The project contains the following files organized by directory:

{structure_text}
"""
    
    def _generate_classes_section(self, project_name: str) -> str:
        """Generate classes and objects documentation"""
        
        # Get all classes with their details
        classes_query = f"""
        MATCH (c:Class {{project_name: $project_name}})
        OPTIONAL MATCH (c)-[:HAS_METHOD]->(m:Method)
        OPTIONAL MATCH (c)-[:INHERITS_FROM]->(parent:Class)
        OPTIONAL MATCH (c)-[:HAS_PROPERTY]->(p:Variable)
        RETURN 
            c.name as name,
            c.file_path as file_path,
            c.language as language,
            collect(DISTINCT m.name) as methods,
            collect(DISTINCT parent.name) as parent_classes,
            collect(DISTINCT p.name) as properties
        ORDER BY c.name
        """
        
        classes = self.neo4j_conn.execute_query(classes_query, {"project_name": project_name})
        
        if not classes:
            return "# Classes and Objects\n\nNo classes found in this project.\n"
        
        classes_text = ""
        for cls in classes:
            classes_text += f"\n## {cls['name']}\n\n"
            classes_text += f"- **File**: `{cls['file_path']}`\n"
            classes_text += f"- **Language**: {cls['language']}\n"
            
            if cls['parent_classes']:
                classes_text += f"- **Inherits from**: {', '.join(filter(None, cls['parent_classes']))}\n"
            
            if cls['methods']:
                classes_text += f"- **Methods**: {', '.join(filter(None, cls['methods']))}\n"
            
            if cls['properties']:
                classes_text += f"- **Properties**: {', '.join(filter(None, cls['properties']))}\n"
        
        return f"""# Classes and Objects

The project contains {len(classes)} classes:

{classes_text}
"""
    
    def _generate_functions_section(self, project_name: str) -> str:
        """Generate functions and methods documentation"""
        
        # Get all functions with their details
        functions_query = f"""
        MATCH (fn:Function {{project_name: $project_name}})
        OPTIONAL MATCH (fn)-[:HAS_PARAMETER]->(p:Parameter)
        OPTIONAL MATCH (fn)-[:CALLS]->(target:Function)
        OPTIONAL MATCH (fn)-[:LOCATED_IN]->(f:File)
        RETURN 
            fn.name as name,
            fn.file_path as file_path,
            fn.language as language,
            fn.function_type as function_type,
            collect(DISTINCT p.name) as parameters,
            collect(DISTINCT target.name) as calls,
            f.path as container_file
        ORDER BY fn.name
        """
        
        functions = self.neo4j_conn.execute_query(functions_query, {"project_name": project_name})
        
        if not functions:
            return "# Functions and Methods\n\nNo functions found in this project.\n"
        
        # Group by type
        functions_by_type = defaultdict(list)
        for fn in functions:
            func_type = fn['function_type'] or 'function'
            functions_by_type[func_type].append(fn)
        
        functions_text = ""
        for func_type, funcs in functions_by_type.items():
            functions_text += f"\n## {func_type.title()}s\n\n"
            
            for fn in funcs:
                functions_text += f"### {fn['name']}\n\n"
                functions_text += f"- **File**: `{fn['file_path']}`\n"
                functions_text += f"- **Language**: {fn['language']}\n"
                
                if fn['parameters']:
                    functions_text += f"- **Parameters**: {', '.join(filter(None, fn['parameters']))}\n"
                
                if fn['calls']:
                    functions_text += f"- **Calls**: {', '.join(filter(None, fn['calls']))}\n"
                
                functions_text += "\n"
        
        return f"""# Functions and Methods

The project contains {len(functions)} functions and methods:

{functions_text}
"""
    
    def _generate_dependencies_section(self, project_name: str) -> str:
        """Generate dependencies and imports documentation"""
        
        # Get all imports
        imports_query = f"""
        MATCH (imp:Import {{project_name: $project_name}})
        OPTIONAL MATCH (imp)-[:IMPORTED_FROM]->(f:File)
        RETURN 
            imp.name as name,
            imp.import_type as import_type,
            imp.source as source,
            collect(DISTINCT f.path) as used_in_files
        ORDER BY imp.name
        """
        
        imports = self.neo4j_conn.execute_query(imports_query, {"project_name": project_name})
        
        if not imports:
            return "# Dependencies and Imports\n\nNo external dependencies found.\n"
        
        # Group by import type
        imports_by_type = defaultdict(list)
        for imp in imports:
            imp_type = imp['import_type'] or 'unknown'
            imports_by_type[imp_type].append(imp)
        
        dependencies_text = ""
        for imp_type, imps in imports_by_type.items():
            dependencies_text += f"\n## {imp_type.title()} Imports\n\n"
            
            for imp in imps:
                dependencies_text += f"### {imp['name']}\n\n"
                dependencies_text += f"- **Source**: {imp['source'] or 'Unknown'}\n"
                
                if imp['used_in_files']:
                    dependencies_text += f"- **Used in**: {', '.join(imp['used_in_files'])}\n"
                
                dependencies_text += "\n"
        
        return f"""# Dependencies and Imports

The project uses {len(imports)} external dependencies:

{dependencies_text}
"""
    
    def _generate_data_flow_section(self, project_name: str) -> str:
        """Generate data flow documentation"""
        
        # Get function call relationships
        call_graph_query = f"""
        MATCH (caller:Function {{project_name: $project_name}})-[:CALLS]->(callee:Function {{project_name: $project_name}})
        RETURN caller.name as caller, callee.name as callee, count(*) as call_count
        ORDER BY call_count DESC
        LIMIT 20
        """
        
        call_graph = self.neo4j_conn.execute_query(call_graph_query, {"project_name": project_name})
        
        # Get data flow between files
        file_flow_query = f"""
        MATCH (f1:File {{project_name: $project_name}})-[:CONTAINS]->(fn:Function)-[:CALLS]->(target:Function)-[:LOCATED_IN]->(f2:File {{project_name: $project_name}})
        WHERE f1.path <> f2.path
        RETURN f1.path as source_file, f2.path as target_file, count(*) as interaction_count
        ORDER BY interaction_count DESC
        LIMIT 10
        """
        
        file_flow = self.neo4j_conn.execute_query(file_flow_query, {"project_name": project_name})
        
        call_graph_text = "\n".join([f"- **{row['caller']}** calls **{row['callee']}** ({row['call_count']} times)" for row in call_graph])
        file_flow_text = "\n".join([f"- **{row['source_file']}** → **{row['target_file']}** ({row['interaction_count']} interactions)" for row in file_flow])
        
        data_flow = f"""
# Data Flow

## Function Call Graph

The most frequent function calls in the project:

{call_graph_text if call_graph else "No significant function calls found."}

## File Interactions

Data flow between different files:

{file_flow_text if file_flow else "No significant file interactions found."}

## Key Data Flows

Based on the analysis, the main data flows in this project are:

1. **User Input**: Data enters through the frontend interface
2. **API Processing**: Backend processes requests through various endpoints
3. **Database Operations**: Data is stored and retrieved from the database
4. **Response Generation**: Processed data is returned to the frontend
"""
        
        return data_flow
    
    def _generate_api_section(self, project_name: str) -> str:
        """Generate API endpoints documentation"""
        
        # Look for API-related functions
        api_functions_query = f"""
        MATCH (fn:Function {{project_name: $project_name}})
        WHERE fn.name CONTAINS 'api' OR fn.name CONTAINS 'route' OR fn.name CONTAINS 'endpoint'
        OPTIONAL MATCH (fn)-[:HAS_PARAMETER]->(p:Parameter)
        RETURN 
            fn.name as name,
            fn.file_path as file_path,
            fn.language as language,
            collect(DISTINCT p.name) as parameters
        ORDER BY fn.name
        """
        
        api_functions = self.neo4j_conn.execute_query(api_functions_query, {"project_name": project_name})
        
        # Look for HTTP methods
        http_methods = ['GET', 'POST', 'PUT', 'DELETE', 'PATCH']
        api_endpoints = []
        
        for fn in api_functions:
            for method in http_methods:
                if method.lower() in fn['name'].lower():
                    api_endpoints.append({
                        'method': method,
                        'name': fn['name'],
                        'file_path': fn['file_path'],
                        'parameters': fn['parameters']
                    })
        
        if not api_endpoints:
            return "# API Endpoints\n\nNo API endpoints found in this project.\n"
        
        api_text = ""
        for endpoint in api_endpoints:
            api_text += f"\n## {endpoint['method']} {endpoint['name']}\n\n"
            api_text += f"- **File**: `{endpoint['file_path']}`\n"
            
            if endpoint['parameters']:
                api_text += f"- **Parameters**: {', '.join(filter(None, endpoint['parameters']))}\n"
            
            api_text += "\n"
        
        return f"""# API Endpoints

The project exposes {len(api_endpoints)} API endpoints:

{api_text}
"""
    
    def _generate_configuration_section(self, project_name: str) -> str:
        """Generate configuration documentation"""
        
        # Look for configuration files and variables
        config_files_query = f"""
        MATCH (f:File {{project_name: $project_name}})
        WHERE f.path CONTAINS 'config' OR f.path CONTAINS 'env' OR f.path CONTAINS 'setting'
        RETURN f.path as path, f.language as language, f.size as size
        ORDER BY path
        """
        
        config_files = self.neo4j_conn.execute_query(config_files_query, {"project_name": project_name})
        
        # Look for configuration variables
        config_vars_query = f"""
        MATCH (v:Variable {{project_name: $project_name}})
        WHERE v.name CONTAINS 'config' OR v.name CONTAINS 'env' OR v.name CONTAINS 'setting'
        RETURN v.name as name, v.file_path as file_path, v.language as language
        ORDER BY v.name
        """
        
        config_vars = self.neo4j_conn.execute_query(config_vars_query, {"project_name": project_name})
        
        config_files_text = "\n".join([f"- **{row['path']}** ({row['language']}, {row['size']} bytes)" for row in config_files])
        config_vars_text = "\n".join([f"- **{row['name']}** in `{row['file_path']}`" for row in config_vars])
        
        configuration = f"""
# Configuration

## Configuration Files

The project contains the following configuration files:

{config_files_text if config_files else "No dedicated configuration files found."}

## Configuration Variables

Key configuration variables found in the code:

{config_vars_text if config_vars else "No configuration variables found."}

## Environment Setup

Based on the code analysis, this project likely requires the following environment setup:

1. **Database Connections**: Neo4j and ChromaDB configurations
2. **API Keys**: OpenAI API credentials for embeddings and chat
3. **Server Settings**: Host, port, and other server configurations
4. **File Paths**: Upload directories and temporary file locations
"""
        
        return configuration
    
    def _generate_testing_section(self, project_name: str) -> str:
        """Generate testing documentation"""
        
        # Look for test files
        test_files_query = f"""
        MATCH (f:File {{project_name: $project_name}})
        WHERE f.path CONTAINS 'test' OR f.path CONTAINS 'spec'
        RETURN f.path as path, f.language as language, f.size as size
        ORDER BY path
        """
        
        test_files = self.neo4j_conn.execute_query(test_files_query, {"project_name": project_name})
        
        # Look for test functions
        test_functions_query = f"""
        MATCH (fn:Function {{project_name: $project_name}})
        WHERE fn.name CONTAINS 'test' OR fn.name CONTAINS 'spec'
        RETURN fn.name as name, fn.file_path as file_path, fn.language as language
        ORDER BY fn.name
        """
        
        test_functions = self.neo4j_conn.execute_query(test_functions_query, {"project_name": project_name})
        
        test_files_text = "\n".join([f"- **{row['path']}** ({row['language']}, {row['size']} bytes)" for row in test_files])
        test_functions_text = "\n".join([f"- **{row['name']}** in `{row['file_path']}`" for row in test_functions])
        
        testing = f"""
# Testing

## Test Files

The project contains the following test files:

{test_files_text if test_files else "No test files found."}

## Test Functions

Test functions identified in the codebase:

{test_functions_text if test_functions else "No test functions found."}

## Testing Strategy

Based on the code analysis, this project should implement the following testing strategy:

1. **Unit Tests**: Test individual functions and methods
2. **Integration Tests**: Test database connections and API endpoints
3. **End-to-End Tests**: Test the complete workflow from file upload to documentation generation
4. **Performance Tests**: Test with large codebases and multiple concurrent users

## Test Coverage

To ensure comprehensive testing, the following areas should be covered:

- File upload and processing
- Database operations (Neo4j and ChromaDB)
- API endpoint functionality
- Error handling and edge cases
- Documentation generation accuracy
"""
        
        return testing
    
    def _combine_sections(self, sections: List[DocumentationSection]) -> str:
        """Combine all documentation sections into a single markdown document"""
        
        documentation = f"""# CodeGraphRAG Technical Documentation

*This documentation was automatically generated by CodeGraphRAG based on code analysis.*

---

"""
        
        for section in sections:
            documentation += f"{section.content}\n\n---\n\n"
        
        documentation += f"""
*Documentation generated on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*
*Generated by CodeGraphRAG v1.0*
"""
        
        return documentation
    
    def _generate_error_documentation(self, project_name: str, error_message: str) -> str:
        """Generate error documentation when database is not available"""
        return f"""# Technical Documentation: {project_name}

*Generated by CodeGraphRAG*

---

## Error

Unable to generate technical documentation due to the following error:

**{error_message}**

## Possible Solutions

1. **Check Database Connection**: Ensure Neo4j database is running and accessible
2. **Verify Project Name**: Confirm the project name is correct and exists in the database
3. **Check Configuration**: Verify database connection settings in the configuration file
4. **Restart Services**: Try restarting the application and database services

## Manual Documentation Generation

If the database is not available, you can still generate basic documentation by:

1. **File Analysis**: Manually review the source code files
2. **Code Comments**: Extract documentation from code comments
3. **README Files**: Check for existing documentation in the project
4. **Package Files**: Review package.json, composer.json, or similar configuration files

## Support

For assistance with documentation generation, please check the application logs or contact support.

*Generated on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*
*Generated by CodeGraphRAG v1.0*
"""
    
    def generate_function_documentation(self, function_name: str, project_name: str) -> str:
        """Generate detailed documentation for a specific function"""
        
        # Get function details
        function_query = f"""
        MATCH (fn:Function {{name: $function_name, project_name: $project_name}})
        OPTIONAL MATCH (fn)-[:HAS_PARAMETER]->(p:Parameter)
        OPTIONAL MATCH (fn)-[:CALLS]->(target:Function)
        OPTIONAL MATCH (fn)-[:LOCATED_IN]->(f:File)
        OPTIONAL MATCH (caller:Function)-[:CALLS]->(fn)
        RETURN 
            fn.name as name,
            fn.file_path as file_path,
            fn.language as language,
            fn.function_type as function_type,
            collect(DISTINCT p.name) as parameters,
            collect(DISTINCT target.name) as calls,
            f.path as container_file,
            collect(DISTINCT caller.name) as called_by
        """
        
        result = self.neo4j_conn.execute_query(function_query, {"function_name": function_name, "project_name": project_name})
        
        if not result:
            return f"# Function Documentation\n\nFunction '{function_name}' not found in project '{project_name}'."
        
        fn_data = result[0]
        
        # Get similar functions for context
        similar_functions = self.similarity_search.search_similar_code(
            query=function_name,
            n_results=3,
            project_name=project_name,
            chunk_type="function"
        )
        
        doc = f"""# Function Documentation: {fn_data['name']}

## Overview

- **Name**: {fn_data['name']}
- **File**: `{fn_data['file_path']}`
- **Language**: {fn_data['language']}
- **Type**: {fn_data['function_type'] or 'Function'}

## Parameters

{', '.join(filter(None, fn_data['parameters'])) or 'No parameters'}

## Function Calls

This function calls the following functions:
{', '.join(filter(None, fn_data['calls'])) or 'No function calls'}

## Called By

This function is called by:
{', '.join(filter(None, fn_data['called_by'])) or 'Not called by any function'}

## Similar Functions

Based on semantic analysis, similar functions include:
"""
        
        for similar in similar_functions:
            doc += f"- **{similar.metadata.get('name', 'Unknown')}** in `{similar.metadata.get('file_path', 'Unknown')}`\n"
        
        return doc