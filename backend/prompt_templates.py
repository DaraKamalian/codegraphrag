#!/usr/bin/env python3
"""
Prompt Templates for CodeGraphRAG

This module implements optimized prompt templates for gpt-4o-mini to minimize hallucination
and provide accurate responses about code structure and relationships.
"""

import sys
import logging
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass
from enum import Enum
import json

# Add project root to path
sys.path.append('/Users/dara/Desktop/codegraphrag/backend')

from similarity_search import get_similarity_service, SearchResult
from cypher_translator import get_cypher_translator, CypherQuery

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class QueryType(Enum):
    """Types of queries supported by the chat system"""
    RAG = "rag"  # Retrieval-Augmented Generation using ChromaDB
    CYPHER = "cypher"  # Direct graph queries using Neo4j
    HYBRID = "hybrid"  # Combination of both approaches
    GENERAL = "general"  # General knowledge questions

@dataclass
class ChatContext:
    """Context for chat conversations"""
    project_name: Optional[str] = None
    language_filter: Optional[str] = None
    recent_queries: List[str] = None
    previous_results: List[Dict[str, Any]] = None
    
    def __post_init__(self):
        if self.recent_queries is None:
            self.recent_queries = []
        if self.previous_results is None:
            self.previous_results = []

@dataclass
class PromptTemplate:
    """Represents a prompt template with variables"""
    template: str
    variables: List[str]
    description: str
    query_type: QueryType

