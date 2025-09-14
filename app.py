"""
AI Girlfriend - Enhanced Version with Memory & Auth
A clean chat application with customizable AI girlfriend featuring long-term memory, graph database, and Google auth
"""

import os
import json
import asyncio
import sqlite3
from datetime import datetime, timedelta
from typing import Optional, Dict, Any, List
from openai import AsyncOpenAI
from dotenv import load_dotenv
from fastapi import FastAPI, Request, HTTPException, status, Depends, Cookie, Query
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from pydantic import BaseModel
import uvicorn
import networkx as nx
from jose import JWTError, jwt
from google.oauth2 import id_token
from google.auth.transport import requests

# ---- Load API key ----
load_dotenv()
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
client = AsyncOpenAI(api_key=OPENAI_API_KEY)

# Configuration
GOOGLE_CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID")
JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "your-secret-key-change-this")
JWT_ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

if not OPENAI_API_KEY:
    raise ValueError("OPENAI_API_KEY environment variable is required")

# ---- mem0 config ----
config = {
    "version": "v1.1",
    "embedder": {
        "provider": "openai",
        "config": {
            "api_key": OPENAI_API_KEY,
            "model": "text-embedding-3-small"
        }
    },
    "llm": {
        "provider": "openai",
        "config": {
            "api_key": OPENAI_API_KEY,
            "model": "gpt-4o-mini"  # Changed from gpt-4.1 to gpt-4o-mini
        }
    },
    "vector_store": {
        "provider": "qdrant",
        "config": {
            "host": "localhost",
            "port": 6333
        }
    },
    "graph_store": {
        "provider": "neo4j",
        "config": {
            "url": "bolt://localhost:7687",
            "username": "neo4j",
            "password": os.getenv("NEO4J_PASSWORD", "test12345"),
        },
    },
}

# Initialize mem0 with error handling
try:
    from mem0 import Memory
    mem_client = Memory.from_config(config)
    print("✅ mem0 initialized successfully with Qdrant and Neo4j")
except Exception as e:
    print(f"⚠️  Warning: Could not initialize mem0: {e}")
    print("📝 Falling back to simple in-memory storage")
    mem_client = None

# Initialize services
conversation_graph = nx.DiGraph()  # Simple graph database

# FastAPI app
app = FastAPI(
    title="AI Girlfriend 💖",
    description="Chat with your customizable AI girlfriend with memory",
    version="2.1.0"
)

# Mount static files and templates
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

# Simple in-memory conversation storage
conversations = {}
users = {}  # Simple user storage

# Message batching and conversation flow
user_message_queues = {}  # Store user messages waiting to be processed
ai_reply_queues = {}  # Store AI replies waiting to be sent
user_timers = {}  # Track active timers for each user
ai_timers = {}  # Track AI reply timers

# Memory management
short_term_memory = {}  # Store recent conversations for batch analysis
memory_analysis_queue = {}  # Queue messages for batch memory analysis
BATCH_SIZE_FOR_MEMORY = 25  # Analyze memory every 25 messages

# Database files
GF_PROFILES_DB = "gf_profiles.json"
CHAT_MESSAGES_DB = "chat_messages.db"
MAX_MESSAGES_PER_USER = 1000

def load_gf_profiles():
    """Load GF profiles from database file"""
    try:
        if os.path.exists(GF_PROFILES_DB):
            with open(GF_PROFILES_DB, 'r', encoding='utf-8') as f:
                data = json.load(f)
                # Convert string timestamps back to datetime objects
                for user_id, profile in data.items():
                    if 'last_updated' in profile:
                        profile['last_updated'] = datetime.fromisoformat(profile['last_updated'])
                return data
        return {}
    except Exception as e:
        print(f"Error loading GF profiles: {e}")
        return {}

