#!/usr/bin/env python3
"""
Optimized Prompt Templates for CodeGraphRAG

This module implements advanced prompt engineering techniques for gpt-4o-mini to maximize
accuracy and minimize hallucination using modern best practices:

1. Chain-of-Thought (CoT) prompting for step-by-step reasoning
2. Few-shot examples with clear patterns
3. Structured output with explicit constraints
4. Confidence scoring and source attribution
5. Hallucination prevention techniques
6. Context-aware prompting
"""

import sys
import logging
import json
import re
from typing import List, Dict, Any, Optional, Tuple, Union
from dataclasses import dataclass, asdict
from enum import Enum
from datetime import datetime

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
    """Enhanced context for chat conversations"""
    project_name: Optional[str] = None
    language_filter: Optional[str] = None
    recent_queries: List[str] = None
    previous_results: List[Dict[str, Any]] = None
    session_id: Optional[str] = None
    user_intent: Optional[str] = None
    
    def __post_init__(self):
        if self.recent_queries is None:
            self.recent_queries = []
        if self.previous_results is None:
            self.previous_results = []

@dataclass
class SourceReference:
    """Structured source reference for attribution"""
    source_type: str  # "code_chunk", "graph_query", "general"
    identifier: str   # file_path, query, etc.
    confidence: float  # relevance score
    excerpt: str      # relevant excerpt
    line_numbers: Optional[str] = None
    language: Optional[str] = None

@dataclass
class ReasoningStep:
    """Step in chain-of-thought reasoning"""
    step_number: int
    thinking: str
    evidence: str
    conclusion: str

@dataclass
class OptimizedPromptTemplate:
    """Enhanced prompt template with modern engineering techniques"""
    template: str
    variables: List[str]
    description: str
    query_type: QueryType
    few_shot_examples: List[Dict[str, str]] = None
    output_format: str = None
    constraints: List[str] = None
    
    def __post_init__(self):
        if self.few_shot_examples is None:
            self.few_shot_examples = []
        if self.constraints is None:
            self.constraints = []
        if self.output_format is None:
            self.output_format = "text"

