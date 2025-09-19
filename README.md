# 🤖 Voosh RAG News Chatbot

A production-ready RAG (Retrieval-Augmented Generation) powered news chatbot that provides intelligent responses based on real-time news data. Built with modern technologies and designed for scalable deployment.

## 🌟 Features

- **Intelligent RAG System**: Combines vector search with LLM generation for accurate, context-aware responses
- **Real-time News Integration**: Automatically ingests and processes news articles from multiple sources
- **Vector Search**: Uses Qdrant for efficient semantic search across news embeddings
- **Session Management**: Redis-backed chat sessions for seamless user experience
- **Microservices Architecture**: Modular design with separate services for different concerns
- **Docker Ready**: Complete containerization for easy deployment
- **Multiple Deployment Options**: Supports various cloud platforms

## 🏗️ Architecture

```
┌─────────────┐    ┌─────────────┐    ┌─────────────┐
│   Frontend  │───▶│   Backend   │───▶│   Qdrant    │
│   (React)   │    │ (Node.js)   │    │ (Vectors)   │
└─────────────┘    └─────────────┘    └─────────────┘
                           │                   │
                           ▼                   ▼
                   ┌─────────────┐    ┌─────────────┐
                   │    Redis    │    │   Embed     │
                   │ (Sessions)  │    │  Service    │
                   └─────────────┘    └─────────────┘
```

## 🚀 Quick Start

### Prerequisites

- Docker & Docker Compose
- Node.js 18+
- Python 3.9+
- Google Gemini API Key (for LLM responses)

### 1. Environment Setup

```bash
# Clone the repository
git clone <your-repo-url>
cd voosh_newsbot

# Copy environment files
cp backend/.env.example backend/.env
cp embed_service/.env.example embed_service/.env

# Add your API keys to the .env files
# GEMINI_API_KEY=your_gemini_api_key_here
```

### 2. Start All Services

```bash
# Start all services with Docker Compose
docker-compose up --build
```

This launches:

- **Qdrant** (Vector DB) → `localhost:6333`
- **Redis** (Sessions) → `localhost:6379`
- **Embed Service** (Python) → `localhost:5001`
- **Backend API** (Node.js) → `localhost:8080`
- **Frontend** (React) → `localhost:3000`

### 3. Load Sample News Data

```bash
# In a new terminal
cd ingest
pip install -r requirements.txt
python ingest.py
```

### 4. Access the Application

Open your browser to `http://localhost:3000` and start chatting!

## 📁 Project Structure

```
voosh_newsbot/
├── backend/              # Node.js Express API server
│   ├── server.js        # Main server file
│   ├── package.json     # Dependencies
│   └── Dockerfile       # Container config
├── frontend/            # React web application
│   ├── public/          # Static assets
│   ├── server.js        # Frontend server
│   └── package.json     # Dependencies
├── embed_service/       # Python embedding microservice
│   ├── embed_service.py # Flask app for embeddings
│   ├── requirements.txt # Python dependencies
│   └── Dockerfile       # Container config
├── ingest/              # News ingestion scripts
│   ├── ingest.py        # Main ingestion script
│   └── requirements.txt # Python dependencies
├── deploy/              # Deployment configurations
├── docker-compose.yml   # Multi-service orchestration
└── README.md           # This file
```

## 🔧 API Endpoints

### Create Session

```bash
curl -X POST http://localhost:8080/session
```

### Send Chat Message

```bash
curl -X POST http://localhost:8080/chat \
  -H "Content-Type: application/json" \
  -d '{"sessionId":"<session-id>","message":"Tell me about recent tech news"}'
```

### Health Check

```bash
curl http://localhost:8080/health
```

## 🚀 Deployment

### Frontend (Vercel/Netlify)

1. Connect your GitHub repository
2. Set build command: `cd frontend && npm install && npm run build`
3. Set publish directory: `frontend/build`

### Backend (Railway/Render)

1. Connect your GitHub repository
2. Set environment variables (GEMINI_API_KEY, REDIS_URL, etc.)
3. Deploy from `backend/` directory

### Vector Database (Qdrant Cloud)

1. Create a free cluster at Qdrant Cloud
2. Update QDRANT_URL and QDRANT_API_KEY in your backend environment

### Session Store (Upstash Redis)

1. Create a free Redis instance at Upstash
2. Update REDIS_URL in your backend environment

See the `deploy/` folder for detailed deployment guides.

## 🛠️ Development

### Running Individual Services

**Backend Only:**

```bash
cd backend
npm install
npm start
```

**Frontend Only:**

```bash
cd frontend
npm install
npm start
```

**Embed Service Only:**

```bash
cd embed_service
pip install -r requirements.txt
python embed_service.py
```

### Environment Variables

**Backend (.env):**

```env
GEMINI_API_KEY=your_gemini_api_key
REDIS_URL=redis://localhost:6379
QDRANT_URL=http://localhost:6333
PORT=8080
```

**Embed Service (.env):**

```env
QDRANT_URL=http://localhost:6333
MODEL_NAME=sentence-transformers/all-MiniLM-L6-v2
```

## 🧪 Testing

```bash
# Test backend health
curl http://localhost:8080/health

# Test embedding service
curl -X POST http://localhost:5001/embed \
  -H "Content-Type: application/json" \
  -d '{"text":"sample text to embed"}'

# Test chat functionality
npm test  # Run from backend directory
```

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch: `git checkout -b feature/new-feature`
3. Commit changes: `git commit -am 'Add new feature'`
4. Push to branch: `git push origin feature/new-feature`
5. Submit a Pull Request

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🆘 Support

For issues and questions:

- Create an issue in this repository
- Check the documentation in individual service folders
- Review the deployment guides in `deploy/`

---

**Note:** This is a demo application. Ensure you have proper API keys configured for full functionality. Without a Gemini API key, the system will return helpful stubs showing the RAG pipeline structure.
