import os
from flask import Flask, request, jsonify
from flask_cors import CORS
from werkzeug.utils import secure_filename
import tempfile
import zipfile
import shutil
import uuid
from datetime import datetime
from config import get_config
from graph_pipeline import get_pipeline
from prompt_templates import get_chat_processor, ChatContext
from optimized_prompt_templates import OptimizedPromptTemplateManager

app = Flask(__name__)
CORS(app)

# Initialize configuration
config = get_config()

# Set Flask config from configuration
app.config['MAX_CONTENT_LENGTH'] = config.max_file_size
app.config['UPLOAD_FOLDER'] = tempfile.gettempdir()
app.config['ALLOWED_EXTENSIONS'] = config.allowed_extensions

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in app.config['ALLOWED_EXTENSIONS']

@app.route('/api/health', methods=['GET'])
def health_check():
    health_status = {
        "status": "healthy",
        "message": "CodeGraphRAG API is running",
        "databases": {
            "neo4j": "not_configured",
            "chromadb": "not_configured"
        }
    }
    
    # Check Neo4j connection
    if config.neo4j_conn and config.neo4j_conn.driver:
        try:
            config.neo4j_conn.driver.verify_connectivity()
            health_status["databases"]["neo4j"] = "connected"
        except:
            health_status["databases"]["neo4j"] = "disconnected"
    
    # Check ChromaDB connection
    if config.chroma_conn and config.chroma_conn.collection:
        try:
            stats = config.chroma_conn.get_collection_stats()
            health_status["databases"]["chromadb"] = f"connected ({stats['total_documents']} docs)"
        except:
            health_status["databases"]["chromadb"] = "disconnected"
    
    return jsonify(health_status)

@app.route('/api/upload', methods=['POST'])
def upload_file():
    if 'file' not in request.files:
        return jsonify({"error": "No file part"}), 400
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({"error": "No selected file"}), 400
    
    if file and allowed_file(file.filename):
        filename = secure_filename(file.filename)
        temp_dir = tempfile.mkdtemp()
        zip_path = os.path.join(temp_dir, filename)
        file.save(zip_path)
        
        try:
            # Generate unique project name
            project_name = f"project_{uuid.uuid4().hex[:8]}"
            
            # Get pipeline instance
            pipeline = get_pipeline()
            
            # Process the ZIP file through the pipeline
            clear_db = request.form.get('clear_db', 'false').lower() == 'true'
            result = pipeline.process_zip_file(zip_path, project_name, clear_db=clear_db)
            
            # Clean up temporary files
            shutil.rmtree(temp_dir)
            
            if result['status'] == 'success':
                return jsonify({
                    "status": "success",
                    "message": "File processed successfully",
                    "project_name": project_name,
                    "files_processed": result['files_processed'],
                    "total_chunks": result['total_chunks'],
                    "total_embeddings": result['total_embeddings']
                })
            else:
                return jsonify({
                    "status": "error",
                    "error": result.get('error', 'Unknown error'),
                    "message": result.get('message', 'Failed to process file')
                }), 400
                
        except Exception as e:
            # Clean up on error
            if 'temp_dir' in locals():
                shutil.rmtree(temp_dir)
            return jsonify({"error": f"Failed to process file: {str(e)}"}), 500
    
    return jsonify({"error": "Invalid file type"}), 400

@app.route('/api/chat', methods=['POST'])
def chat():
    data = request.json
    if not data or 'question' not in data:
        return jsonify({"error": "Question is required"}), 400
    
    try:
        # Extract parameters
        question = data['question']
        project_name = data.get('project_name')
        query_strategy = data.get('query_strategy', 'auto')
        
        # Create chat context
        context = ChatContext(
            project_name=project_name,
            language_filter=data.get('language_filter')
        )
        
        # Get optimized chat processor
        chat_processor = get_chat_processor()
        optimized_manager = OptimizedPromptTemplateManager()
        
        # Process the question using optimized system
        result = chat_processor.process_question(
            question=question,
            context=context,
            query_strategy=query_strategy
        )
        
        # Format response
        response = {
            "response": result['response'],
            "query_strategy": result['query_strategy'],
            "confidence": result['confidence'],
            "sources": result['sources']
        }
        
        # Add query results if available (for debugging)
        if 'query_results' in result:
            response['query_results'] = result['query_results']
        
        return jsonify(response)
        
    except Exception as e:
        app.logger.error(f"Error processing chat request: {e}")
        return jsonify({
            "error": f"Failed to process question: {str(e)}",
            "response": "I apologize, but I encountered an error while processing your question. Please try again.",
            "query_strategy": "error",
            "confidence": 0.0,
            "sources": []
        }), 500