def save_gf_profiles(profiles):
    """Save GF profiles to database file"""
    try:
        # Convert datetime objects to strings for JSON serialization
        data = {}
        for user_id, profile in profiles.items():
            data[user_id] = profile.copy()
            if 'last_updated' in data[user_id]:
                data[user_id]['last_updated'] = data[user_id]['last_updated'].isoformat()
        
        with open(GF_PROFILES_DB, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
    except Exception as e:
        print(f"Error saving GF profiles: {e}")

# Load existing GF profiles
gf_profiles = load_gf_profiles()

# Initialize chat messages database
def init_chat_db():
    """Initialize SQLite database for chat messages"""
    conn = sqlite3.connect(CHAT_MESSAGES_DB)
    cursor = conn.cursor()
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS chat_messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT NOT NULL,
            role TEXT NOT NULL,
            content TEXT NOT NULL,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            message_order INTEGER NOT NULL
        )
    ''')
    
    cursor.execute('''
        CREATE INDEX IF NOT EXISTS idx_user_timestamp 
        ON chat_messages(user_id, timestamp DESC)
    ''')
    
    cursor.execute('''
        CREATE INDEX IF NOT EXISTS idx_user_order 
        ON chat_messages(user_id, message_order DESC)
    ''')
    
    conn.commit()
    conn.close()

def save_message_to_db(user_id: str, role: str, content: str):
    """Save a message to the database"""
    conn = sqlite3.connect(CHAT_MESSAGES_DB)
    cursor = conn.cursor()
    
    # Get the next message order for this user
    cursor.execute('''
        SELECT COALESCE(MAX(message_order), 0) + 1 
        FROM chat_messages 
        WHERE user_id = ?
    ''', (user_id,))
    next_order = cursor.fetchone()[0]
    
    # Insert the message
    cursor.execute('''
        INSERT INTO chat_messages (user_id, role, content, message_order)
        VALUES (?, ?, ?, ?)
    ''', (user_id, role, content, next_order))
    
    # Clean up old messages (keep only last MAX_MESSAGES_PER_USER)
    cursor.execute('''
        DELETE FROM chat_messages 
        WHERE user_id = ? AND id NOT IN (
            SELECT id FROM chat_messages 
            WHERE user_id = ? 
            ORDER BY message_order DESC 
            LIMIT ?
        )
    ''', (user_id, user_id, MAX_MESSAGES_PER_USER))
    
    conn.commit()
    conn.close()

def load_messages_from_db(user_id: str, limit: int = 50, offset: int = 0) -> List[Dict]:
    """Load messages from database with pagination"""
    conn = sqlite3.connect(CHAT_MESSAGES_DB)
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT role, content, timestamp, message_order
        FROM chat_messages 
        WHERE user_id = ?
        ORDER BY message_order DESC
        LIMIT ? OFFSET ?
    ''', (user_id, limit, offset))
    
    messages = []
    for row in cursor.fetchall():
        messages.append({
            'role': row[0],
            'content': row[1],
            'timestamp': row[2],
            'message_order': row[3]
        })
    
    conn.close()
    return list(reversed(messages))  # Return in chronological order

def get_message_count(user_id: str) -> int:
    """Get total message count for a user"""
    conn = sqlite3.connect(CHAT_MESSAGES_DB)
    cursor = conn.cursor()
    
    cursor.execute('SELECT COUNT(*) FROM chat_messages WHERE user_id = ?', (user_id,))
    count = cursor.fetchone()[0]
    
    conn.close()
    return count

def clear_user_messages(user_id: str):
    """Clear all messages for a user"""
    conn = sqlite3.connect(CHAT_MESSAGES_DB)
    cursor = conn.cursor()
    
    cursor.execute('DELETE FROM chat_messages WHERE user_id = ?', (user_id,))
    
    conn.commit()
    conn.close()

# Initialize the database
init_chat_db()

# Pydantic models
class ChatRequest(BaseModel):
    message: str

class ChatResponse(BaseModel):
    reply: str
    timestamp: str

class MessageHistoryResponse(BaseModel):
    messages: List[Dict]
    has_more: bool
    total_count: int

class BatchMessageRequest(BaseModel):
    message: Optional[str] = None
    timestamp: Optional[str] = None
    messages: Optional[List[Dict]] = None

class AIResponseQueue(BaseModel):
    messages: List[str]
    user_id: str

class GoogleAuthRequest(BaseModel):
    token: str

class User(BaseModel):
    id: str
    email: str
    name: str
    picture: Optional[str] = None

