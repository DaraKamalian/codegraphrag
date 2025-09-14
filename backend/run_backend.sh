#!/bin/bash

# Run Backend Script for CodeGraphRAG
# This script starts the Flask backend server

echo "🚀 Starting CodeGraphRAG Backend..."
echo "=================================="

# Check if Python is installed
if ! command -v python3 &> /dev/null; then
    echo "❌ Error: Python 3 is not installed"
    exit 1
fi

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "📦 Creating virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment
echo "🔧 Activating virtual environment..."
source venv/bin/activate

# Install dependencies
echo "📥 Installing dependencies..."
pip install -r requirements.txt

# Check if .env file exists
if [ ! -f ".env" ]; then
    echo "⚠️  Warning: .env file not found. Creating template..."
    cat > .env << EOF
# Neo4j Configuration
NEO4J_URI=bolt://localhost:7687
NEO4J_USERNAME=neo4j
NEO4J_PASSWORD=your_password_here

# OpenAI Configuration
OPENAI_API_KEY=your_openai_api_key_here

# ChromaDB Configuration
CHROMADB_PATH=./chroma_db

# Flask Configuration
FLASK_ENV=development
FLASK_DEBUG=True
EOF
    echo "📝 Please update the .env file with your actual configuration values"
fi

# Set Flask environment variables
export FLASK_APP=app.py
export FLASK_ENV=development
export FLASK_DEBUG=True

echo "✅ Backend setup complete!"
echo "🌐 Starting Flask server on http://localhost:5001"
echo "📊 Health check available at: http://localhost:5001/api/health"
echo ""
echo "Press Ctrl+C to stop the server"
echo "=================================="

# Start the Flask application
python app.py