# How to Run the Voosh RAG News Chatbot

## Prerequisites

- Docker and Docker Compose installed
- Node.js 18+ (for local development)
- Python 3.9+ (for ingestion script)

## Quick Start with Docker (Recommended)

### 1. Clone and Setup

```bash
cd d:\voosh_newsbot
```

### 2. Build and Start All Services

```bash
docker-compose up --build
```

This will start:

- **Qdrant** (Vector database) on port 6333
- **Redis** (Session storage) on port 6379
- **Embed Service** (Python Flask) on port 5001
- **Backend** (Node.js API) on port 8080
- **Frontend** (Static server) on port 3000

### 3. Access the Application

- **Frontend:** http://localhost:3000
- **Backend API:** http://localhost:8080
- **Qdrant Dashboard:** http://localhost:6333/dashboard

### 4. Load Sample Data (Optional)

To load news articles into the vector database:

```bash
# Install Python dependencies
cd ingest
python -m venv venv
venv\Scripts\activate  # On Windows
pip install -r requirements.txt

# Run the ingestion script
python ingest.py
```

## Testing the API Directly

### Create a session:

```bash
curl -X POST http://localhost:8080/session
```

### Chat with the bot:

```bash
curl -X POST http://localhost:8080/chat -H "Content-Type: application/json" -d "{\"sessionId\":\"<session-id>\",\"message\":\"Tell me about recent tech news\"}"
```

## Environment Configuration

### Local Development (.env files)

- **Backend:** Uses `backend/.env` for local development
- **Docker:** Uses root `.env` for docker-compose variables

### Current Configuration

- **Gemini API Key:** Already configured for LLM responses
- **Services:** All services communicate through Docker network
- **Storage:** Qdrant data persists in Docker volume

## Stopping the Application

```bash
docker-compose down
```

To remove volumes (clear all data):

```bash
docker-compose down -v
```

## Architecture

- **Frontend:** Static React app served by Express
- **Backend:** Node.js/Express API with Redis sessions
- **Embed Service:** Python Flask service using sentence-transformers
- **Vector DB:** Qdrant for semantic search
- **Cache:** Redis for session management

## Development Mode

For development, you can run services individually:

```bash
# Backend only
cd backend
npm install
npm start

# Frontend only
cd frontend
npm install
npm start

# Embed service only
cd embed_service
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python embed_service.py
```

## Troubleshooting

- If ports are busy, modify the port mappings in `docker-compose.yml`
- Check Docker logs: `docker-compose logs <service-name>`
- Ensure all services are healthy: `docker-compose ps`