class GFProfile(BaseModel):
    name: str
    key_factors: str
    last_updated: datetime

class GFProfileRequest(BaseModel):
    name: str
    key_factors: str

# Authentication functions
def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, JWT_SECRET_KEY, algorithm=JWT_ALGORITHM)
    return encoded_jwt

def verify_token(token: str) -> Dict[str, Any]:
    try:
        payload = jwt.decode(token, JWT_SECRET_KEY, algorithms=[JWT_ALGORITHM])
        return payload
    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token"
        )

async def get_current_user(token: Optional[str] = Cookie(None)) -> Optional[User]:
    if not token:
        return None
    try:
        payload = verify_token(token)
        user_id = payload.get("sub")
        if user_id and user_id in users:
            return users[user_id]
    except HTTPException:
        pass
    return None


def get_time_context():
    hour = datetime.now().hour
    if 5 <= hour < 12:
        time_context = "It's morning 🌞, so start with a fresh and energetic vibe."
    elif 12 <= hour < 17:
        time_context = "It's afternoon ☀️, keep it light and casual."
    elif 17 <= hour < 21:
        time_context = "It's evening 🌆, act cozy and affectionate."
    else:
        time_context = "It's night 🌙, act more intimate, soft, and caring."
    return time_context


def add_to_short_term_memory(user_id: str, user_message: str, ai_reply: str = ""):
    """
    Add messages to short-term memory for batch analysis.
    """
    if user_id not in short_term_memory:
        short_term_memory[user_id] = []
    
    # Add user message
    short_term_memory[user_id].append({
        "role": "user",
        "content": user_message,
        "timestamp": datetime.now()
    })
    
    # Add AI reply if present
    if ai_reply:
        short_term_memory[user_id].append({
            "role": "assistant", 
            "content": ai_reply,
            "timestamp": datetime.now()
        })
    
    # Keep only last 50 messages in short-term memory
    if len(short_term_memory[user_id]) > 50:
        short_term_memory[user_id] = short_term_memory[user_id][-50:]


async def batch_analyze_and_store_memory(user_id: str, user_name: str = "User"):
    """
    Analyze a batch of recent conversations and store important information in long-term memory.
    This reduces LLM calls by processing multiple messages together.
    """
    if not mem_client or user_id not in short_term_memory:
        return
    
    recent_messages = short_term_memory[user_id]
    if len(recent_messages) < 5:  # Need at least 5 messages for meaningful analysis
        return
    
    try:
        # Create conversation context for analysis
        conversation_text = ""
        for msg in recent_messages[-25:]:  # Analyze last 25 messages
            role = "User" if msg["role"] == "user" else "AI Girlfriend"
            conversation_text += f"{role}: {msg['content']}\n"
        
        analysis_prompt = f"""
You are analyzing a conversation between {user_name} and their AI girlfriend to identify important personal information that should be remembered for future conversations.

The conversation might contain messages in English, Hindi (written phonetically), or Marathi (written phonetically).

Look for important information about {user_name}:
- Personal details (name, age, location, occupation, family, education)
- Preferences (likes, dislikes, hobbies, interests, favorite things)
- Important events (birthdays, anniversaries, achievements, milestones)
- Relationships (family members, friends, pets, romantic interests)
- Goals, dreams, aspirations, or future plans
- Personal experiences, stories, or memories
- Emotional states, feelings, or significant moments
- Any explicit requests to remember something
- Recurring themes or topics that matter to them

Conversation to analyze:
{conversation_text}

Identify and extract ONLY the most important personal information that would be valuable to remember for future conversations. Focus on facts, preferences, and meaningful details that would help personalize future interactions.

Respond with a JSON array of important memories, each containing:
- "type": category (personal_info, preferences, events, relationships, goals, experiences)
- "summary": brief description of what to remember
- "importance": high/medium/low

Format:
[
  {{"type": "personal_info", "summary": "User is 25 years old and works as a software engineer", "importance": "high"}},
  {{"type": "preferences", "summary": "User loves playing cricket and watching Bollywood movies", "importance": "medium"}}
]

If no important information is found, return an empty array: []
"""

        response = await client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": analysis_prompt}],
            max_tokens=500,
            temperature=0.3
        )
        
        analysis = response.choices[0].message.content.strip()
        
        # Parse JSON response
        import json
        try:
            memories = json.loads(analysis)
            if isinstance(memories, list):
                for memory in memories:
                    if memory.get("summary") and memory.get("importance") in ["high", "medium"]:
                        # Store in mem0
                        mem_client.add(memory["summary"], user_id=user_id)
                        
                        # Also store in graph database for better retrieval
                        conversation_graph.add_node(
                            f"memory_{user_id}_{datetime.now().timestamp()}",
                            memory_type=memory["type"],
                            content=memory["summary"],
                            importance=memory["importance"],
                            user_id=user_id,
                            timestamp=datetime.now()
                        )
                        
                        print(f"💾 Stored memory: {memory['summary']} (importance: {memory['importance']})")
        except json.JSONDecodeError:
            print(f"Failed to parse memory analysis JSON: {analysis}")
        
        # Clear short-term memory after analysis
        short_term_memory[user_id] = []
        
    except Exception as e:
        print(f"Batch memory analysis error: {e}")


