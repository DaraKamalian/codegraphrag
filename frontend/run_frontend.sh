#!/bin/bash

# Run Frontend Script for CodeGraphRAG
# This script starts the React frontend development server

echo "🎨 Starting CodeGraphRAG Frontend..."
echo "=================================="

# Check if Node.js is installed
if ! command -v node &> /dev/null; then
    echo "❌ Error: Node.js is not installed"
    exit 1
fi

# Check if npm is installed
if ! command -v npm &> /dev/null; then
    echo "❌ Error: npm is not installed"
    exit 1
fi

# Navigate to frontend directory
cd "$(dirname "$0")"

# Check if package.json exists
if [ ! -f "package.json" ]; then
    echo "❌ Error: package.json not found. Are you in the correct directory?"
    exit 1
fi

# Check if node_modules exists
if [ ! -d "node_modules" ]; then
    echo "📦 Installing dependencies..."
    npm install
fi

# Check if backend is running
echo "🔍 Checking if backend is running..."
if curl -s http://localhost:5001/api/health > /dev/null 2>&1; then
    echo "✅ Backend is running on http://localhost:5001"
else
    echo "⚠️  Warning: Backend is not running on http://localhost:5001"
    echo "📝 Please start the backend first using: ./run_backend.sh"
    echo ""
    read -p "Do you want to continue anyway? (y/N): " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        exit 1
    fi
fi

echo "✅ Frontend setup complete!"
echo "🌐 Starting React development server..."
echo ""
echo "Frontend will be available at: http://localhost:3000"
echo "Backend API: http://localhost:5001"
echo ""
echo "Press Ctrl+C to stop the server"
echo "=================================="

# Start the React development server
npm start