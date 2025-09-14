#!/bin/bash

# Run Both Frontend and Backend for CodeGraphRAG
# This script starts both the Flask backend and React frontend

echo "🚀 Starting CodeGraphRAG Full Stack..."
echo "====================================="

# Function to cleanup background processes
cleanup() {
    echo ""
    echo "🛑 Shutting down servers..."
    if [ ! -z "$BACKEND_PID" ]; then
        kill $BACKEND_PID 2>/dev/null
    fi
    if [ ! -z "$FRONTEND_PID" ]; then
        kill $FRONTEND_PID 2>/dev/null
    fi
    exit 0
}

# Set up signal handling
trap cleanup SIGINT SIGTERM

# Check if we're in the correct directory
if [ ! -f "backend/app.py" ]; then
    echo "❌ Error: Please run this script from the CodeGraphRAG root directory"
    echo "The directory should contain both 'backend' and 'frontend' folders"
    exit 1
fi

# Start backend
echo "🔧 Starting backend..."
cd backend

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
source venv/bin/activate

# Install dependencies
echo "📥 Installing backend dependencies..."
pip install -r requirements.txt

# Check if .env file exists
if [ ! -f ".env" ]; then
    echo "⚠️  Warning: .env file not found. Please create it with your configuration"
fi

# Set Flask environment variables
export FLASK_APP=app.py
export FLASK_ENV=development
export FLASK_DEBUG=True

# Start backend in background
echo "🌐 Starting Flask backend on http://localhost:5001"
python app.py &
BACKEND_PID=$!

# Wait for backend to start
echo "⏳ Waiting for backend to start..."
sleep 5

# Check if backend is running
if curl -s http://localhost:5001/api/health > /dev/null 2>&1; then
    echo "✅ Backend is running successfully"
else
    echo "⚠️  Backend health check failed, but continuing with frontend startup..."
    echo "   The backend might still be starting up. Check the logs above for any errors."
fi

# Start frontend
echo "🎨 Starting frontend..."
cd ../frontend

# Check if Node.js is installed
if ! command -v node &> /dev/null; then
    echo "❌ Error: Node.js is not installed"
    cleanup
    exit 1
fi

# Check if npm is installed
if ! command -v npm &> /dev/null; then
    echo "❌ Error: npm is not installed"
    cleanup
    exit 1
fi

# Check if node_modules exists
if [ ! -d "node_modules" ]; then
    echo "📦 Installing frontend dependencies..."
    npm install
fi

# Start frontend in background
echo "🌐 Starting React frontend on http://localhost:3000"
npm start &
FRONTEND_PID=$!

# Wait for frontend to start
echo "⏳ Waiting for frontend to start..."
sleep 10

echo ""
echo "🎉 CodeGraphRAG is now running!"
echo "====================================="
echo "📱 Frontend: http://localhost:3000"
echo "🔧 Backend:  http://localhost:5001"
echo "📊 Health Check: http://localhost:5001/api/health"
echo ""
echo "Press Ctrl+C to stop both servers"
echo "====================================="

# Wait for user interrupt
wait