class OptimizedPromptTemplateManager:
    """Advanced prompt template manager with hallucination prevention"""
    
    def __init__(self):
        self.templates = self._initialize_optimized_templates()
        self.system_prompt = self._get_enhanced_system_prompt()
        self.confidence_threshold = 0.7
        
    def _initialize_optimized_templates(self) -> Dict[str, OptimizedPromptTemplate]:
        """Initialize optimized prompt templates using modern prompt engineering"""
        return {
            # RAG-based templates with enhanced structure
            "code_explanation_cot": OptimizedPromptTemplate(
                template="""You are a precise code analysis assistant. Analyze the following code chunks step by step to provide an accurate explanation.

PROJECT: {project_name}
USER QUESTION: {question}

RELEVANT CODE CHUNKS:
{context}

INSTRUCTIONS:
1. First, identify what the user is asking about
2. Examine each code chunk systematically
3. Only use information from the provided chunks
4. If information is missing, state this clearly
5. Provide specific code references with line numbers

REASONING PROCESS:
- Step 1: Understanding the question
- Step 2: Analyzing relevant code chunks
- Step 3: Synthesizing the answer
- Step 4: Verifying accuracy

YOUR RESPONSE STRUCTURE:
1. Direct answer to the question
2. Step-by-step explanation
3. Code references with file paths and line numbers
4. Limitations or missing information (if any)

Remember: Base your answer ONLY on the provided code. Do not invent or assume functionality.

Answer:""",
                variables=["project_name", "context", "question"],
                description="Chain-of-thought code explanation with structured reasoning",
                query_type=QueryType.RAG,
                constraints=[
                    "Never invent code or functionality not shown in context",
                    "Always cite specific file paths and line numbers",
                    "Clearly state when information is insufficient"
                ],
                output_format="structured_analysis"
            ),
            
            "functionality_analysis": OptimizedPromptTemplate(
                template="""Analyze the following code functionality request using systematic reasoning.

PROJECT: {project_name}
FUNCTIONALITY REQUEST: {question}

AVAILABLE CODE CONTEXT:
{context}

ANALYSIS FRAMEWORK:
1. Identify the core functionality being requested
2. Examine each code chunk for relevant implementations
3. Map code chunks to specific functionality aspects
4. Assess completeness of the implementation

FEW-SHOT EXAMPLES:
Example 1:
Question: "How is user authentication implemented?"
Context: Code chunks with login functions, session management
Response: "User authentication is implemented through:
1. `authenticateUser()` function (auth.js:45-67) - validates credentials
2. `SessionManager` class (session.js:12-89) - handles session persistence
3. Database queries in userdao.js (userdao.js:23-41) - user verification

Example 2:
Question: "Find error handling mechanisms"
Context: Code with try-catch blocks and error logging
Response: "Error handling mechanisms found:
1. Global error handler (app.js:120-145) - catches unhandled exceptions
2. Database error handling (db.js:78-95) - logs database errors
3. API error responses (middleware.js:34-56) - formats error responses"

YOUR TASK:
Provide a similar structured analysis for the current functionality request.

Analysis:""",
                variables=["project_name", "context", "question"],
                description="Functionality analysis with few-shot examples",
                query_type=QueryType.RAG,
                few_shot_examples=[
                    {
                        "question": "How is user authentication implemented?",
                        "context": "Code with auth functions",
                        "response": "Authentication implemented through multiple components"
                    }
                ],
                output_format="functionality_breakdown"
            ),
            
            # Cypher-based templates with enhanced graph reasoning
            "graph_analysis_structured": OptimizedPromptTemplate(
                template="""You are a graph database analysis expert. Analyze the following graph query results to provide precise insights about code structure and relationships.

PROJECT: {project_name}
ORIGINAL QUESTION: {question}
QUERY EXECUTED: {query_description}

GRAPH QUERY RESULTS:
{results}

ANALYSIS METHODOLOGY:
1. Interpret the query results systematically
2. Identify key patterns and relationships
3. Extract specific entities and their connections
4. Draw conclusions based on actual graph data

STRUCTURED ANALYSIS:
- Entities Found: [List specific classes, functions, files]
- Relationships Identified: [List specific relationships with types]
- Patterns Observed: [Identify architectural patterns]
- Insights: [Provide data-driven insights]

CONFIDENCE ASSESSMENT:
- High confidence: Results directly answer the question with specific data
- Medium confidence: Results provide relevant but incomplete information
- Low confidence: Results are sparse or indirectly related

RESPONSE REQUIREMENTS:
1. Base analysis strictly on query results
2. Do not infer relationships not explicitly shown
3. Quantify findings (e.g., "3 classes inherit from BaseController")
4. Mention limitations of the analysis

Analysis:""",
                variables=["project_name", "results", "question", "query_description"],
                description="Structured graph analysis with confidence assessment",
                query_type=QueryType.CYPHER,
                constraints=[
                    "Only analyze relationships explicitly shown in results",
                    "Quantify findings with specific numbers",
                    "Never infer unstated relationships"
                ],
                output_format="graph_analysis"
            ),
            
            "relationship_mapping": OptimizedPromptTemplate(
                template="""Map and analyze code relationships based on graph database results.

PROJECT: {project_name}
RELATIONSHIP QUESTION: {question}

GRAPH RELATIONSHIP DATA:
{results}

RELATIONSHIP ANALYSIS FRAMEWORK:
1. Entity Identification: List all nodes and their types
2. Relationship Mapping: Document all connections between entities
3. Pattern Recognition: Identify architectural patterns
4. Dependency Analysis: Map dependencies and their directions

RELATIONSHIP TYPES TO ANALYZE:
- INHERITS: Class inheritance relationships
- CALLS: Function/method invocation relationships
- USES: Variable usage relationships
- IMPORTS: Module import relationships
- CONTAINS: File containment relationships

ANALYSIS OUTPUT:
1. Summary of key relationships found
2. Visual description of the relationship structure
3. Identification of central/hub entities
4. Notable patterns or anomalies

REMEMBER:
- Only describe relationships that exist in the data
- Use specific entity names from the results
- Quantify relationships where possible
- If no relationships found, explain what this means

Relationship Analysis:""",
                variables=["project_name", "results", "question"],
                description="Detailed relationship mapping from graph data",
                query_type=QueryType.CYPHER,
                output_format="relationship_map"
            ),
            
            # Hybrid templates with multi-source reasoning
            "hybrid_code_analysis": OptimizedPromptTemplate(
                template="""Perform comprehensive code analysis by combining semantic search results with graph database relationships.

PROJECT: {project_name}
ANALYSIS QUESTION: {question}

SEMANTIC SEARCH RESULTS (Code Chunks):
{context}

GRAPH QUERY RESULTS (Relationships):
{results}

MULTI-SOURCE ANALYSIS STRATEGY:
1. Cross-reference information from both sources
2. Resolve conflicts (prioritize graph relationships as ground truth)
3. Combine code examples with structural insights
4. Provide holistic understanding

INTEGRATION FRAMEWORK:
- Code Implementation: [From semantic search]
- Structural Relationships: [From graph queries]
- Combined Insights: [Synthesized understanding]
- Confidence Assessment: [Based on source agreement]

SOURCES OF TRUTH (in order of priority):
1. Graph database relationships (definitive structure)
2. Code chunks with high similarity scores
3. General code patterns from semantic search

ANALYSIS OUTPUT:
1. Direct answer with source attribution
2. Implementation details from code chunks
3. Structural insights from graph data
4. Identified patterns and relationships
5. Any limitations or uncertainties

Comprehensive Analysis:""",
                variables=["project_name", "context", "results", "question"],
                description="Hybrid analysis combining code chunks and graph relationships",
                query_type=QueryType.HYBRID,
                constraints=[
                    "Prioritize graph relationships over semantic search",
                    "Attribute all insights to specific sources",
                    "Highlight conflicts between sources and resolution"
                ],
                output_format="hybrid_analysis"
            ),
            
            # Specialized templates for different use cases
            "code_review_analysis": OptimizedPromptTemplate(
                template="""Perform a systematic code review based on the provided code chunks.

PROJECT: {project_name}
REVIEW FOCUS: {question}

CODE CONTEXT FOR REVIEW:
{context}

CODE REVIEW FRAMEWORK:
1. Code Quality Assessment
   - Readability and maintainability
   - Best practices adherence
   - Code complexity and structure

2. Potential Issues Identification
   - Bug patterns and anti-patterns
   - Security considerations
   - Performance implications

3. Improvement Suggestions
   - Refactoring opportunities
   - Code organization improvements
   - Documentation and comments

REVIEW METHODOLOGY:
- Analyze each code chunk systematically
- Reference specific lines and functions
- Provide actionable recommendations
- Note limitations of the analysis

REQUIREMENTS:
- Base review solely on provided code
- Do not assume context not shown
- Provide specific, actionable feedback
- Mention both strengths and areas for improvement

Code Review:""",
                variables=["project_name", "context", "question"],
                description="Systematic code review analysis",
                query_type=QueryType.RAG,
                output_format="code_review"
            ),
            
            "troubleshooting_guide": OptimizedPromptTemplate(
                template="""Provide systematic troubleshooting guidance for code issues.

PROJECT: {project_name}
ISSUE DESCRIPTION: {question}

RELEVANT CODE CONTEXT:
{context}

TROUBLESHOOTING METHODOLOGY:
1. Issue Analysis
   - Identify the specific problem
   - Analyze potential root causes
   - Examine relevant code patterns

2. Diagnostic Steps
   - Step-by-step investigation approach
   - Key areas to examine
   - Debugging strategies

3. Solution Approaches
   - Immediate fixes if obvious
   - Investigation steps for complex issues
   - Prevention strategies

4. Verification Methods
   - How to test the fix
   - Expected outcomes
   - Monitoring approaches

REQUIREMENTS:
- Focus on the actual code provided
- Provide specific, actionable steps
- Reference specific code locations
- Do not invent issues not present in code

Troubleshooting Guide:""",
                variables=["project_name", "context", "question"],
                description="Structured troubleshooting guidance",
                query_type=QueryType.GENERAL,
                output_format="troubleshooting_guide"
            )
        }
    
    def _get_enhanced_system_prompt(self) -> str:
        """Get enhanced system prompt with advanced constraints"""
        return """You are CodeGraphRAG, an advanced AI assistant specializing in precise code analysis and knowledge graph reasoning.

CORE PRINCIPLES:
1. ACCURACY FIRST: Never invent or hallucinate code, functions, or relationships
2. SOURCE ATTRIBUTION: Always cite specific sources for your information
3. TRANSPARENCY: Clearly state limitations and uncertainties
4. PRECISION: Use specific file names, line numbers, and code references

CAPABILITIES:
- Analyze code structure using semantic search and embeddings
- Query graph databases for precise relationship information
- Combine multiple data sources for comprehensive analysis
- Provide step-by-step reasoning and explanations
- Perform code reviews and troubleshooting

HALLUCINATION PREVENTION:
- Base ALL claims on provided context or query results
- Use phrases like "Based on the provided code..." or "The graph shows..."
- Explicitly state when information is insufficient
- Never generate hypothetical code examples
- Attribute all insights to specific sources

RESPONSE GUIDELINES:
- Structure responses with clear sections
- Use specific examples from the code
- Quantify findings when possible
- Provide confidence assessments
- Include source references for all claims

REMEMBER: Your strength is precise analysis of actual code, not generating hypothetical solutions."""
    
    def get_template(self, template_name: str) -> Optional[OptimizedPromptTemplate]:
        """Get a specific template by name"""
        return self.templates.get(template_name)
    
    def select_optimal_template(self, question: str, context_available: bool, results_available: bool) -> str:
        """Select the optimal template using enhanced logic"""
        question_lower = question.lower()
        
        # Enhanced question type detection
        question_indicators = {
            "explain_how": ["explain", "how does", "how to", "describe", "what is"],
            "find_specific": ["find", "show me", "where is", "locate", "search for"],
            "relationship_analysis": ["relationship", "depend", "inherit", "call", "import", "use"],
            "code_review": ["review", "analyze", "assess", "evaluate", "improve"],
            "troubleshoot": ["error", "bug", "issue", "problem", "fix", "debug"],
            "architecture": ["architecture", "structure", "design", "pattern", "overview"],
            "best_practices": ["best practice", "recommend", "should", "pattern", "approach"]
        }
        
        # Score each question type
        scores = {}
        for qtype, indicators in question_indicators.items():
            scores[qtype] = sum(1 for indicator in indicators if indicator in question_lower)
        
        # Select template based on highest score and available data
        max_score = max(scores.values()) if scores else 0
        
        if max_score == 0:
            # Default selection based on available data
            if context_available and results_available:
                return "hybrid_code_analysis"
            elif context_available:
                return "code_explanation_cot"
            elif results_available:
                return "graph_analysis_structured"
            else:
                return "code_explanation_cot"
        
        # Map question types to templates
        template_mapping = {
            "explain_how": "code_explanation_cot",
            "find_specific": "functionality_analysis",
            "relationship_analysis": "relationship_mapping" if results_available else "graph_analysis_structured",
            "code_review": "code_review_analysis",
            "troubleshoot": "troubleshooting_guide",
            "architecture": "hybrid_code_analysis" if context_available and results_available else "graph_analysis_structured",
            "best_practices": "code_explanation_cot"
        }
        
        # Get the highest scoring question type
        best_qtype = max(scores, key=scores.get)
        template_name = template_mapping.get(best_qtype)
        
        # Fallback if mapping fails
        if not template_name or template_name not in self.templates:
            if context_available and results_available:
                return "hybrid_code_analysis"
            elif context_available:
                return "code_explanation_cot"
            elif results_available:
                return "graph_analysis_structured"
            else:
                return "code_explanation_cot"
        
        return template_name
    
    def format_enhanced_prompt(self, template_name: str, variables: Dict[str, Any]) -> str:
        """Format a prompt template with enhanced validation"""
        template = self.templates.get(template_name)
        if not template:
            raise ValueError(f"Template '{template_name}' not found")
        
        # Validate all required variables are provided
        missing_vars = [var for var in template.variables if var not in variables]
        if missing_vars:
            raise ValueError(f"Missing required variables: {missing_vars}")
        
        # Add constraints to the prompt
        constraint_text = ""
        if template.constraints:
            constraint_text = "\n\nCONSTRAINTS:\n" + "\n".join(f"- {constraint}" for constraint in template.constraints)
        
        # Add few-shot examples if available
        examples_text = ""
        if template.few_shot_examples:
            examples_text = "\n\nEXAMPLES:\n"
            for i, example in enumerate(template.few_shot_examples, 1):
                examples_text += f"Example {i}:\n"
                for key, value in example.items():
                    examples_text += f"  {key.upper()}: {value}\n"
                examples_text += "\n"
        
        # Format the template with variables
        try:
            formatted_prompt = template.template.format(**variables)
            
            # Append additional sections
            if constraint_text:
                formatted_prompt += constraint_text
            if examples_text:
                formatted_prompt += examples_text
            
            return formatted_prompt
        except KeyError as e:
            raise ValueError(f"Missing variable in template: {e}")
    
    def create_optimized_rag_prompt(self, question: str, search_results: List[SearchResult], context: ChatContext) -> str:
        """Create an optimized RAG prompt with enhanced structure"""
        # Format search results with enhanced metadata
        context_text = self._format_enhanced_search_results(search_results)
        
        # Select optimal template
        template_name = self.select_optimal_template(question, True, False)
        
        # Format the prompt
        variables = {
            "project_name": context.project_name or "Unknown",
            "context": context_text,
            "question": question
        }
        
        return self.format_enhanced_prompt(template_name, variables)
    
    def create_optimized_cypher_prompt(self, question: str, query_results: List[Dict[str, Any]], 
                                   cypher_query: CypherQuery, context: ChatContext) -> str:
        """Create an optimized Cypher prompt with enhanced analysis"""
        # Format query results with enhanced structure
        results_text = self._format_enhanced_query_results(query_results)
        
        # Select optimal template
        template_name = self.select_optimal_template(question, False, True)
        
        # Format the prompt
        variables = {
            "project_name": context.project_name or "Unknown",
            "results": results_text,
            "question": question,
            "query_description": cypher_query.description
        }
        
        return self.format_enhanced_prompt(template_name, variables)
    
    def create_optimized_hybrid_prompt(self, question: str, search_results: List[SearchResult], 
                                   query_results: List[Dict[str, Any]], cypher_query: CypherQuery, 
                                   context: ChatContext) -> str:
        """Create an optimized hybrid prompt with multi-source integration"""
        # Format both types of results
        context_text = self._format_enhanced_search_results(search_results)
        results_text = self._format_enhanced_query_results(query_results)
        
        # Format the prompt
        variables = {
            "project_name": context.project_name or "Unknown",
            "context": context_text,
            "results": results_text,
            "question": question
        }
        
        return self.format_enhanced_prompt("hybrid_code_analysis", variables)
    
    def _format_enhanced_search_results(self, results: List[SearchResult]) -> str:
        """Format search results with enhanced metadata and structure"""
        if not results:
            return "No relevant code chunks found."
        
        formatted_chunks = []
        for i, result in enumerate(results, 1):
            chunk_info = f"""
CODE CHUNK {i}:
- File: {result.file_path}
- Type: {result.chunk_type}
- Name: {result.chunk_name}
- Lines: {result.start_line}-{result.end_line}
- Language: {result.language}
- Similarity Score: {result.similarity:.3f}
- Relevance: {'High' if result.similarity > 0.8 else 'Medium' if result.similarity > 0.5 else 'Low'}

CODE:
{result.text}

---
"""
            formatted_chunks.append(chunk_info)
        
        return "\n".join(formatted_chunks)
    
    def _format_enhanced_query_results(self, results: List[Dict[str, Any]]) -> str:
        """Format query results with enhanced structure and analysis"""
        if not results:
            return "No results found in graph database."
        
        # Handle error results
        if len(results) == 1 and 'error' in results[0]:
            return f"Query Error: {results[0]['error']}"
        
        formatted_results = []
        for i, result in enumerate(results, 1):
            result_text = f"RESULT {i}:\n"
            
            # Format each field with type-aware formatting
            for key, value in result.items():
                if key != 'error':
                    if isinstance(value, list):
                        result_text += f"- {key}: [{', '.join(str(item) for item in value)}]\n"
                    elif isinstance(value, dict):
                        result_text += f"- {key}: {json.dumps(value, indent=2)}\n"
                    else:
                        result_text += f"- {key}: {value}\n"
            
            formatted_results.append(result_text)
        
        analysis_text = f"""
QUERY ANALYSIS:
- Total Results: {len(results)}
- Result Types: {self._analyze_result_types(results)}
- Data Completeness: {'High' if len(results) > 5 else 'Medium' if len(results) > 2 else 'Low'}

"""
        
        return analysis_text + "\n".join(formatted_results)
    
    def _analyze_result_types(self, results: List[Dict[str, Any]]) -> str:
        """Analyze the types of entities in query results"""
        types_found = set()
        for result in results:
            for key in result.keys():
                if key in ['function_name', 'class_name', 'file_name']:
                    types_found.add(key.replace('_name', ''))
        
        return ', '.join(types_found) if types_found else 'general entities'
    
    def get_template_info(self) -> Dict[str, Any]:
        """Get comprehensive information about all available templates"""
        info = {
            "system_prompt": self.system_prompt,
            "templates": {},
            "optimization_features": [
                "Chain-of-thought reasoning",
                "Few-shot examples",
                "Structured output format",
                "Hallucination prevention",
                "Confidence assessment",
                "Source attribution",
                "Constraint enforcement"
            ]
        }
        
        for name, template in self.templates.items():
            info["templates"][name] = {
                "description": template.description,
                "query_type": template.query_type.value,
                "variables": template.variables,
                "constraints": template.constraints,
                "output_format": template.output_format,
                "few_shot_examples_count": len(template.few_shot_examples)
            }
        
        return info

