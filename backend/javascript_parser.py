import esprima
import os
import json
from typing import Dict, List, Any, Optional
from dataclasses import dataclass

@dataclass
class CodeChunk:
    """Represents a chunk of code with metadata"""
    id: str
    code: str
    language: str
    type: str  # function, class, variable, etc.
    name: Optional[str] = None
    file_path: Optional[str] = None
    start_line: Optional[int] = None
    end_line: Optional[int] = None
    dependencies: List[str] = None
    metadata: Dict[str, Any] = None
    
    def __post_init__(self):
        if self.dependencies is None:
            self.dependencies = []
        if self.metadata is None:
            self.metadata = {}

class JavaScriptParser:
    """JavaScript AST-based parser for code chunking"""
    
    def __init__(self):
        self.chunks = []
        self.current_file = None
    
    def parse_file(self, file_path: str, content: str) -> List[CodeChunk]:
        """Parse a JavaScript file and return code chunks"""
        self.chunks = []
        self.current_file = file_path
        
        try:
            # Parse the JavaScript code into an AST
            ast = esprima.parse(content, {
                'loc': True,
                'range': True,
                'comment': True,
                'attachComment': True,
                'jsx': True,
                'tolerant': True
            })
            
            # Convert AST to dictionary for easier traversal
            ast_dict = esprima.toDict(ast)
            
            # Extract different types of code structures
            self._extract_functions(ast_dict, content)
            self._extract_classes(ast_dict, content)
            self._extract_variables(ast_dict, content)
            self._extract_imports(ast_dict, content)
            
            return self.chunks
            
        except Exception as e:
            print(f"Error parsing JavaScript file {file_path}: {e}")
            return []
    
    def _extract_functions(self, ast, content: str):
        """Extract function declarations and expressions"""
        def traverse(node):
            if node is None:
                return
            
            # Function declarations
            if node.get('type') == 'FunctionDeclaration':
                self._create_function_chunk(node, content, 'function_declaration')
            
            # Function expressions
            elif node.get('type') == 'FunctionExpression':
                if node.get('id'):
                    self._create_function_chunk(node, content, 'function_expression')
            
            # Arrow functions
            elif node.get('type') == 'ArrowFunctionExpression':
                self._create_arrow_function_chunk(node, content)
            
            # Method definitions
            elif node.get('type') == 'MethodDefinition':
                self._create_method_chunk(node, content)
            
            # Traverse children
            for key, value in node.items():
                if isinstance(value, dict):
                    traverse(value)
                elif isinstance(value, list):
                    for item in value:
                        if isinstance(item, dict):
                            traverse(item)
        
        traverse(ast)
    
    def _extract_classes(self, ast, content: str):
        """Extract class declarations"""
        def traverse(node):
            if node is None:
                return
            
            if node.get('type') == 'ClassDeclaration':
                self._create_class_chunk(node, content)
            
            # Traverse children
            for key, value in node.items():
                if isinstance(value, dict):
                    traverse(value)
                elif isinstance(value, list):
                    for item in value:
                        if isinstance(item, dict):
                            traverse(item)
        
        traverse(ast)
    
    def _extract_variables(self, ast, content: str):
        """Extract variable declarations"""
        def traverse(node):
            if node is None:
                return
            
            if node.get('type') == 'VariableDeclaration':
                self._create_variable_chunk(node, content)
            
            # Traverse children
            for key, value in node.items():
                if isinstance(value, dict):
                    traverse(value)
                elif isinstance(value, list):
                    for item in value:
                        if isinstance(item, dict):
                            traverse(item)
        
        traverse(ast)
    
    def _extract_imports(self, ast, content: str):
        """Extract import statements"""
        def traverse(node):
            if node is None:
                return
            
            if node.get('type') == 'ImportDeclaration':
                self._create_import_chunk(node, content)
            
            # Traverse children
            for key, value in node.items():
                if isinstance(value, dict):
                    traverse(value)
                elif isinstance(value, list):
                    for item in value:
                        if isinstance(item, dict):
                            traverse(item)
        
        traverse(ast)
    
    def _create_function_chunk(self, node, content: str, chunk_type: str):
        """Create a function chunk"""
        name = node.get('id', {}).get('name', 'anonymous')
        loc = node.get('loc', {})
        start = loc.get('start', {})
        end = loc.get('end', {})
        
        chunk = CodeChunk(
            id=f"{self.current_file}_function_{name}_{start.get('line', 0)}",
            code=self._extract_code(content, node.get('range')),
            language="javascript",
            type=chunk_type,
            name=name,
            file_path=self.current_file,
            start_line=start.get('line'),
            end_line=end.get('line'),
            metadata={
                'params': [param.get('name') for param in node.get('params', [])],
                'async': node.get('async', False),
                'generator': node.get('generator', False)
            }
        )
        self.chunks.append(chunk)
    
    def _create_arrow_function_chunk(self, node, content: str):
        """Create an arrow function chunk"""
        loc = node.get('loc', {})
        start = loc.get('start', {})
        end = loc.get('end', {})
        
        chunk = CodeChunk(
            id=f"{self.current_file}_arrow_function_{start.get('line', 0)}",
            code=self._extract_code(content, node.get('range')),
            language="javascript",
            type="arrow_function",
            file_path=self.current_file,
            start_line=start.get('line'),
            end_line=end.get('line'),
            metadata={
                'params': [param.get('name') for param in node.get('params', [])],
                'async': node.get('async', False),
                'expression': node.get('expression', False)
            }
        )
        self.chunks.append(chunk)
    
    def _create_method_chunk(self, node, content: str):
        """Create a method chunk"""
        key = node.get('key', {})
        name = key.get('name') if isinstance(key, dict) else str(key)
        loc = node.get('loc', {})
        start = loc.get('start', {})
        end = loc.get('end', {})
        
        chunk = CodeChunk(
            id=f"{self.current_file}_method_{name}_{start.get('line', 0)}",
            code=self._extract_code(content, node.get('range')),
            language="javascript",
            type="method",
            name=name,
            file_path=self.current_file,
            start_line=start.get('line'),
            end_line=end.get('line'),
            metadata={
                'kind': node.get('kind'),  # 'method', 'get', 'set', 'constructor'
                'static': node.get('static', False),
                'computed': node.get('computed', False)
            }
        )
        self.chunks.append(chunk)
    
    def _create_class_chunk(self, node, content: str):
        """Create a class chunk"""
        name = node.get('id', {}).get('name', 'anonymous')
        loc = node.get('loc', {})
        start = loc.get('start', {})
        end = loc.get('end', {})
        
        # Extract class methods
        methods = []
        for body_item in node.get('body', {}).get('body', []):
            if body_item.get('type') == 'MethodDefinition':
                method_key = body_item.get('key', {})
                method_name = method_key.get('name') if isinstance(method_key, dict) else str(method_key)
                methods.append(method_name)
        
        chunk = CodeChunk(
            id=f"{self.current_file}_class_{name}",
            code=self._extract_code(content, node.get('range')),
            language="javascript",
            type="class",
            name=name,
            file_path=self.current_file,
            start_line=start.get('line'),
            end_line=end.get('line'),
            metadata={
                'super_class': node.get('superClass', {}).get('name') if node.get('superClass') else None,
                'methods': methods
            }
        )
        self.chunks.append(chunk)
    
    def _create_variable_chunk(self, node, content: str):
        """Create a variable chunk"""
        kind = node.get('kind')  # 'var', 'let', 'const'
        loc = node.get('loc', {})
        start = loc.get('start', {})
        end = loc.get('end', {})
        
        # Extract variable names
        declarations = node.get('declarations', [])
        names = []
        for decl in declarations:
            if decl.get('type') == 'VariableDeclarator':
                name = decl.get('id', {}).get('name')
                if name:
                    names.append(name)
        
        chunk = CodeChunk(
            id=f"{self.current_file}_variable_{start.get('line', 0)}",
            code=self._extract_code(content, node.get('range')),
            language="javascript",
            type="variable",
            file_path=self.current_file,
            start_line=start.get('line'),
            end_line=end.get('line'),
            metadata={
                'kind': kind,
                'names': names
            }
        )
        self.chunks.append(chunk)
    
    def _create_import_chunk(self, node, content: str):
        """Create an import chunk"""
        loc = node.get('loc', {})
        start = loc.get('start', {})
        end = loc.get('end', {})
        
        # Extract import information
        specifiers = []
        for spec in node.get('specifiers', []):
            if spec.get('type') == 'ImportDefaultSpecifier':
                specifiers.append({'type': 'default', 'name': spec.get('local', {}).get('name')})
            elif spec.get('type') == 'ImportSpecifier':
                imported = spec.get('imported', {}).get('name')
                local = spec.get('local', {}).get('name')
                specifiers.append({'type': 'named', 'imported': imported, 'local': local})
        
        source = node.get('source', {}).get('value', '')
        
        chunk = CodeChunk(
            id=f"{self.current_file}_import_{start.get('line', 0)}",
            code=self._extract_code(content, node.get('range')),
            language="javascript",
            type="import",
            file_path=self.current_file,
            start_line=start.get('line'),
            end_line=end.get('line'),
            dependencies=[source],
            metadata={
                'specifiers': specifiers,
                'source': source
            }
        )
        self.chunks.append(chunk)
    
    def _extract_code(self, content: str, range_info) -> str:
        """Extract code snippet using range information"""
        if range_info and len(range_info) == 2:
            start, end = range_info
            return content[start:end]
        return ""