class PromptTemplateManager:
    """Manages prompt templates for different query types"""
    
    def __init__(self):
        self.templates = self._initialize_templates()
        self.system_prompt = self._get_system_prompt()
        
    def _initialize_templates(self) -> Dict[str, PromptTemplate]:
        """Initialize all prompt templates"""
        return {
            # RAG-based templates
            "code_explanation": PromptTemplate(
                template="""You are a code analysis assistant. Based on the following relevant code chunks from the project '{project_name}', please explain the code structure and functionality.

Context:
{context}

User Question: {question}

Instructions:
1. Base your answer ONLY on the provided code context
2. Do not make assumptions about code not shown in the context
3. If the context doesn't contain enough information, say so clearly
4. Focus on the actual code implementation, not hypothetical scenarios
5. Mention the file names and line numbers when referring to specific code

Answer:""",
                variables=["project_name", "context", "question"],
                description="Explain code based on retrieved chunks",
                query_type=QueryType.RAG
            ),
            
            "functionality_search": PromptTemplate(
                template="""Search for code that provides the following functionality in project '{project_name}':

Functionality Request: {question}

Relevant Code Chunks Found:
{context}

Instructions:
1. Analyze the provided code chunks for the requested functionality
2. Explain how each chunk implements (or doesn't implement) the functionality
3. If no relevant code is found, state this clearly
4. Do not invent functionality that doesn't exist in the code
5. Provide specific code examples when available

Analysis:""",
                variables=["project_name", "context", "question"],
                description="Search for specific functionality in code",
                query_type=QueryType.RAG
            ),
            
            # Cypher-based templates
            "graph_query": PromptTemplate(
                template="""You are a code analysis assistant. Based on the following graph database query results from project '{project_name}', please answer the user's question.

Graph Query Results:
{results}

Original Question: {question}

Query Executed: {query_description}

Instructions:
1. Base your answer ONLY on the provided query results
2. Do not make assumptions about data not shown in the results
3. If the results are empty, explain what this means
4. Focus on the actual relationships and structures found
5. Provide specific examples from the results

Answer:""",
                variables=["project_name", "results", "question", "query_description"],
                description="Answer based on graph query results",
                query_type=QueryType.CYPHER
            ),
            
            "relationship_analysis": PromptTemplate(
                template="""Analyze the code relationships in project '{project_name}' based on the following graph query results:

Relationship Query Results:
{results}

Question: {question}

Instructions:
1. Focus on the actual relationships shown in the results
2. Explain the significance of these relationships
3. Identify patterns or dependencies
4. Do not infer relationships not explicitly shown
5. If no relationships are found, explain what this might mean

Analysis:""",
                variables=["project_name", "results", "question"],
                description="Analyze code relationships from graph data",
                query_type=QueryType.CYPHER
            ),
            
            # Hybrid templates
            "comprehensive_analysis": PromptTemplate(
                template="""Provide a comprehensive analysis for project '{project_name}' based on both semantic search and graph query results.

Semantic Search Results (Code Chunks):
{context}

Graph Query Results (Relationships):
{results}

Question: {question}

Instructions:
1. Combine insights from both code chunks and relationship data
2. Prioritize information from the graph query results as they show actual relationships
3. Use semantic search results to provide code examples and implementation details
4. Resolve any contradictions between the two sources (prefer graph data)
5. Provide a holistic view of the codebase structure

Comprehensive Analysis:""",
                variables=["project_name", "context", "results", "question"],
                description="Combine RAG and Cypher results for comprehensive analysis",
                query_type=QueryType.HYBRID
            ),
            
            # General knowledge templates
            "code_best_practices": PromptTemplate(
                template="""Provide guidance on code best practices for the following question about project '{project_name}':

Question: {question}

Relevant Code Context (if available):
{context}

Instructions:
1. Provide general best practices for the coding concept in question
2. Reference the specific code context when available to illustrate your points
3. Do not make assumptions about the project's specific implementation
4. Focus on widely accepted industry standards
5. If the context shows different practices, acknowledge this objectively

Best Practices Guidance:""",
                variables=["project_name", "context", "question"],
                description="Provide best practices guidance",
                query_type=QueryType.GENERAL
            ),
            
            "troubleshooting": PromptTemplate(
                template="""Help troubleshoot the following code issue in project '{project_name}':

Issue: {question}

Relevant Code Context:
{context}

Instructions:
1. Analyze the code context for potential issues
2. Suggest specific troubleshooting steps
3. Focus on common problems in the language/framework being used
4. Do not invent issues that don't exist in the code
5. Provide actionable recommendations

Troubleshooting Analysis:""",
                variables=["project_name", "context", "question"],
                description="Help troubleshoot code issues",
                query_type=QueryType.GENERAL
            )
        }
    
    def _get_system_prompt(self) -> str:
        """Get the system prompt for the chat model"""
        return """You are CodeGraphRAG, an AI assistant specialized in code analysis and knowledge graph reasoning.

Your capabilities:
1. Analyze code structure and relationships using semantic search
2. Query graph databases to understand code dependencies and patterns
3. Provide accurate, factual information based on actual code
4. Explain complex code concepts clearly
5. Help with code troubleshooting and best practices

Your guidelines:
1. ALWAYS base your answers on the provided context/query results
2. NEVER make up or hallucinate code, functions, or relationships
3. If information is insufficient, say so clearly
4. Be specific and provide concrete examples from the code
5. Acknowledge the limitations of your knowledge
6. Focus on accuracy over completeness

You have access to:
- Code chunks with embeddings for semantic search
- Graph database with code relationships (functions, classes, imports, etc.)
- Project-specific context and filtering

Remember: Your strength is in analyzing actual code, not generating hypothetical solutions."""
    
    def get_template(self, template_name: str) -> Optional[PromptTemplate]:
        """Get a specific template by name"""
        return self.templates.get(template_name)
    
    def select_best_template(self, question: str, context_available: bool, results_available: bool) -> str:
        """Select the best template based on available data and question type"""
        question_lower = question.lower()
        
        # Determine question type
        if any(word in question_lower for word in ['explain', 'how does', 'what is', 'describe']):
            if context_available and results_available:
                return "comprehensive_analysis"
            elif context_available:
                return "code_explanation"
            elif results_available:
                return "graph_query"
            else:
                return "code_best_practices"
        
        elif any(word in question_lower for word in ['find', 'search', 'show me', 'where']):
            if context_available and results_available:
                return "comprehensive_analysis"
            elif context_available:
                return "functionality_search"
            elif results_available:
                return "graph_query"
            else:
                return "code_explanation"
        
        elif any(word in question_lower for word in ['relationship', 'depend', 'inherit', 'call', 'import']):
            if results_available:
                return "relationship_analysis"
            elif context_available:
                return "code_explanation"
            else:
                return "graph_query"
        
        elif any(word in question_lower for word in ['error', 'bug', 'issue', 'problem', 'troubleshoot']):
            if context_available:
                return "troubleshooting"
            else:
                return "code_best_practices"
        
        elif any(word in question_lower for word in ['best practice', 'pattern', 'approach', 'recommend']):
            return "code_best_practices"
        
        else:
            # Default fallback
            if context_available and results_available:
                return "comprehensive_analysis"
            elif context_available:
                return "code_explanation"
            elif results_available:
                return "graph_query"
            else:
                return "code_best_practices"
    
    def format_prompt(self, template_name: str, variables: Dict[str, Any]) -> str:
        """Format a prompt template with variables"""
        template = self.templates.get(template_name)
        if not template:
            raise ValueError(f"Template '{template_name}' not found")
        
        # Validate all required variables are provided
        missing_vars = [var for var in template.variables if var not in variables]
        if missing_vars:
            raise ValueError(f"Missing required variables: {missing_vars}")
        
        # Format the template
        try:
            formatted_prompt = template.template.format(**variables)
            return formatted_prompt
        except KeyError as e:
            raise ValueError(f"Missing variable in template: {e}")
    
    def create_rag_prompt(self, question: str, search_results: List[SearchResult], context: ChatContext) -> str:
        """Create a RAG-based prompt"""
        # Format search results as context
        context_text = self._format_search_results(search_results)
        
        # Select appropriate template
        template_name = self.select_best_template(question, True, False)
        
        # Format the prompt
        variables = {
            "project_name": context.project_name or "Unknown",
            "context": context_text,
            "question": question
        }
        
        return self.format_prompt(template_name, variables)
    
    def create_cypher_prompt(self, question: str, query_results: List[Dict[str, Any]], 
                           cypher_query: CypherQuery, context: ChatContext) -> str:
        """Create a Cypher-based prompt"""
        # Format query results
        results_text = self._format_query_results(query_results)
        
        # Select appropriate template
        template_name = self.select_best_template(question, False, True)
        
        # Format the prompt
        variables = {
            "project_name": context.project_name or "Unknown",
            "results": results_text,
            "question": question,
            "query_description": cypher_query.description
        }
        
        return self.format_prompt(template_name, variables)
    
    def create_hybrid_prompt(self, question: str, search_results: List[SearchResult], 
                           query_results: List[Dict[str, Any]], cypher_query: CypherQuery, 
                           context: ChatContext) -> str:
        """Create a hybrid prompt combining RAG and Cypher"""
        # Format both types of results
        context_text = self._format_search_results(search_results)
        results_text = self._format_query_results(query_results)
        
        # Format the prompt
        variables = {
            "project_name": context.project_name or "Unknown",
            "context": context_text,
            "results": results_text,
            "question": question
        }
        
        return self.format_prompt("comprehensive_analysis", variables)
    
    def _format_search_results(self, results: List[SearchResult]) -> str:
        """Format search results for prompts"""
        if not results:
            return "No relevant code chunks found."
        
        formatted_chunks = []
        for i, result in enumerate(results, 1):
            chunk_info = f"""
Chunk {i}:
- File: {result.file_path}
- Type: {result.chunk_type}
- Name: {result.chunk_name}
- Lines: {result.start_line}-{result.end_line}
- Language: {result.language}
- Similarity: {result.similarity:.3f}
- Code:
{result.text}
"""
            formatted_chunks.append(chunk_info)
        
        return "\n".join(formatted_chunks)
    
    def _format_query_results(self, results: List[Dict[str, Any]]) -> str:
        """Format query results for prompts"""
        if not results:
            return "No results found in graph database."
        
        # Handle error results
        if len(results) == 1 and 'error' in results[0]:
            return f"Query error: {results[0]['error']}"
        
        formatted_results = []
        for i, result in enumerate(results, 1):
            result_text = f"Result {i}:\n"
            for key, value in result.items():
                if key != 'error':
                    result_text += f"- {key}: {value}\n"
            formatted_results.append(result_text)
        
        return "\n".join(formatted_results)
    
    def get_template_info(self) -> Dict[str, Any]:
        """Get information about all available templates"""
        info = {
            "system_prompt": self.system_prompt,
            "templates": {}
        }
        
        for name, template in self.templates.items():
            info["templates"][name] = {
                "description": template.description,
                "query_type": template.query_type.value,
                "variables": template.variables
            }
        
        return info