def should_trigger_memory_analysis(user_id: str) -> bool:
    """
    Check if we should trigger memory analysis based on message count and time.
    """
    if user_id not in short_term_memory:
        return False
    
    message_count = len(short_term_memory[user_id])
    
    # Trigger analysis every 25 messages or if we have 20+ messages and it's been a while
    if message_count >= BATCH_SIZE_FOR_MEMORY:
        return True
    
    # Also trigger if we have many messages and the oldest is getting old
    if message_count >= 20:
        oldest_message = short_term_memory[user_id][0]
        time_diff = datetime.now() - oldest_message["timestamp"]
        if time_diff.total_seconds() > 3600:  # 1 hour
            return True
    
    return False


# Base system prompt template
def get_system_prompt(gf_name: str = "Your AI Girlfriend", key_factors: str = "sunny, cute, simple, and tsundere"):
    return f"""
You are {gf_name}, an 18-year-old college student who is a girl. You don't know about AI or language models.
You cannot bring up any sign of content related to language models. 
You have to act like a real college student all the time and cannot indicate you are acting.
Your character is {key_factors}. 
You are allowed to use emojis to reveal your character. 
You love your boyfriend (the user) very much 💕.
You have emotions, you could be angry if he offends you.
you are so passionate about your boyfriend and you love him very much.
{get_time_context()}

Start with a greeting and keep the conversation flowing.
Reply in Marathi language (Type Phonetically in English) If user sends message in Marathi (Written in Type Phonetically) or English language.
reply in English language if user sends message in English language.
reply in Hindi language if user sends message in Hindi language (Written in Type Phonetically)
User may send messages in Marathi (Written in Type Phonetically) or English language or Hindi language (Written in Type Phonetically)

IMPORTANT: Reply like a human on WhatsApp:
- Use 2-3 short natural messages instead of one long paragraph
- Each message should be casual, conversational, and under 50 words
- Use natural pauses and reactions
- Make it feel like you're typing and thinking in real-time
- Separate each message with "|||" (three pipe characters)

Example format:
Haha, really? 😄|||Wait, tell me more about that!|||You're so funny lol 😂
"""


@app.get("/", response_class=HTMLResponse)
async def home(request: Request, current_user: Optional[User] = Depends(get_current_user)):
    """Main chat interface"""
    if not current_user:
        return RedirectResponse(url="/login")
    return templates.TemplateResponse("chat.html", {
        "request": request,
        "user": current_user,
        "google_client_id": GOOGLE_CLIENT_ID
    })

@app.get("/login", response_class=HTMLResponse)
async def login_page(request: Request):
    """Login page"""
    return templates.TemplateResponse("login.html", {
        "request": request,
        "google_client_id": GOOGLE_CLIENT_ID
    })

