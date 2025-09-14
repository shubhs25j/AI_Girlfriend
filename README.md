# 💖 AI Girlfriend - Virtual Companion Chat Application

A modern, feature-rich AI girlfriend chat application built with FastAPI, OpenAI GPT-4, and advanced multi-database architecture (SQLite, Neo4j, Qdrant, mem0). Experience natural conversations with a customizable AI companion that remembers your preferences and grows with your relationship.

![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)
![FastAPI](https://img.shields.io/badge/FastAPI-0.100+-green.svg)
![OpenAI](https://img.shields.io/badge/OpenAI-GPT--4-orange.svg)
![License](https://img.shields.io/badge/License-MIT-yellow.svg)

## ✨ Features

### 🧠 **Advanced Memory System**
- **Long-term Memory**: AI remembers your preferences, personal details, and important events
- **Multi-language Support**: Works seamlessly with English, Hindi (phonetic), and Marathi (phonetic)
- **Smart Memory Analysis**: AI-powered extraction of important information from conversations
- **Batch Processing**: Efficient memory storage with 96% cost reduction
- **Graph Database**: Structured memory storage with Neo4j for better relationships

flow
- **Customizable Personality**: Create your ideal AI girlfriend with unique traits
- **Time-aware Responses**: Different moods based on time of day
- **Emotional Intelligence**: AI responds with appropriate emotions and reactions

### 🔐 **Secure Authentication**
- **Google OAuth**: Secure login with Google accounts
- **JWT Tokens**: Secure session management
- **User Privacy**: All conversations are private and encrypted

### 🛠️ **Technical Features**
- **FastAPI Backend**: High-performance async API
- **Multi-Database Architecture**: SQLite, Neo4j, Qdrant, and mem0 integration
- **Docker Support**: Easy deployment with Docker Compose
- **Vector Database**: Qdrant for semantic memory search and similarity matching
- **Graph Database**: Neo4j for relationship mapping and knowledge graphs
- **Memory Management**: mem0 for intelligent long-term memory storage
- **Message Persistence**: SQLite for reliable chat history storage

## 🚀 Quick Start

### Prerequisites
- Python 3.8+
- OpenAI API Key
- Google OAuth Client ID
- Docker (optional, for full stack)
- **Database Systems** (for full functionality):
  - SQLite (included with Python)
  - Neo4j (for graph database)
  - Qdrant (for vector database)
  - mem0 (for intelligent memory management)

### Installation

1. **Clone the repository**
   ```bash
   git clone github.com:shubhs25j/AI_Girlfriend.git
   cd ai-girlfriend
   ```

2. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Set up environment variables**
   ```bash
   cp env.example .env
   ```
   
   Edit `.env` with your credentials:
   ```env
   OPENAI_API_KEY=your_openai_api_key_here
   GOOGLE_CLIENT_ID=your_google_client_id_here
   JWT_SECRET_KEY=your_jwt_secret_key_here
   POSTGRES_PASSWORD=your_postgres_password_here
   NEO4J_AUTH=neo4j/your_neo4j_password_here
   NEO4J_PASSWORD=your_neo4j_password_here
   ```

4. **Run the application**
   ```bash
   python app.py
   ```

5. **Access the application**
   Open your browser and go to `http://localhost:8000`

## 🐳 Docker Deployment

For a complete setup with all databases:

```bash
# Start all services
docker-compose up -d

# View logs
docker-compose logs -f

# Stop services
docker-compose down
```

This will start:
- **FastAPI App**: `http://localhost:8000`
- **PostgreSQL**: `localhost:5432`
- **Neo4j**: `http://localhost:7474`
- **Qdrant**: `http://localhost:6333`

## 📱 Usage

### 1. **Authentication**
- Click "Login with Google" to authenticate
- Your Google account will be used for secure access

### 2. **Create Your AI Girlfriend**
- Set a name for your AI companion
- Define personality traits and characteristics
- Profile can be updated once per day

### 3. **Start Chatting**
- Send messages in English, Hindi, or Marathi
- AI will respond naturally with appropriate emotions
- Conversations are automatically saved and remembered

### 4. **Memory Features**
- AI remembers your preferences and personal details
- Important information is stored for future conversations
- Memory analysis happens automatically every 25 messages

## 🛠️ API Endpoints

### Authentication
- `POST /auth/google` - Google OAuth authentication
- `POST /logout` - Logout user

### Chat
- `POST /chat` - Send single message
- `POST /chat/batch` - Send multiple messages
- `GET /chat/next-ai-message` - Get next AI response
- `GET /chat/history` - Get chat history
- `POST /chat/clear` - Clear chat history
- `POST /chat/analyze-memory` - Trigger memory analysis
- `GET /chat/memory-stats` - Get memory statistics

### Profile
- `GET /gf-profile` - Get girlfriend profile
- `POST /gf-profile` - Create/update profile

### System
- `GET /health` - Health check

## 🔧 Configuration

### Environment Variables

| Variable | Description | Required |
|----------|-------------|----------|
| `OPENAI_API_KEY` | OpenAI API key for GPT-4 | Yes |
| `GOOGLE_CLIENT_ID` | Google OAuth client ID | Yes |
| `JWT_SECRET_KEY` | Secret key for JWT tokens | Yes |
| `POSTGRES_PASSWORD` | PostgreSQL password | No |
| `NEO4J_AUTH` | Neo4j authentication | No |
| `NEO4J_PASSWORD` | Neo4j password | No |

### Database Architecture

The application uses a sophisticated multi-database architecture for optimal performance and functionality:

#### 🗄️ **SQLite Database**
- **Purpose**: Primary message storage and user data persistence
- **Features**: 
  - Stores all chat messages with timestamps and user associations
  - Automatic message cleanup (keeps last 1000 messages per user)
  - Indexed queries for fast message retrieval
  - ACID compliance for data integrity
- **Schema**: `chat_messages` table with user_id, role, content, timestamp, message_order

#### 🧠 **mem0 Memory System**
- **Purpose**: Intelligent long-term memory management
- **Features**:
  - AI-powered memory extraction from conversations
  - Automatic categorization of important information
  - Semantic understanding of user preferences and details
  - Batch processing for cost efficiency (96% reduction in API calls)
- **Memory Types**: personal_info, preferences, events, relationships, goals, experiences
- **Integration**: Works with OpenAI embeddings for semantic understanding

#### 🕸️ **Neo4j Graph Database**
- **Purpose**: Relationship mapping and knowledge graph storage
- **Features**:
  - Stores user relationships and connections
  - Maps conversation patterns and topics
  - Enables complex relationship queries
  - Supports graph-based memory retrieval
- **Use Cases**: 
  - User preference relationships
  - Conversation topic connections
  - Memory importance weighting
  - Contextual relationship mapping

#### 🔍 **Qdrant Vector Database**
- **Purpose**: Semantic search and similarity matching
- **Features**:
  - High-dimensional vector storage for embeddings
  - Fast similarity search capabilities
  - Semantic memory retrieval
  - Context-aware memory matching
- **Integration**: 
  - OpenAI text-embedding-3-small for vector generation
  - Semantic search for relevant memories
  - Context-aware conversation enhancement

#### 📊 **Memory Flow Architecture**
```
User Message → SQLite (Storage) → mem0 (Analysis) → Neo4j (Relationships) → Qdrant (Vectors)
     ↓              ↓                    ↓                    ↓                    ↓
Chat History → Message Persistence → AI Memory → Graph Storage → Semantic Search
```

#### ⚡ **Performance Optimizations**
- **Batch Processing**: Memory analysis every 25 messages (96% cost reduction)
- **Smart Triggering**: Time-based and count-based memory analysis
- **Efficient Storage**: Automatic cleanup and optimization
- **Async Operations**: Non-blocking database operations
- **Connection Pooling**: Optimized database connections

## 🏗️ System Architecture

### **High-Level Architecture**
```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Frontend      │    │   FastAPI       │    │   Database      │
│   (HTML/JS)     │◄──►│   Backend       │◄──►│   Layer         │
│                 │    │                 │    │                 │
│                 │    │                 │    │                 │
└─────────────────┘    └─────────────────┘    └─────────────────┘
         │                       │                       │
         │                       │                       │
         ▼                       ▼                       ▼
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Google OAuth  │    │   OpenAI API    │    │   Memory        │
│   Authentication│    │   (GPT-4)       │    │   Management    │
└─────────────────┘    └─────────────────┘    └─────────────────┘
```

### **Database Layer Architecture**
```
┌─────────────────────────────────────────────────────────────────┐
│                        Database Layer                           │
├─────────────────┬─────────────────┬─────────────────┬───────────┤
│   SQLite        │   mem0          │   Neo4j         │  Qdrant   │
│   (Messages)    │   (Memory)      │   (Graph)       │ (Vectors) │
├─────────────────┼─────────────────┼─────────────────┼───────────┤
│ • Chat History  │ • AI Analysis   │ • Relationships │ • Embeddings│
│ • User Data     │ • Memory Types  │ • Knowledge     │ • Similarity│
│ • Timestamps    │ • Batch Proc.   │ • Connections   │ • Search   │
│ • ACID Compliant│ • Cost Optim.   │ • Graph Queries │ • Context  │
└─────────────────┴─────────────────┴─────────────────┴───────────┘
```

### **Memory Processing Flow**
```
User Input → FastAPI → SQLite Storage → mem0 Analysis → Neo4j Graph → Qdrant Vectors
     ↓           ↓           ↓              ↓              ↓              ↓
  Message → Validation → Persistence → AI Processing → Relationship → Semantic
  Capture    & Auth      & Indexing    & Categorization  Mapping      Storage
```

### **Data Flow Diagram**
```
┌─────────────┐    ┌─────────────┐    ┌─────────────┐    ┌─────────────┐
│   User      │───▶│  FastAPI    │───▶│  SQLite     │───▶│   mem0      │
│  Message    │    │  Backend    │    │  Database   │    │  Memory     │
└─────────────┘    └─────────────┘    └─────────────┘    └─────────────┘
                           │                   │                   │
                           ▼                   ▼                   ▼
                   ┌─────────────┐    ┌─────────────┐    ┌─────────────┐
                   │   OpenAI    │    │   Neo4j     │    │   Qdrant    │
                   │    API      │    │   Graph     │    │  Vector     │
                   │  (GPT-4)    │    │  Database   │    │  Database   │
                   └─────────────┘    └─────────────┘    └─────────────┘
```

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📝 Development

### Running in Development Mode

```bash
# Install development dependencies
pip install -r requirements.txt

# Run with auto-reload
uvicorn app:app --reload --host 0.0.0.0 --port 8000
```

### Testing

```bash
# Run tests (if available)
pytest

# Check code quality
flake8 app.py
```

## 🔒 Security

- All user data is encrypted and stored securely
- JWT tokens are used for session management
- Google OAuth provides secure authentication
- Environment variables protect sensitive information
- No hardcoded passwords or API keys

## 📊 Performance & Database Metrics

### **Memory System Performance**
- **Memory Analysis**: 96% cost reduction with batch processing (25 messages per analysis)
- **Response Time**: < 2 seconds for typical responses
- **Memory Storage**: Intelligent categorization with importance weighting
- **Batch Processing**: Processes 25 messages in a single AI call vs 25 individual calls

### **Database Performance**
- **SQLite**: 
  - Message retrieval: < 100ms for 1000 messages
  - Automatic cleanup: Keeps last 1000 messages per user
  - Indexed queries: Fast user-specific message retrieval
- **Neo4j Graph Database**:
  - Relationship queries: < 200ms for complex graph traversals
  - Memory connections: Efficient relationship mapping
  - Graph-based insights: Pattern recognition in conversations
- **Qdrant Vector Database**:
  - Similarity search: < 50ms for semantic memory retrieval
  - Vector dimensions: 1536 (OpenAI text-embedding-3-small)
  - Context matching: High-precision memory relevance
- **mem0 Memory System**:
  - Memory extraction: AI-powered categorization
  - Cost optimization: 96% reduction in API calls
  - Smart triggering: Time and count-based analysis

### **Scalability Features**
- **Async FastAPI**: Non-blocking operations support multiple concurrent users
- **Connection Pooling**: Optimized database connections
- **Efficient Storage**: Automatic cleanup and optimization
- **Memory Management**: Intelligent memory pruning and organization

## 🐛 Troubleshooting

### Common Issues

1. **"OPENAI_API_KEY environment variable is required"**
   - Make sure you've set up your `.env` file correctly
   - Verify your OpenAI API key is valid

2. **"Please create your girlfriend profile first"**
   - Create a profile before starting to chat
   - Profile can be updated once per day

3. **Memory analysis not working**
   - Ensure Neo4j and Qdrant are running (if using Docker)
   - Check the `/chat/memory-stats` endpoint for status
   - Verify mem0 configuration and OpenAI API key
   - Check if batch size threshold (25 messages) is reached

4. **Google OAuth not working**
   - Verify your Google Client ID is correct
   - Check that your domain is authorized in Google Console

5. **Database connection issues**
   - **SQLite**: Check file permissions and disk space
   - **Neo4j**: Verify connection string and authentication
   - **Qdrant**: Ensure vector database is running on port 6333
   - **mem0**: Check OpenAI API key and embedding model access

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## ⚠️ Disclaimer

This project is for educational and entertainment purposes. The AI girlfriend is designed to be a supportive virtual companion with appropriate boundaries. Please use responsibly and in accordance with OpenAI's usage policies.

## 🙏 Acknowledgments

- [OpenAI](https://openai.com/) for GPT-4 API
- [FastAPI](https://fastapi.tiangolo.com/) for the web framework
- [mem0](https://github.com/mem0ai/mem0) for memory management
- [Neo4j](https://neo4j.com/) for graph database
- [Qdrant](https://qdrant.tech/) for vector database

## 📞 Support

If you encounter any issues or have questions:

1. Check the [Issues](https://github.com/yourusername/ai-girlfriend/issues) page
2. Create a new issue with detailed information
3. Include error messages and steps to reproduce

---

**Made with 💖 for the AI community**