class ChatProcessor:
    """Processes chat requests using RAG and Cypher queries"""
    
    def __init__(self):
        self.template_manager = PromptTemplateManager()
        self.similarity_service = get_similarity_service()
        self.cypher_translator = get_cypher_translator()
        
        # Initialize OpenAI client (will be None if not available)
        self.openai_client = None
        self._initialize_openai()
    
    def _initialize_openai(self):
        """Initialize OpenAI client"""
        try:
            import openai
            # Try to get API key from environment
            api_key = None
            if hasattr(openai, 'api_key'):
                api_key = openai.api_key
            
            if not api_key:
                import os
                api_key = os.getenv('OPENAI_API_KEY')
            
            if api_key:
                self.openai_client = openai.OpenAI(api_key=api_key)
                logger.info("OpenAI client initialized successfully")
            else:
                logger.warning("No OpenAI API key found - chat functionality will be limited")
        except ImportError:
            logger.warning("OpenAI not installed - chat functionality will be limited")
        except Exception as e:
            logger.warning(f"Failed to initialize OpenAI client: {e}")
    
    def process_question(self, question: str, context: ChatContext, 
                        query_strategy: str = "auto") -> Dict[str, Any]:
        """
        Process a user question using the appropriate strategy
        
        Args:
            question: The user's question
            context: Chat context with project info
            query_strategy: "rag", "cypher", "hybrid", or "auto"
        
        Returns:
            Dictionary with response and metadata
        """
        try:
            # Determine query strategy
            if query_strategy == "auto":
                query_strategy = self._determine_query_strategy(question)
            
            # Execute the chosen strategy
            if query_strategy == "rag":
                return self._process_rag_query(question, context)
            elif query_strategy == "cypher":
                return self._process_cypher_query(question, context)
            elif query_strategy == "hybrid":
                return self._process_hybrid_query(question, context)
            else:
                return self._process_general_query(question, context)
                
        except Exception as e:
            logger.error(f"Error processing question: {e}")
            return {
                "response": f"I'm sorry, I encountered an error while processing your question: {str(e)}",
                "query_strategy": "error",
                "confidence": 0.0,
                "sources": []
            }
    
    def _determine_query_strategy(self, question: str) -> str:
        """Determine the best query strategy based on the question"""
        question_lower = question.lower()
        
        # Questions about relationships, dependencies, or structure -> Cypher
        if any(word in question_lower for word in [
            'relationship', 'depend', 'inherit', 'call', 'import', 'extend', 'use',
            'graph', 'structure', 'architecture', 'who calls', 'what uses'
        ]):
            return "cypher"
        
        # Questions about specific code implementation -> RAG
        elif any(word in question_lower for word in [
            'explain', 'how does', 'what is', 'describe', 'show code', 'implementation',
            'function', 'method', 'class', 'variable'
        ]):
            return "rag"
        
        # Complex analysis questions -> Hybrid
        elif any(word in question_lower for word in [
            'analyze', 'comprehensive', 'overview', 'summary', 'architecture',
            'design pattern', 'code review'
        ]):
            return "hybrid"
        
        # Default to RAG for most questions
        else:
            return "rag"
    
    def _process_rag_query(self, question: str, context: ChatContext) -> Dict[str, Any]:
        """Process a RAG-based query"""
        # Perform similarity search
        search_results = self.similarity_service.search_similar_code(
            query=question,
            n_results=5,
            project_name=context.project_name,
            language=context.language_filter
        )
        
        # Create prompt
        prompt = self.template_manager.create_rag_prompt(question, search_results, context)
        
        # Generate response
        response = self._generate_response(prompt)
        
        return {
            "response": response,
            "query_strategy": "rag",
            "confidence": self._calculate_confidence(search_results),
            "sources": [
                {
                    "file_path": result.file_path,
                    "chunk_name": result.chunk_name,
                    "similarity": result.similarity,
                    "type": "code_chunk"
                }
                for result in search_results
            ]
        }
    
    def _process_cypher_query(self, question: str, context: ChatContext) -> Dict[str, Any]:
        """Process a Cypher-based query"""
        # Translate question to Cypher
        cypher_query = self.cypher_translator.translate_query(question)
        
        # Execute query
        query_results = self.cypher_translator.execute_query(cypher_query)
        
        # Create prompt
        prompt = self.template_manager.create_cypher_prompt(question, query_results, cypher_query, context)
        
        # Generate response
        response = self._generate_response(prompt)
        
        return {
            "response": response,
            "query_strategy": "cypher",
            "confidence": self._calculate_cypher_confidence(query_results),
            "sources": [
                {
                    "query": cypher_query.query,
                    "description": cypher_query.description,
                    "type": "graph_query"
                }
            ],
            "query_results": query_results
        }
    
    def _process_hybrid_query(self, question: str, context: ChatContext) -> Dict[str, Any]:
        """Process a hybrid query using both RAG and Cypher"""
        # Perform both searches
        search_results = self.similarity_service.search_similar_code(
            query=question,
            n_results=3,
            project_name=context.project_name,
            language=context.language_filter
        )
        
        cypher_query = self.cypher_translator.translate_query(question)
        query_results = self.cypher_translator.execute_query(cypher_query)
        
        # Create hybrid prompt
        prompt = self.template_manager.create_hybrid_prompt(
            question, search_results, query_results, cypher_query, context
        )
        
        # Generate response
        response = self._generate_response(prompt)
        
        return {
            "response": response,
            "query_strategy": "hybrid",
            "confidence": max(
                self._calculate_confidence(search_results),
                self._calculate_cypher_confidence(query_results)
            ),
            "sources": [
                {
                    "file_path": result.file_path,
                    "chunk_name": result.chunk_name,
                    "similarity": result.similarity,
                    "type": "code_chunk"
                }
                for result in search_results
            ] + [
                {
                    "query": cypher_query.query,
                    "description": cypher_query.description,
                    "type": "graph_query"
                }
            ],
            "query_results": query_results
        }
    
    def _process_general_query(self, question: str, context: ChatContext) -> Dict[str, Any]:
        """Process a general knowledge query"""
        # Try to get some context with similarity search
        search_results = self.similarity_service.search_similar_code(
            query=question,
            n_results=3,
            project_name=context.project_name,
            language=context.language_filter
        )
        
        # Create general prompt
        template_name = self.template_manager.select_best_template(
            question, len(search_results) > 0, False
        )
        
        context_text = self.template_manager._format_search_results(search_results)
        prompt = self.template_manager.format_prompt(template_name, {
            "project_name": context.project_name or "Unknown",
            "context": context_text,
            "question": question
        })
        
        # Generate response
        response = self._generate_response(prompt)
        
        return {
            "response": response,
            "query_strategy": "general",
            "confidence": 0.5,  # Medium confidence for general queries
            "sources": [
                {
                    "file_path": result.file_path,
                    "chunk_name": result.chunk_name,
                    "similarity": result.similarity,
                    "type": "code_chunk"
                }
                for result in search_results
            ]
        }
    
    def _generate_response(self, prompt: str) -> str:
        """Generate a response using the OpenAI API or fallback"""
        if self.openai_client is None:
            # Fallback response when OpenAI is not available
            return "I apologize, but I'm currently unable to generate responses using the AI model. This could be due to missing API credentials. Please check your OpenAI API key configuration."
        
        try:
            response = self.openai_client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": self.template_manager.system_prompt},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=1000,
                temperature=0.3,  # Lower temperature for more factual responses
                top_p=0.9
            )
            
            return response.choices[0].message.content.strip()
            
        except Exception as e:
            logger.error(f"Error generating response: {e}")
            return f"I apologize, but I encountered an error while generating a response: {str(e)}"
    
    def _calculate_confidence(self, search_results: List[SearchResult]) -> float:
        """Calculate confidence score based on search results"""
        if not search_results:
            return 0.0
        
        # Use the highest similarity score as confidence
        max_similarity = max(result.similarity for result in search_results)
        
        # Scale to 0-1 range
        return min(max_similarity, 1.0)
    
    def _calculate_cypher_confidence(self, query_results: List[Dict[str, Any]]) -> float:
        """Calculate confidence score based on Cypher query results"""
        if not query_results:
            return 0.0
        
        # Check if results contain errors
        if len(query_results) == 1 and 'error' in query_results[0]:
            return 0.0
        
        # Higher confidence for more results (up to a point)
        result_count = len(query_results)
        if result_count >= 10:
            return 0.9
        elif result_count >= 5:
            return 0.7
        elif result_count >= 1:
            return 0.5
        else:
            return 0.0