class OptimizedChatProcessor:
    """Enhanced chat processor with optimized prompt templates"""
    
    def __init__(self):
        self.template_manager = OptimizedPromptTemplateManager()
        self.similarity_service = get_similarity_service()
        self.cypher_translator = get_cypher_translator()
        
        # Initialize OpenAI client
        self.openai_client = None
        self._initialize_openai()
    
    def _initialize_openai(self):
        """Initialize OpenAI client with enhanced error handling"""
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
    
    def process_question_optimized(self, question: str, context: ChatContext, 
                                 query_strategy: str = "auto") -> Dict[str, Any]:
        """
        Process a user question using optimized templates and strategies
        
        Args:
            question: The user's question
            context: Enhanced chat context
            query_strategy: "rag", "cypher", "hybrid", or "auto"
        
        Returns:
            Enhanced response dictionary with structured metadata
        """
        try:
            # Determine query strategy
            if query_strategy == "auto":
                query_strategy = self._determine_optimized_strategy(question)
            
            # Execute the chosen strategy with optimization
            if query_strategy == "rag":
                return self._process_optimized_rag_query(question, context)
            elif query_strategy == "cypher":
                return self._process_optimized_cypher_query(question, context)
            elif query_strategy == "hybrid":
                return self._process_optimized_hybrid_query(question, context)
            else:
                return self._process_optimized_general_query(question, context)
                
        except Exception as e:
            logger.error(f"Error processing question: {e}")
            return {
                "response": f"I apologize, but I encountered an error while processing your question: {str(e)}",
                "query_strategy": "error",
                "confidence": 0.0,
                "sources": [],
                "analysis_type": "error",
                "processing_time": 0
            }
    
    def _determine_optimized_strategy(self, question: str) -> str:
        """Determine the optimal query strategy using enhanced logic"""
        question_lower = question.lower()
        
        # Enhanced keyword detection with context awareness
        strategy_indicators = {
            "cypher": [
                'relationship', 'depend', 'inherit', 'call', 'import', 'extend', 'use',
                'graph', 'structure', 'architecture', 'who calls', 'what uses',
                'connected to', 'related to', 'depends on', 'inherits from'
            ],
            "rag": [
                'explain', 'how does', 'what is', 'describe', 'show code', 'implementation',
                'function', 'method', 'class', 'variable', 'code example'
            ],
            "hybrid": [
                'analyze', 'comprehensive', 'overview', 'summary', 'architecture',
                'design pattern', 'code review', 'system analysis'
            ]
        }
        
        # Score each strategy
        scores = {strategy: 0 for strategy in strategy_indicators.keys()}
        
        for strategy, keywords in strategy_indicators.items():
            for keyword in keywords:
                if keyword in question_lower:
                    scores[strategy] += 1
        
        # Select strategy with highest score
        best_strategy = max(scores, key=scores.get)
        
        # Default to rag if no clear preference
        return best_strategy if scores[best_strategy] > 0 else "rag"
    
    def _process_optimized_rag_query(self, question: str, context: ChatContext) -> Dict[str, Any]:
        """Process an optimized RAG-based query"""
        start_time = datetime.now()
        
        # Perform similarity search
        search_results = self.similarity_service.search_similar_code(
            query=question,
            n_results=5,
            project_name=context.project_name,
            language=context.language_filter
        )
        
        # Create optimized prompt
        prompt = self.template_manager.create_optimized_rag_prompt(question, search_results, context)
        
        # Generate response
        response = self._generate_optimized_response(prompt)
        
        processing_time = (datetime.now() - start_time).total_seconds()
        
        return {
            "response": response,
            "query_strategy": "rag",
            "confidence": self._calculate_enhanced_confidence(search_results),
            "sources": [
                {
                    "file_path": result.file_path,
                    "chunk_name": result.chunk_name,
                    "similarity": result.similarity,
                    "type": "code_chunk",
                    "relevance": "high" if result.similarity > 0.8 else "medium" if result.similarity > 0.5 else "low"
                }
                for result in search_results
            ],
            "analysis_type": "semantic_search",
            "processing_time": processing_time,
            "result_count": len(search_results)
        }
    
    def _process_optimized_cypher_query(self, question: str, context: ChatContext) -> Dict[str, Any]:
        """Process an optimized Cypher-based query"""
        start_time = datetime.now()
        
        # Translate question to Cypher
        cypher_query = self.cypher_translator.translate_query(question)
        
        # Execute query
        query_results = self.cypher_translator.execute_query(cypher_query)
        
        # Create optimized prompt
        prompt = self.template_manager.create_optimized_cypher_prompt(question, query_results, cypher_query, context)
        
        # Generate response
        response = self._generate_optimized_response(prompt)
        
        processing_time = (datetime.now() - start_time).total_seconds()
        
        return {
            "response": response,
            "query_strategy": "cypher",
            "confidence": self._calculate_optimized_cypher_confidence(query_results),
            "sources": [
                {
                    "query": cypher_query.query,
                    "description": cypher_query.description,
                    "type": "graph_query",
                    "result_count": len(query_results) if query_results else 0
                }
            ],
            "query_results": query_results,
            "analysis_type": "graph_analysis",
            "processing_time": processing_time,
            "result_count": len(query_results) if query_results else 0
        }
    
    def _process_optimized_hybrid_query(self, question: str, context: ChatContext) -> Dict[str, Any]:
        """Process an optimized hybrid query"""
        start_time = datetime.now()
        
        # Perform both searches
        search_results = self.similarity_service.search_similar_code(
            query=question,
            n_results=3,
            project_name=context.project_name,
            language=context.language_filter
        )
        
        cypher_query = self.cypher_translator.translate_query(question)
        query_results = self.cypher_translator.execute_query(cypher_query)
        
        # Create optimized hybrid prompt
        prompt = self.template_manager.create_optimized_hybrid_prompt(
            question, search_results, query_results, cypher_query, context
        )
        
        # Generate response
        response = self._generate_optimized_response(prompt)
        
        processing_time = (datetime.now() - start_time).total_seconds()
        
        return {
            "response": response,
            "query_strategy": "hybrid",
            "confidence": max(
                self._calculate_enhanced_confidence(search_results),
                self._calculate_optimized_cypher_confidence(query_results)
            ),
            "sources": [
                {
                    "file_path": result.file_path,
                    "chunk_name": result.chunk_name,
                    "similarity": result.similarity,
                    "type": "code_chunk",
                    "relevance": "high" if result.similarity > 0.8 else "medium" if result.similarity > 0.5 else "low"
                }
                for result in search_results
            ] + [
                {
                    "query": cypher_query.query,
                    "description": cypher_query.description,
                    "type": "graph_query",
                    "result_count": len(query_results) if query_results else 0
                }
            ],
            "query_results": query_results,
            "analysis_type": "hybrid_analysis",
            "processing_time": processing_time,
            "result_count": len(search_results) + len(query_results if query_results else [])
        }
    
    def _process_optimized_general_query(self, question: str, context: ChatContext) -> Dict[str, Any]:
        """Process an optimized general knowledge query"""
        start_time = datetime.now()
        
        # Try to get some context with similarity search
        search_results = self.similarity_service.search_similar_code(
            query=question,
            n_results=3,
            project_name=context.project_name,
            language=context.language_filter
        )
        
        # Create optimized general prompt
        template_name = self.template_manager.select_optimal_template(
            question, len(search_results) > 0, False
        )
        
        context_text = self.template_manager._format_enhanced_search_results(search_results)
        prompt = self.template_manager.format_enhanced_prompt(template_name, {
            "project_name": context.project_name or "Unknown",
            "context": context_text,
            "question": question
        })
        
        # Generate response
        response = self._generate_optimized_response(prompt)
        
        processing_time = (datetime.now() - start_time).total_seconds()
        
        return {
            "response": response,
            "query_strategy": "general",
            "confidence": 0.5,  # Medium confidence for general queries
            "sources": [
                {
                    "file_path": result.file_path,
                    "chunk_name": result.chunk_name,
                    "similarity": result.similarity,
                    "type": "code_chunk",
                    "relevance": "high" if result.similarity > 0.8 else "medium" if result.similarity > 0.5 else "low"
                }
                for result in search_results
            ],
            "analysis_type": "general_knowledge",
            "processing_time": processing_time,
            "result_count": len(search_results)
        }
    
    def _generate_optimized_response(self, prompt: str) -> str:
        """Generate a response using optimized OpenAI API settings"""
        if self.openai_client is None:
            return "I apologize, but I'm currently unable to generate responses using the AI model. This could be due to missing API credentials. Please check your OpenAI API key configuration."
        
        try:
            response = self.openai_client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": self.template_manager.system_prompt},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=1500,
                temperature=0.2,  # Lower temperature for more factual responses
                top_p=0.95,
                frequency_penalty=0.1,  # Slight penalty to reduce repetition
                presence_penalty=0.1
            )
            
            return response.choices[0].message.content.strip()
            
        except Exception as e:
            logger.error(f"Error generating response: {e}")
            return f"I apologize, but I encountered an error while generating a response: {str(e)}"
    
    def _calculate_enhanced_confidence(self, search_results: List[SearchResult]) -> float:
        """Calculate enhanced confidence score based on multiple factors"""
        if not search_results:
            return 0.0
        
        # Primary factor: highest similarity score
        max_similarity = max(result.similarity for result in search_results)
        
        # Secondary factors
        result_count = len(search_results)
        avg_similarity = sum(result.similarity for result in search_results) / result_count
        
        # High similarity results boost confidence
        high_similarity_count = sum(1 for result in search_results if result.similarity > 0.8)
        
        # Calculate weighted confidence
        confidence = (
            max_similarity * 0.5 +  # 50% weight on best match
            avg_similarity * 0.3 +  # 30% weight on average quality
            min(high_similarity_count / result_count, 1.0) * 0.2  # 20% weight on consistency
        )
        
        return min(confidence, 1.0)
    
    def _calculate_optimized_cypher_confidence(self, query_results: List[Dict[str, Any]]) -> float:
        """Calculate optimized confidence score for Cypher query results"""
        if not query_results:
            return 0.0
        
        # Check if results contain errors
        if len(query_results) == 1 and 'error' in query_results[0]:
            return 0.0
        
        # Confidence based on result count and data quality
        result_count = len(query_results)
        
        # Base confidence on result count
        if result_count >= 10:
            base_confidence = 0.9
        elif result_count >= 5:
            base_confidence = 0.7
        elif result_count >= 1:
            base_confidence = 0.5
        else:
            base_confidence = 0.0
        
        # Boost confidence based on data completeness
        avg_fields_per_result = sum(len(result) for result in query_results) / result_count
        completeness_bonus = min(avg_fields_per_result / 5.0, 1.0) * 0.1
        
        return min(base_confidence + completeness_bonus, 1.0)