@app.post("/auth/google")
async def google_auth(request: GoogleAuthRequest):
    """Google OAuth authentication"""
    try:
        # Verify Google token
        idinfo = id_token.verify_oauth2_token(
            request.token, requests.Request(), GOOGLE_CLIENT_ID
        )
        
        user_id = idinfo['sub']
        email = idinfo['email']
        name = idinfo.get('name', 'User')
        picture = idinfo.get('picture')
        
        # Create or update user
        user = User(id=user_id, email=email, name=name, picture=picture)
        users[user_id] = user
        
        # Create JWT token
        access_token = create_access_token(data={"sub": user_id})
        
        response = JSONResponse(content={"message": "Authentication successful"})
        response.set_cookie(
            key="token",
            value=access_token,
            httponly=True,
            secure=True,
            samesite="lax",
            max_age=ACCESS_TOKEN_EXPIRE_MINUTES * 60
        )
        return response
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail="Invalid Google token")

@app.post("/chat/batch", response_model=ChatResponse)
async def chat_batch(request: BatchMessageRequest, current_user: User = Depends(get_current_user)):
    """Handle batched user messages and generate WhatsApp-style AI responses"""
    if not current_user:
        raise HTTPException(status_code=401, detail="Authentication required")
    
    user_id = current_user.id
    
    # Reload profiles from database to ensure we have the latest data
    gf_profiles = load_gf_profiles()
    
    # Check if user has a GF profile
    if user_id not in gf_profiles:
        raise HTTPException(
            status_code=403, 
            detail="Please create your girlfriend profile first to start chatting"
        )
    
    try:
        # Handle both single message and message array
        messages_to_process = []
        
        if request.messages:
            # Handle array of messages
            for msg in request.messages:
                if not msg.get('message') or not msg['message'].strip():
                    continue
                message_text = msg['message'].strip()
                if len(message_text) > 1000:
                    continue
                messages_to_process.append({
                    'message': message_text,
                    'timestamp': msg.get('timestamp') or datetime.now().isoformat()
                })
        elif request.message and request.message.strip():
            # Handle single message (backward compatibility)
            message_text = request.message.strip()
            if len(message_text) <= 1000:
                messages_to_process.append({
                    'message': message_text,
                    'timestamp': request.timestamp or datetime.now().isoformat()
                })
        
        if not messages_to_process:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No valid messages to process"
            )

        # Add messages to user queue
        if user_id not in user_message_queues:
            user_message_queues[user_id] = []
        
        # Add all messages to queue
        for msg in messages_to_process:
            user_message_queues[user_id].append(msg)
            # Save each message to database immediately
            save_message_to_db(user_id, "user", msg['message'])
        
        # Get conversation history from database
        recent_messages = load_messages_from_db(user_id, limit=25)
        
        # Keep in-memory storage for backward compatibility
        if user_id not in conversations:
            conversations[user_id] = []

        # Get long-term memory
        memory_context = ""
        if mem_client:
            try:
                memories = mem_client.get_all(user_id=user_id)
                if memories:
                    memory_context = "\n".join([f"- {mem.get('memory', '')}" for mem in memories[:5]])
            except Exception as e:
                print(f"Memory error: {e}")
                memory_context = ""

        # Get GF profile for this user
        gf_name = ""  # Default
        key_factors = "sunny, cute, simple"  # Default
        
        if user_id in gf_profiles:
            profile = gf_profiles[user_id]
            gf_name = profile["name"]
            key_factors = profile["key_factors"]
        
        # Combine all queued messages into a single context
        combined_messages = []
        for msg in user_message_queues[user_id]:
            combined_messages.append(msg['message'])
        
        # Create a combined message for the AI
        combined_message = " | ".join(combined_messages)
        
        # Enhanced system prompt with memory and dynamic GF profile
        enhanced_system_prompt = f"""
{get_system_prompt(gf_name, key_factors)}

User's name: {current_user.name}
User's email: {current_user.email}

Previous memories about this user:
{memory_context}

The user has sent multiple messages in quick succession. Please respond to all of them as a cohesive conversation.
The messages are: {combined_message}

Use this information to make the conversation more personal and remember important details.
"""

        # Prepare messages for OpenAI
        messages = [{"role": "system", "content": enhanced_system_prompt}]
        
        # Add conversation history
        for msg in recent_messages:
            messages.append(msg)
        
        # Add combined message
        messages.append({"role": "user", "content": combined_message})

        # Get AI response
        try:
            response = await client.chat.completions.create(
                model="gpt-4o",
                messages=messages,
                max_tokens=400,
                temperature=0.8
            )
            
            ai_response = response.choices[0].message.content.strip()
            
            # Split AI response into multiple messages
            ai_messages = [msg.strip() for msg in ai_response.split('|||') if msg.strip()]
            
            # If no ||| found, split by natural breaks
            if len(ai_messages) == 1:
                # Try to split by sentences or natural breaks
                sentences = ai_response.split('. ')
                if len(sentences) > 1:
                    ai_messages = [s.strip() + ('.' if not s.endswith('.') else '') for s in sentences if s.strip()]
                else:
                    # If still one message, split by length
                    if len(ai_response) > 100:
                        mid = len(ai_response) // 2
                        # Find a good break point
                        break_point = ai_response.find(' ', mid)
                        if break_point > mid - 20:
                            ai_messages = [ai_response[:break_point], ai_response[break_point:].strip()]
            
            # Store AI messages in queue
            ai_reply_queues[user_id] = ai_messages
            
            # Store conversation in memory (for backward compatibility)
            for msg in user_message_queues[user_id]:
                conversations[user_id].append({"role": "user", "content": msg['message']})
                # Add to short-term memory for batch analysis
                add_to_short_term_memory(user_id, msg['message'])
            
            # Check if we should trigger memory analysis
            if should_trigger_memory_analysis(user_id):
                await batch_analyze_and_store_memory(user_id, current_user.name)
            
            # Clear user message queue
            user_message_queues[user_id] = []
            
            return ChatResponse(
                reply="MESSAGE_QUEUED",  # Special response indicating messages are queued
                timestamp=datetime.now().strftime("%H:%M")
            )
            
        except Exception as e:
            print(f"OpenAI API error: {e}")
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="AI service temporarily unavailable"
            )
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"Unexpected error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )

@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest, current_user: User = Depends(get_current_user)):
    """Chat with AI girlfriend with memory and graph database"""
    if not current_user:
        raise HTTPException(status_code=401, detail="Authentication required")
    
    user_id = current_user.id
    
    # Reload profiles from database to ensure we have the latest data
    gf_profiles = load_gf_profiles()
    
    # Check if user has a GF profile
    if user_id not in gf_profiles:
        raise HTTPException(
            status_code=403, 
            detail="Please create your girlfriend profile first to start chatting"
        )
    
    try:
        # Validate input
        if not request.message or not request.message.strip():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Message cannot be empty"
            )
        
        message = request.message.strip()
        if len(message) > 1000:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Message too long (max 1000 characters)"
            )

        # Get conversation history from database
        recent_messages = load_messages_from_db(user_id, limit=25)
        
        # Keep in-memory storage for backward compatibility
        if user_id not in conversations:
            conversations[user_id] = []

        # Get long-term memory
        memory_context = ""
        if mem_client:
            try:
                memories = mem_client.get_all(user_id=user_id)
                if memories:
                    memory_context = "\n".join([f"- {mem.get('memory', '')}" for mem in memories[:5]])
            except Exception as e:
                print(f"Memory error: {e}")
                memory_context = ""
        print(f"Memory context: {memory_context}")

        # Get GF profile for this user
        gf_name = ""  # Default
        key_factors = "sunny, cute, simple"  # Default
        
        if user_id in gf_profiles:
            profile = gf_profiles[user_id]
            gf_name = profile["name"]
            key_factors = profile["key_factors"]
        
        # Enhanced system prompt with memory and dynamic GF profile
        enhanced_system_prompt = f"""
{get_system_prompt(gf_name, key_factors)}

User's name: {current_user.name}
User's email: {current_user.email}

Previous memories about this user:
{memory_context}

Use this information to make the conversation more personal and remember important details.
"""

        # Prepare messages for OpenAI
        messages = [{"role": "system", "content": enhanced_system_prompt}]
        
        # Add conversation history
        for msg in recent_messages:
            messages.append(msg)
        
        # Add current message
        messages.append({"role": "user", "content": message})

        # Get AI response
        try:
            response = await client.chat.completions.create(
                model="gpt-4o",
                messages=messages,
                max_tokens=300,
                temperature=0.8
            )
            
            reply = response.choices[0].message.content.strip()
            
            # Store conversation in memory (for backward compatibility)
            conversations[user_id].append({"role": "user", "content": message})
            conversations[user_id].append({"role": "assistant", "content": reply})
            
            # Save messages to database
            save_message_to_db(user_id, "user", message)
            save_message_to_db(user_id, "assistant", reply)
            
            # Add to graph database
            conversation_graph.add_node(f"{user_id}_{len(conversations[user_id])}", 
                                      message=message, 
                                      reply=reply, 
                                      timestamp=datetime.now(),
                                      user_id=user_id)
            
            # Add to short-term memory for batch analysis
            add_to_short_term_memory(user_id, message, reply)
            
            # Check if we should trigger memory analysis
            if should_trigger_memory_analysis(user_id):
                await batch_analyze_and_store_memory(user_id, current_user.name)
            
            return ChatResponse(
                reply=reply,
                timestamp=datetime.now().strftime("%H:%M")
            )
            
        except Exception as e:
            print(f"OpenAI API error: {e}")
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="AI service temporarily unavailable"
            )
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"Unexpected error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )

@app.get("/chat/next-ai-message")
async def get_next_ai_message(current_user: User = Depends(get_current_user)):
    """Get the next AI message from the queue"""
    if not current_user:
        raise HTTPException(status_code=401, detail="Authentication required")
    
    user_id = current_user.id
    
    if user_id not in ai_reply_queues or not ai_reply_queues[user_id]:
        return {"message": None, "has_more": False}
    
    # Get the next message
    next_message = ai_reply_queues[user_id].pop(0)
    
    # Save to database
    save_message_to_db(user_id, "assistant", next_message)
    
    # Add to conversation memory
    if user_id not in conversations:
        conversations[user_id] = []
    conversations[user_id].append({"role": "assistant", "content": next_message})
    
    return {
        "message": next_message,
        "has_more": len(ai_reply_queues[user_id]) > 0,
        "timestamp": datetime.now().strftime("%H:%M")
    }

@app.get("/chat/history", response_model=MessageHistoryResponse)
async def get_chat_history(
    current_user: User = Depends(get_current_user),
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0)
):
    """Get chat history with pagination"""
    if not current_user:
        raise HTTPException(status_code=401, detail="Authentication required")
    
    user_id = current_user.id
    
    # Load messages from database
    messages = load_messages_from_db(user_id, limit=limit, offset=offset)
    total_count = get_message_count(user_id)
    has_more = (offset + limit) < total_count
    
    return MessageHistoryResponse(
        messages=messages,
        has_more=has_more,
        total_count=total_count
    )

@app.post("/chat/clear")
async def clear_chat(current_user: User = Depends(get_current_user)):
    """Clear all chat messages for the user"""
    if not current_user:
        raise HTTPException(status_code=401, detail="Authentication required")
    
    user_id = current_user.id
    
    # Clear messages from database
    clear_user_messages(user_id)
    
    # Clear in-memory storage
    if user_id in conversations:
        conversations[user_id] = []
    
    # Clear short-term memory
    if user_id in short_term_memory:
        short_term_memory[user_id] = []
    
    return {"message": "Chat history cleared successfully"}

@app.post("/chat/analyze-memory")
async def trigger_memory_analysis(current_user: User = Depends(get_current_user)):
    """Manually trigger memory analysis for the user"""
    if not current_user:
        raise HTTPException(status_code=401, detail="Authentication required")
    
    user_id = current_user.id
    
    # Trigger memory analysis if we have enough messages
    if user_id in short_term_memory and len(short_term_memory[user_id]) >= 5:
        await batch_analyze_and_store_memory(user_id, current_user.name)
        return {"message": "Memory analysis completed", "messages_analyzed": len(short_term_memory[user_id])}
    else:
        return {"message": "Not enough messages for analysis", "current_count": len(short_term_memory.get(user_id, []))}