@app.route('/api/project/<project_name>/stats', methods=['GET'])
def get_project_stats(project_name):
    """Get statistics for a specific project"""
    try:
        pipeline = get_pipeline()
        stats = pipeline.get_project_stats(project_name)
        return jsonify(stats)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/clear-database', methods=['POST'])
def clear_database():
    """Clear Neo4j and ChromaDB databases"""
    try:
        data = request.json
        confirmation = data.get('confirmation', '')
        
        # Require explicit confirmation
        if confirmation != 'CLEAR_DATABASE':
            return jsonify({
                "error": "Confirmation required. Please send {'confirmation': 'CLEAR_DATABASE'} to proceed."
            }), 400
        
        # Import here to avoid circular imports
        from neo4j_connection import get_neo4j_connection
        from chromadb_connection import get_chroma_connection
        
        # Clear Neo4j
        neo4j_conn = get_neo4j_connection()
        neo4j_conn.connect()
        neo4j_conn.clear_database()
        
        # Clear ChromaDB
        chroma_conn = get_chroma_connection()
        chroma_conn.connect()
        try:
            chroma_conn.clear_collection()
        except Exception as e:
            return jsonify({
                "status": "partial_success",
                "message": "Neo4j cleared successfully, but ChromaDB clearance failed",
                "neo4j_status": "cleared",
                "chromadb_status": f"failed: {str(e)}"
            }), 200
        
        return jsonify({
            "status": "success",
            "message": "Both Neo4j and ChromaDB databases cleared successfully",
            "cleared_at": datetime.now().isoformat()
        })
        
    except Exception as e:
        app.logger.error(f"Error clearing database: {e}")
        return jsonify({
            "error": f"Failed to clear database: {str(e)}"
        }), 500

@app.route('/api/generate-docs', methods=['POST'])
def generate_docs():
    """Generate technical documentation for a project"""
    try:
        data = request.json
        project_name = data.get('project_name')
        
        if not project_name:
            return jsonify({"error": "Project name is required"}), 400
        
        # Import here to avoid circular imports
        from documentation_generator import DocumentationGenerator
        from simplified_enhanced_documentation_generator import SimplifiedEnhancedDocumentationGenerator
        
        # Create enhanced documentation generator
        doc_generator = SimplifiedEnhancedDocumentationGenerator()
        
        # Generate comprehensive documentation
        documentation = doc_generator.generate_comprehensive_documentation(project_name)
        
        return jsonify({
            "status": "success",
            "message": "Documentation generated successfully",
            "project_name": project_name,
            "documentation": documentation,
            "generated_at": datetime.now().isoformat()
        })
        
    except Exception as e:
        app.logger.error(f"Error generating documentation: {e}")
        return jsonify({
            "error": f"Failed to generate documentation: {str(e)}",
            "documentation": "# Error\n\nFailed to generate documentation. Please try again."
        }), 500

if __name__ == '__main__':
    # Validate configuration
    config_errors = config.validate_config()
    if config_errors:
        print("Configuration errors:")
        for error in config_errors:
            print(f"  - {error}")
        print("\nPlease update your .env file with the required configuration.")
    else:
        # Initialize database connections
        if config.initialize_connections():
            print("All database connections initialized successfully")
            app.run(debug=True, host='0.0.0.0', port=5001)
        else:
            print("Failed to initialize database connections")