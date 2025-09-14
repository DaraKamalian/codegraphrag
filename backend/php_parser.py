#!/usr/bin/env python3
"""
PHP AST-based parser for CodeGraphRAG

This module provides PHP code parsing capabilities using a custom tokenizer
and AST-like structure since nikic/PHP-Parser is not available as a Python package.
"""

import re
import sys
from typing import List, Dict, Any, Optional
from dataclasses import dataclass

@dataclass
class CodeChunk:
    """Represents a chunk of code with metadata"""
    id: str
    code: str
    language: str
    type: str
    name: str
    file_path: str
    start_line: int
    end_line: int
    metadata: Dict[str, Any]

class PHPTokenizer:
    """Simple PHP tokenizer"""
    
    def __init__(self):
        # PHP token patterns
        self.patterns = [
            (r'<?php\s*', 'PHP_OPEN'),
            (r'\?>', 'PHP_CLOSE'),
            (r'function\s+([a-zA-Z_][a-zA-Z0-9_]*)', 'FUNCTION'),
            (r'class\s+([a-zA-Z_][a-zA-Z0-9_]*)', 'CLASS'),
            (r'interface\s+([a-zA-Z_][a-zA-Z0-9_]*)', 'INTERFACE'),
            (r'trait\s+([a-zA-Z_][a-zA-Z0-9_]*)', 'TRAIT'),
            (r'namespace\s+([a-zA-Z_][a-zA-Z0-9_\\]*)', 'NAMESPACE'),
            (r'use\s+([a-zA-Z_][a-zA-Z0-9_\\]*);', 'USE'),
            (r'require_once\s+[\'"]([^\'"]+)[\'"]', 'REQUIRE_ONCE'),
            (r'require\s+[\'"]([^\'"]+)[\'"]', 'REQUIRE'),
            (r'include_once\s+[\'"]([^\'"]+)[\'"]', 'INCLUDE_ONCE'),
            (r'include\s+[\'"]([^\'"]+)[\'"]', 'INCLUDE'),
            (r'public\s+\$([a-zA-Z_][a-zA-Z0-9_]*)', 'PUBLIC_PROPERTY'),
            (r'private\s+\$([a-zA-Z_][a-zA-Z0-9_]*)', 'PRIVATE_PROPERTY'),
            (r'protected\s+\$([a-zA-Z_][a-zA-Z0-9_]*)', 'PROTECTED_PROPERTY'),
            (r'var\s+\$([a-zA-Z_][a-zA-Z0-9_]*)', 'VAR_PROPERTY'),
            (r'\$([a-zA-Z_][a-zA-Z0-9_]*)\s*=', 'VARIABLE_ASSIGNMENT'),
            (r'const\s+([a-zA-Z_][a-zA-Z0-9_]*)\s*=', 'CONSTANT'),
            (r'([a-zA-Z_][a-zA-Z0-9_]*)\s*\(', 'FUNCTION_CALL'),
            (r'//.*$', 'COMMENT_SINGLE'),
            (r'/\*.*?\*/', 'COMMENT_MULTI'),
            (r'\/\*\*.*?\*\/', 'COMMENT_DOC'),
            (r'"[^"]*"', 'STRING_DOUBLE'),
            (r"'[^']*'", 'STRING_SINGLE'),
            (r'\d+', 'NUMBER'),
            (r'true|false|null', 'KEYWORD'),
            (r'if|else|elseif|foreach|for|while|do|switch|case|break|continue|return|echo|print|try|catch|finally|throw|new|instanceof|extends|implements|abstract|final|static|public|private|protected|const|global|isset|unset|empty|list|each|unset|declare|enddeclare|as|endif|endfor|endforeach| endwhile|endswitch|endwhile|or|and|xor|__FILE__|__LINE__|__DIR__|__FUNCTION__|__CLASS__|__METHOD__|__NAMESPACE__', 'KEYWORD'),
            (r'[+\-*/%=<>!&|^~.?]', 'OPERATOR'),
            (r'[{}();[\],:]', 'PUNCTUATION'),
            (r'\s+', 'WHITESPACE'),
        ]
        
        self.compiled_patterns = [(re.compile(pattern, re.MULTILINE | re.DOTALL), token_type) 
                                 for pattern, token_type in self.patterns]
    
    def tokenize(self, code: str) -> List[Dict[str, Any]]:
        """Tokenize PHP code"""
        tokens = []
        line_num = 1
        pos = 0
        
        while pos < len(code):
            matched = False
            
            for pattern, token_type in self.compiled_patterns:
                match = pattern.match(code, pos)
                if match:
                    value = match.group(0)
                    tokens.append({
                        'type': token_type,
                        'value': value,
                        'line': line_num,
                        'pos': pos
                    })
                    
                    # Update line number
                    line_num += value.count('\n')
                    pos = match.end()
                    matched = True
                    break
            
            if not matched:
                # Skip unknown characters
                pos += 1
        
        return tokens

