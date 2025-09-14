# CodeGraphRAG Run Scripts

This directory contains bash scripts to easily run the CodeGraphRAG application components.

## Scripts

### 1. Backend Script (`backend/run_backend.sh`)
Starts the Flask backend server only.

```bash
cd backend
./run_backend.sh
```

**Features:**
- Creates virtual environment if it doesn't exist
- Installs Python dependencies
- Creates template `.env` file if missing
- Starts Flask server on `http://localhost:5001`
- Provides health check endpoint at `http://localhost:5001/api/health`

### 2. Frontend Script (`frontend/run_frontend.sh`)
Starts the React frontend development server only.

```bash
cd frontend
./run_frontend.sh
```

**Features:**
- Checks if Node.js and npm are installed
- Installs frontend dependencies
- Verifies backend is running before starting
- Starts React development server on `http://localhost:3000`

### 3. Full Stack Script (`run_all.sh`)
Starts both backend and frontend servers simultaneously.

```bash
./run_all.sh
```

**Features:**
- Starts backend first, waits for it to be ready
- Then starts frontend
- Manages both processes with proper cleanup
- Stops both servers when Ctrl+C is pressed

## Prerequisites

### Backend
- Python 3.8+
- Neo4j database running locally
- OpenAI API key

### Frontend
- Node.js 16+
- npm

## Configuration

### Backend Configuration
Create a `.env` file in the `backend` directory:

```env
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
```

## Usage

### Quick Start (Recommended)
```bash
./run_fix.sh
```

### Alternative Options

#### If you have ChromaDB compatibility issues:
```bash
./run_fix.sh
```
This script removes the problematic ChromaDB directory and starts fresh.

#### Simple startup (minimal checks):
```bash
./run_simple.sh
```

#### Full startup with health checks:
```bash
./run_all.sh
```

### Manual Start
1. Start backend:
   ```bash
   cd backend
   ./run_backend.sh
   ```

2. In another terminal, start frontend:
   ```bash
   cd frontend
   ./run_frontend.sh
   ```

## Database Management

### Important: Database Cleanup
Before uploading a new codebase, it's **recommended** to clear the database to avoid mixing data from different projects. You can do this in two ways:

#### 1. Through the Web Interface (Recommended)
1. Go to http://localhost:3000
2. Scroll down to the "Database Management" section
3. Click "Clear Database" 
4. Confirm the action when prompted
5. Wait for the confirmation message
6. Proceed with uploading your new codebase

#### 2. During File Upload
When uploading a new ZIP file, check the box that says:
> "Clear database before uploading (recommended for new projects)"

This will automatically clear both Neo4j and ChromaDB before processing your new codebase.

#### 3. Manual API Call
```bash
curl -X POST http://localhost:5001/api/clear-database \
  -H "Content-Type: application/json" \
  -d '{"confirmation": "CLEAR_DATABASE"}'
```

### What Gets Cleared?
- **Neo4j**: All nodes (Files, Functions, Classes, Variables, Imports) and relationships
- **ChromaDB**: All document embeddings and metadata  
- **Projects**: All project data and associations

### Safety Features
- **Confirmation Required**: The API requires explicit confirmation to prevent accidental deletion
- **UI Warnings**: The web interface shows clear warnings before proceeding
- **Atomic Operations**: Both databases are cleared together to maintain consistency

### Access Points
- **Frontend**: http://localhost:3000
- **Backend API**: http://localhost:5001
- **Health Check**: http://localhost:5001/api/health

## Troubleshooting

### Port Conflicts
If you get port conflicts, you can change the ports:

**Backend port**: Edit `backend/app.py` line 220:
```python
app.run(debug=True, host='0.0.0.0', port=5001)
```

**Frontend port**: The frontend will automatically find an available port if 3000 is in use.

### Database Issues
**Mixed data from different projects:**
- Clear the database before uploading new projects
- Use the "Clear Database" button in the web interface
- Check the "Clear database before uploading" option when uploading files

**Database connection errors:**
- Check if Neo4j is running: `neo4j status`
- Verify Neo4j credentials in `.env` file
- Check ChromaDB directory permissions

**Database clearance fails:**
- Ensure both Neo4j and ChromaDB are running
- Check browser console for error messages
- Try manual API call: `curl -X POST http://localhost:5001/api/clear-database -H "Content-Type: application/json" -d '{"confirmation": "CLEAR_DATABASE"}'`

**ChromaDB compatibility issues:**
- If you see errors like "no such column: collections.topic", use the fix script:
  ```bash
  ./run_fix.sh
  ```
- This removes the problematic ChromaDB directory and creates a fresh one
- Alternatively, manually delete the `backend/chroma_db` directory and restart

### Backend Issues
- Check if Neo4j is running: `neo4j status`
- Verify `.env` file configuration
- Check Python version: `python3 --version`

### Frontend Issues
- Check Node.js version: `node --version`
- Clear npm cache: `npm cache clean --force`
- Delete node_modules and reinstall: `rm -rf node_modules && npm install`

### Upload Issues
**File upload fails:**
- Ensure file is a valid ZIP archive
- Check file size is under 50MB
- Verify backend is running on port 5001
- Try clearing database first

## Development

### Backend Development
```bash
cd backend
source venv/bin/activate
python app.py
```

### Frontend Development
```bash
cd frontend
npm start
```

## Common Commands

### Stop All Servers
Press `Ctrl+C` in the terminal where `run_all.sh` is running.

### Check Backend Health
```bash
curl http://localhost:5001/api/health
```

### View Logs
- Backend logs are shown in the terminal
- Frontend logs are shown in the terminal and browser console