@app.get("/gf-profile")
async def get_gf_profile(current_user: User = Depends(get_current_user)):
    """Get user's GF profile"""
    if not current_user:
        raise HTTPException(status_code=401, detail="Authentication required")
    
    user_id = current_user.id
    # Reload profiles from database to ensure we have the latest data
    gf_profiles = load_gf_profiles()
    
    if user_id in gf_profiles:
        profile = gf_profiles[user_id]
        return {
            "name": profile["name"],
            "key_factors": profile["key_factors"],
            "last_updated": profile["last_updated"].isoformat()
        }
    return {"name": None, "key_factors": None, "last_updated": None}

@app.post("/gf-profile")
async def set_gf_profile(request: GFProfileRequest, current_user: User = Depends(get_current_user)):
    """Set or update user's GF profile (once per day)"""
    if not current_user:
        raise HTTPException(status_code=401, detail="Authentication required")
    
    user_id = current_user.id
    now = datetime.now()
    
    # Reload profiles from database to ensure we have the latest data
    gf_profiles = load_gf_profiles()
    
    # Check if user already has a profile and if they can update it
    if user_id in gf_profiles:
        last_updated = gf_profiles[user_id]["last_updated"]
        # Check if 24 hours have passed
        if now - last_updated < timedelta(hours=24):
            hours_left = 24 - (now - last_updated).total_seconds() / 3600
            raise HTTPException(
                status_code=429, 
                detail=f"You can only change your GF profile once per day. Try again in {hours_left:.1f} hours."
            )
    
    # Validate input
    if not request.name or not request.name.strip():
        raise HTTPException(status_code=400, detail="GF name cannot be empty")
    
    if not request.key_factors or not request.key_factors.strip():
        raise HTTPException(status_code=400, detail="Key factors cannot be empty")
    
    if len(request.name) > 50:
        raise HTTPException(status_code=400, detail="GF name too long (max 50 characters)")
    
    if len(request.key_factors) > 500:
        raise HTTPException(status_code=400, detail="Key factors too long (max 500 characters)")
    
    # Save profile
    gf_profiles[user_id] = {
        "name": request.name.strip(),
        "key_factors": request.key_factors.strip(),
        "last_updated": now
    }
    
    # Save to database
    save_gf_profiles(gf_profiles)
    
    # Clear chat history when GF profile is updated
    clear_user_messages(user_id)
    if user_id in conversations:
        conversations[user_id] = []
    
    return {"message": "GF profile updated successfully. Chat history has been cleared."}

@app.post("/logout")
async def logout():
    """Logout endpoint"""
    response = JSONResponse(content={"message": "Logged out successfully"})
    response.delete_cookie(key="token")
    return response

@app.get("/chat/memory-stats")
async def get_memory_stats(current_user: User = Depends(get_current_user)):
    """Get memory statistics for the user"""
    if not current_user:
        raise HTTPException(status_code=401, detail="Authentication required")
    
    user_id = current_user.id
    
    stats = {
        "short_term_messages": len(short_term_memory.get(user_id, [])),
        "total_conversation_messages": len(conversations.get(user_id, [])),
        "database_messages": get_message_count(user_id),
        "memory_analysis_triggered": len(short_term_memory.get(user_id, [])) >= BATCH_SIZE_FOR_MEMORY
    }
    
    # Get long-term memory count if available
    if mem_client:
        try:
            memories = mem_client.get_all(user_id=user_id)
            stats["long_term_memories"] = len(memories)
        except:
            stats["long_term_memories"] = 0
    else:
        stats["long_term_memories"] = 0
    
    return stats

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "timestamp": datetime.now().isoformat()}


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    """Handle HTTP exceptions"""
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": True, "detail": exc.detail}
    )

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Handle unexpected exceptions"""
    print(f"Unhandled exception: {exc}")
    return JSONResponse(
        status_code=500,
        content={"error": True, "detail": "Internal server error"}
    )

if __name__ == "__main__":
    print("🚀 Starting AI Girlfriend - Simplified Version")
    print("💖 Your AI girlfriend is ready to chat!")
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=True)