# Global instances
template_manager = PromptTemplateManager()
chat_processor = ChatProcessor()

def get_template_manager():
    """Get the global template manager instance"""
    return template_manager

def get_chat_processor():
    """Get the global chat processor instance"""
    return chat_processor

# Test function
def test_prompt_templates():
    """Test the prompt template system"""
    print("=== Prompt Template Test ===")
    
    try:
        manager = get_template_manager()
        
        # Test template selection
        test_questions = [
            "explain the UserController class",
            "find functions that validate user input",
            "show me the call graph for UserController",
            "what classes inherit from BaseController",
            "how do I fix a database connection error",
            "what are the best practices for error handling"
        ]
        
        print("Testing template selection:")
        for question in test_questions:
            template_name = manager.select_best_template(question, True, True)
            print(f"Question: '{question}'")
            print(f"Selected template: {template_name}")
            print("-" * 40)
        
        # Test template formatting
        print("\nTesting template formatting:")
        template = manager.get_template("code_explanation")
        if template:
            variables = {
                "project_name": "TestProject",
                "context": "Sample code context",
                "question": "How does this work?"
            }
            formatted = manager.format_prompt("code_explanation", variables)
            print(f"Formatted prompt length: {len(formatted)} characters")
            print("Template variables:", template.variables)
        
        # Test chat processor (without OpenAI)
        print("\nTesting chat processor:")
        processor = get_chat_processor()
        context = ChatContext(project_name="TestProject")
        
        # Test RAG query
        result = processor._process_rag_query("explain functions", context)
        print(f"RAG query result: {result['query_strategy']}, confidence: {result['confidence']}")
        
        # Test Cypher query
        result = processor._process_cypher_query("find functions", context)
        print(f"Cypher query result: {result['query_strategy']}, confidence: {result['confidence']}")
        
        print("\n✅ Prompt template test completed successfully!")
        return True
        
    except Exception as e:
        print(f"❌ Prompt template test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    test_prompt_templates()