class PHPParser:
    """PHP code parser that extracts code chunks"""
    
    def __init__(self):
        self.tokenizer = PHPTokenizer()
        self.chunks = []
    
    def parse_file(self, file_path: str, content: str) -> List[CodeChunk]:
        """Parse a PHP file and return code chunks"""
        self.chunks = []
        
        try:
            # Remove PHP open/close tags for easier parsing
            clean_content = re.sub(r'<\?php\s*', '', content)
            clean_content = re.sub(r'\?>', '', clean_content)
            
            # Tokenize the code
            tokens = self.tokenizer.tokenize(clean_content)
            
            # Extract different types of code chunks
            self._extract_functions(tokens, clean_content, file_path)
            self._extract_classes(tokens, clean_content, file_path)
            self._extract_variables(tokens, clean_content, file_path)
            self._extract_imports(tokens, clean_content, file_path)
            self._extract_namespaces(tokens, clean_content, file_path)
            
            return self.chunks
            
        except Exception as e:
            print(f"Error parsing PHP file {file_path}: {e}")
            return []
    
    def _extract_functions(self, tokens: List[Dict[str, Any]], content: str, file_path: str):
        """Extract function definitions"""
        for i, token in enumerate(tokens):
            if token['type'] == 'FUNCTION':
                func_name = token['value'].replace('function ', '').strip()
                
                # Find function body
                start_pos = token['pos']
                brace_count = 0
                func_start_line = token['line']
                func_end_line = func_start_line
                
                # Look for opening brace
                for j in range(i, len(tokens)):
                    if tokens[j]['value'] == '{':
                        brace_count = 1
                        func_start_line = tokens[j]['line']
                        break
                
                # Find matching closing brace
                if brace_count > 0:
                    for j in range(i + 1, len(tokens)):
                        if tokens[j]['value'] == '{':
                            brace_count += 1
                        elif tokens[j]['value'] == '}':
                            brace_count -= 1
                            if brace_count == 0:
                                func_end_line = tokens[j]['line']
                                break
                
                # Extract function code
                lines = content.split('\n')
                start_idx = func_start_line - 1
                end_idx = func_end_line
                
                if start_idx < len(lines) and end_idx <= len(lines):
                    func_code = '\n'.join(lines[start_idx:end_idx])
                    
                    # Extract parameters
                    params = self._extract_function_params(tokens, i)
                    
                    chunk = CodeChunk(
                        id=f"{file_path}_function_{func_name}_{func_start_line}",
                        code=func_code,
                        language="php",
                        type="function",
                        name=func_name,
                        file_path=file_path,
                        start_line=func_start_line,
                        end_line=func_end_line,
                        metadata={
                            "params": params,
                            "visibility": "public"
                        }
                    )
                    # Add dependencies attribute for compatibility
                    chunk.dependencies = []
                    self.chunks.append(chunk)
    
    def _extract_classes(self, tokens: List[Dict[str, Any]], content: str, file_path: str):
        """Extract class definitions"""
        for i, token in enumerate(tokens):
            if token['type'] == 'CLASS':
                class_name = token['value'].replace('class ', '').strip()
                
                # Find class body
                start_pos = token['pos']
                brace_count = 0
                class_start_line = token['line']
                class_end_line = class_start_line
                
                # Look for opening brace
                for j in range(i, len(tokens)):
                    if tokens[j]['value'] == '{':
                        brace_count = 1
                        class_start_line = tokens[j]['line']
                        break
                
                # Find matching closing brace
                if brace_count > 0:
                    for j in range(i + 1, len(tokens)):
                        if tokens[j]['value'] == '{':
                            brace_count += 1
                        elif tokens[j]['value'] == '}':
                            brace_count -= 1
                            if brace_count == 0:
                                class_end_line = tokens[j]['line']
                                break
                
                # Extract class code
                lines = content.split('\n')
                start_idx = class_start_line - 1
                end_idx = class_end_line
                
                if start_idx < len(lines) and end_idx <= len(lines):
                    class_code = '\n'.join(lines[start_idx:end_idx])
                    
                    # Check for inheritance
                    extends = None
                    for j in range(i + 1, min(i + 10, len(tokens))):
                        if tokens[j]['type'] == 'KEYWORD' and tokens[j]['value'] == 'extends':
                            if j + 1 < len(tokens):
                                extends = tokens[j + 1]['value']
                                break
                    
                    chunk = CodeChunk(
                        id=f"{file_path}_class_{class_name}_{class_start_line}",
                        code=class_code,
                        language="php",
                        type="class",
                        name=class_name,
                        file_path=file_path,
                        start_line=class_start_line,
                        end_line=class_end_line,
                        metadata={
                            "extends": extends,
                            "methods": [],
                            "properties": []
                        }
                    )
                    # Add dependencies attribute for compatibility
                    chunk.dependencies = []
                    self.chunks.append(chunk)
    
    def _extract_variables(self, tokens: List[Dict[str, Any]], content: str, file_path: str):
        """Extract variable declarations"""
        for i, token in enumerate(tokens):
            if token['type'] in ['PUBLIC_PROPERTY', 'PRIVATE_PROPERTY', 'PROTECTED_PROPERTY', 'VAR_PROPERTY']:
                var_name = token['value'].split('$')[1].strip()
                
                # Extract visibility
                visibility = token['type'].split('_')[0].lower()
                if token['type'] == 'VAR_PROPERTY':
                    visibility = 'public'
                
                # Find the end of the variable declaration
                end_line = token['line']
                for j in range(i, len(tokens)):
                    if tokens[j]['value'] == ';':
                        end_line = tokens[j]['line']
                        break
                
                chunk = CodeChunk(
                    id=f"{file_path}_variable_{var_name}_{token['line']}",
                    code=token['value'],
                    language="php",
                    type="variable",
                    name=var_name,
                    file_path=file_path,
                    start_line=token['line'],
                    end_line=end_line,
                    metadata={
                        "visibility": visibility,
                        "declaration_type": "property"
                    }
                )
                # Add dependencies attribute for compatibility
                chunk.dependencies = []
                self.chunks.append(chunk)
    
    def _extract_imports(self, tokens: List[Dict[str, Any]], content: str, file_path: str):
        """Extract import/use statements"""
        for i, token in enumerate(tokens):
            if token['type'] in ['USE', 'REQUIRE', 'REQUIRE_ONCE', 'INCLUDE', 'INCLUDE_ONCE']:
                import_type = token['type'].lower()
                
                # Extract the imported path/class
                if token['type'] == 'USE':
                    import_path = token['value'].replace('use ', '').replace(';', '').strip()
                else:
                    import_path = token['value'].split("'")[1] if "'" in token['value'] else token['value'].split('"')[1]
                
                import_path_clean = import_path.replace('/', '_').replace('\\', '_')
                chunk = CodeChunk(
                    id=f"{file_path}_import_{import_path_clean}_{token['line']}",
                    code=token['value'],
                    language="php",
                    type="import",
                    name=import_path,
                    file_path=file_path,
                    start_line=token['line'],
                    end_line=token['line'],
                    metadata={
                        "import_type": import_type,
                        "source": import_path
                    }
                )
                # Add dependencies attribute for compatibility with graph builder
                chunk.dependencies = [import_path]
                self.chunks.append(chunk)
    
    def _extract_namespaces(self, tokens: List[Dict[str, Any]], content: str, file_path: str):
        """Extract namespace declarations"""
        for i, token in enumerate(tokens):
            if token['type'] == 'NAMESPACE':
                namespace_name = token['value'].replace('namespace ', '').replace(';', '').strip()
                
                namespace_clean = namespace_name.replace('\\', '_')
                chunk = CodeChunk(
                    id=f"{file_path}_namespace_{namespace_clean}_{token['line']}",
                    code=token['value'],
                    language="php",
                    type="namespace",
                    name=namespace_name,
                    file_path=file_path,
                    start_line=token['line'],
                    end_line=token['line'],
                    metadata={
                        "namespace": namespace_name
                    }
                )
                # Add dependencies attribute for compatibility
                chunk.dependencies = []
                self.chunks.append(chunk)
    
    def _extract_function_params(self, tokens: List[Dict[str, Any]], func_token_index: int) -> List[str]:
        """Extract function parameters from tokens"""
        params = []
        
        # Look for opening parenthesis
        for i in range(func_token_index, min(func_token_index + 20, len(tokens))):
            if tokens[i]['value'] == '(':
                # Extract tokens until closing parenthesis
                param_tokens = []
                for j in range(i + 1, len(tokens)):
                    if tokens[j]['value'] == ')':
                        break
                    if tokens[j]['type'] not in ['WHITESPACE', 'PUNCTUATION']:
                        param_tokens.append(tokens[j]['value'])
                
                # Join parameter tokens and split by commas
                if param_tokens:
                    param_str = ' '.join(param_tokens)
                    params = [p.strip().replace('$', '') for p in param_str.split(',') if p.strip()]
                break
        
        return params

# Test function
def test_php_parser():
    """Test the PHP parser with sample code"""
    php_code = '''
    <?php
    namespace MyApp\\Models;
    
    use Database\\Connection;
    use Helpers\\Logger;
    
    class User {
        private $id;
        public $name;
        protected $email;
        
        public function __construct($id, $name, $email) {
            $this->id = $id;
            $this->name = $name;
            $this->email = $email;
        }
        
        public function getName() {
            return $this->name;
        }
        
        protected function validateEmail($email) {
            return filter_var($email, FILTER_VALIDATE_EMAIL);
        }
    }
    
    function calculateTotal($items) {
        $total = 0;
        foreach ($items as $item) {
            $total += $item['price'];
        }
        return $total;
    }
    
    require_once 'config.php';
    require 'helpers.php';
    ?>
    '''
    
    parser = PHPParser()
    chunks = parser.parse_file('test.php', php_code)
    
    print(f"Found {len(chunks)} PHP code chunks:")
    for i, chunk in enumerate(chunks, 1):
        print(f"{i}. {chunk.type}: {chunk.name} (lines {chunk.start_line}-{chunk.end_line})")
    
    return chunks

if __name__ == "__main__":
    test_php_parser()