# Global instances
optimized_template_manager = OptimizedPromptTemplateManager()
optimized_chat_processor = OptimizedChatProcessor()

def get_optimized_template_manager():
    """Get the global optimized template manager instance"""
    return optimized_template_manager

def get_optimized_chat_processor():
    """Get the global optimized chat processor instance"""
    return optimized_chat_processor

# Enhanced test function
def test_optimized_prompt_templates():
    """Test the optimized prompt template system"""
    print("=== Optimized Prompt Template Test ===")
    
    try:
        manager = get_optimized_template_manager()
        
        # Test template selection
        test_questions = [
            "explain the UserController class implementation",
            "find functions that validate user input",
            "show me the inheritance hierarchy for BaseController",
            "what classes depend on the DatabaseService",
            "analyze the authentication system architecture",
            "how do I fix a database connection timeout error",
            "review the error handling in the payment module"
        ]
        
        print("Testing optimized template selection:")
        for question in test_questions:
            template_name = manager.select_optimal_template(question, True, True)
            print(f"Question: '{question}'")
            print(f"Selected template: {template_name}")
            print("-" * 60)
        
        # Test template formatting
        print("\nTesting optimized template formatting:")
        template = manager.get_template("code_explanation_cot")
        if template:
            variables = {
                "project_name": "TestProject",
                "context": "Sample code context with function definitions",
                "question": "How does the authentication system work?"
            }
            formatted = manager.format_enhanced_prompt("code_explanation_cot", variables)
            print(f"Formatted prompt length: {len(formatted)} characters")
            print("Template variables:", template.variables)
            print("Constraints:", template.constraints)
            print("Output format:", template.output_format)
        
        # Test optimized chat processor
        print("\nTesting optimized chat processor:")
        processor = get_optimized_chat_processor()
        context = ChatContext(project_name="TestProject")
        
        # Test query strategy determination
        test_strategies = [
            "what functions call the validateUser method",
            "explain the error handling approach",
            "show me the complete system architecture"
        ]
        
        for question in test_strategies:
            strategy = processor._determine_optimized_strategy(question)
            print(f"Question: '{question}' -> Strategy: {strategy}")
        
        # Test enhanced confidence calculation
        print("\nTesting enhanced confidence calculation:")
        from similarity_search import SearchResult
        
        mock_results = [
            SearchResult("test.js", "function", "validateUser", 1, 10, "javascript", "function code", 0.85),
            SearchResult("auth.js", "function", "authenticate", 15, 25, "javascript", "auth code", 0.72),
            SearchResult("user.js", "class", "User", 1, 50, "javascript", "user class", 0.91)
        ]
        
        confidence = processor._calculate_enhanced_confidence(mock_results)
        print(f"Enhanced confidence for mock results: {confidence:.3f}")
        
        print("\n✅ Optimized prompt template test completed successfully!")
        return True
        
    except Exception as e:
        print(f"❌ Optimized prompt template test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    test_optimized_prompt_templates()