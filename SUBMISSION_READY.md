# ✅ Submission Ready - NG12 Cancer Risk Assessor


---

## 📦 What's Included

### Core Application
- ✅ **Part 1**: Risk Assessor with RAG + function calling
- ✅ **Part 2**: Chat Mode with multi-turn conversation support
- ✅ **Web UI**: Tabbed interface (Assessor + Chat)
- ✅ **API**: RESTful endpoints with OpenAPI docs
- ✅ **Docker**: Production-ready containerization

### Documentation
- ✅ **README.md**: Comprehensive setup and usage guide
- ✅ **PROMPTS.md**: System prompts documentation
- ✅ **.env.example**: Configuration template
- ✅ **API Docs**: Auto-generated at `/docs` endpoint

### Scripts & Utilities
- ✅ **ingest_ng12.py**: PDF ingestion pipeline
- ✅ **check_vertex_auth.py**: Authentication verification
- ✅ **check_gemini_access.py**: Gemini API access test
- ✅ **test_chat_guardrail.py**: Chat guardrail validation
- ✅ **run_app.sh**: Smart startup script

---

## 🚀 Quick Start for Reviewers

### 1. Install Dependencies
```bash
cd tech_accessment
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 2. Download NG12 PDF
Visit: https://www.nice.org.uk/guidance/ng12/resources/suspected-cancer-recognition-and-referral-pdf-1837268071621

Save as: `ng12-guidelines.pdf` in project root

### 3. Configure Google Cloud
```bash
# Copy and edit .env
cp .env.example .env
# Set GOOGLE_CLOUD_PROJECT to your project ID

# Set credentials
export GOOGLE_APPLICATION_CREDENTIALS="$(pwd)/your-service-account-key.json"
```

### 4. Ingest Data
```bash
python scripts/ingest_ng12.py ./ng12-guidelines.pdf --reset
```

### 5. Run Application
```bash
./run_app.sh
# Or: uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

### 6. Access
- **Web UI**: http://localhost:8000
- **API Docs**: http://localhost:8000/docs

---

## 🗂️ Repository Structure

```
tech_assessment/
├── app/                        # Application code
│   ├── config.py              # Configuration management
│   ├── main.py                # FastAPI app & routes
│   ├── models.py              # Pydantic models
│   └── services/              # Business logic
│       ├── assessor.py        # Risk assessment (Part 1)
│       ├── chat.py            # Chat with multi-turn (Part 2)
│       ├── llm.py             # Vertex AI Gemini interface
│       ├── patient_store.py   # Patient data access
│       └── rag.py             # RAG retrieval
├── data/
│   └── patients.json          # 10 sample patients
├── scripts/
│   ├── ingest_ng12.py         # PDF → vector DB
│   ├── check_vertex_auth.py   # Auth verification
│   ├── check_gemini_access.py # Gemini access test
│   └── test_chat_guardrail.py # Guardrail tests
├── templates/
│   └── index.html             # Web UI
├── .env.example               # Configuration template
├── .gitignore                 # Git ignore rules
├── Dockerfile                 # Container definition
├── PROMPTS.md                 # Prompts documentation
├── README.md                  # Main documentation
├── requirements.txt           # Python dependencies
├── run_app.sh                 # Startup script
└── Technical_Assessment.pdf   # Original specification
```

---

## ✨ Key Features Implemented

### Part 1: Risk Assessor
- [x] Patient data retrieval via LLM function calling
- [x] RAG-based guideline lookup
- [x] Structured JSON output (decision, reasoning, citations)
- [x] Page-level citations with chunk IDs
- [x] Deterministic assessment (low temperature)

### Part 2: Chat Mode
- [x] Conversational interface over NG12
- [x] Multi-turn conversation with session memory
- [x] Context-aware guardrails
- [x] Follow-up question handling
- [x] Citation generation
- [x] Session management (GET history, DELETE session)

### Additional Features
- [x] Web UI with tabbed interface
- [x] FastAPI with OpenAPI docs
- [x] Docker deployment
- [x] Preflight checks
- [x] Comprehensive error handling
- [x] Persistent vector database

---

## 🧪 Testing

### Automated Tests
```bash
# Authentication
python scripts/check_vertex_auth.py

# Gemini Access
python scripts/check_gemini_access.py

# Chat Guardrails
python scripts/test_chat_guardrail.py
```

### Manual Testing
```bash
# Health
curl http://localhost:8000/health

# Risk Assessment
curl -X POST http://localhost:8000/api/assess \
  -H 'Content-Type: application/json' \
  -d '{"patient_id":"PT-101"}'

# Chat
curl -X POST http://localhost:8000/chat \
  -H 'Content-Type: application/json' \
  -d '{"session_id":"test","message":"What are lung cancer symptoms?"}'
```

---

## 📋 Requirements Checklist

### Technical Stack
- [x] **LLM**: Google Vertex AI Gemini 2.0 Flash
- [x] **Embeddings**: sentence-transformers/all-MiniLM-L6-v2 (local)
- [x] **Vector DB**: ChromaDB (persistent)
- [x] **Backend**: FastAPI
- [x] **Deployment**: Docker

### Part 1 Requirements
- [x] Function calling for patient retrieval
- [x] RAG pipeline with NG12 guidelines
- [x] JSON output: `{decision, reasoning, citations[]}`
- [x] Citations include: source, page, chunk_id, excerpt
- [x] Minimal UI (Assessor tab)
- [x] 10 patient records

### Part 2 Requirements
- [x] POST `/chat` endpoint
- [x] GET `/chat/{session_id}/history`
- [x] DELETE `/chat/{session_id}`
- [x] Conversation memory (6 turns)
- [x] Grounding & guardrails
- [x] Multi-turn support (follow-up questions)
- [x] Citation format maintained
- [x] UI tab for chat

### Documentation
- [x] README.md with setup instructions
- [x] PROMPTS.md with system prompts
- [x] .env.example configuration template
- [x] Code comments and docstrings
- [x] API documentation (auto-generated)

---

## 🎯 Implementation Highlights

### Architecture Decisions

**Why Gemini 2.0 Flash?**
- Fastest model in Gemini family
- Currently in experimental preview (free)
- Sufficient quality for clinical decision support
- Will update to stable version when available

**Why Local Embeddings?**
- `sentence-transformers/all-MiniLM-L6-v2` is fast and lightweight
- No external API calls for embedding
- Fully offline RAG pipeline
- Cost-effective for production

**Why ChromaDB?**
- Simple, persistent vector database
- No server required
- Perfect for local deployment
- Easy Docker integration

### Multi-Turn Chat Implementation

The chat guardrail supports multi-turn conversations by:
1. Checking current message for clinical keywords
2. Checking last 3 user messages for clinical context
3. Allowing follow-ups if session has clinical history
4. Delegating final refusal to LLM for edge cases

This enables natural conversations:
```
User: "What triggers urgent lung cancer referral?"
Bot: [Answer with citations]
User: "What about if the patient is under 40?"  ← No clinical keywords
Bot: [Answer using session context]  ← Works because session is clinical
```

---

## 🔧 Configuration

### Current Settings (.env)
```bash
GOOGLE_CLOUD_PROJECT=ng12-cancer-assessor-486716
GOOGLE_CLOUD_LOCATION=us-central1
VERTEX_MODEL_NAME=gemini-2.0-flash-exp
RAG_TOP_K=5
CHAT_HISTORY_TURNS=6
TEMPERATURE_ASSESSOR=0.1
TEMPERATURE_CHAT=0.2
```

### Optimizations Applied
- Low temperature (0.1) for assessor → deterministic clinical decisions
- Moderate temperature (0.2) for chat → natural conversation
- Top-K=5 for RAG → balance between context and token usage
- 6 conversation turns → sufficient context without excessive tokens

---

## 📊 Performance

**Typical Response Times:**
- Health check: < 10ms
- Risk assessment: 2-5 seconds (Gemini API call)
- Chat query: 2-5 seconds (RAG + Gemini API)
- Vector search: < 100ms

**Token Usage (Approximate):**
- Risk assessment: 500-1500 tokens
- Chat query: 400-1200 tokens
- Cost: ~$0.01 per 10 assessments (after preview period)

---

## 🛡️ Security & Best Practices

### Implemented
- ✅ Service account authentication (not API keys)
- ✅ Environment variables for secrets (.env not committed)
- ✅ Guardrails for chat (clinical topic filtering)
- ✅ Input validation with Pydantic
- ✅ Error handling with proper HTTP status codes
- ✅ CORS enabled for web UI
- ✅ .gitignore prevents committing credentials

### Production Recommendations
- Use managed vector database (Pinecone, Weaviate)
- Add rate limiting (e.g., slowapi)
- Implement user authentication
- Add logging and monitoring
- Use secrets manager for credentials
- Enable HTTPS
- Add session expiry for chat

---

## 📦 Dependencies

**Core:**
- fastapi==0.115.6
- uvicorn[standard]==0.34.0
- google-cloud-aiplatform==1.73.0
- chromadb==0.5.20
- sentence-transformers==3.3.1

**Full list:** See `requirements.txt`

---

## 🎓 Learning Resources

**Vertex AI Gemini:**
- https://cloud.google.com/vertex-ai/generative-ai/docs/model-reference/gemini

**ChromaDB:**
- https://docs.trychroma.com/

**FastAPI:**
- https://fastapi.tiangolo.com/

**NG12 Guidelines:**
- https://www.nice.org.uk/guidance/ng12

---

## 📝 Notes for Reviewers

### Key Files to Review
1. **`app/services/assessor.py`** - Risk assessment logic (Part 1)
2. **`app/services/chat.py`** - Chat with multi-turn (Part 2)
3. **`app/services/rag.py`** - RAG implementation
4. **`PROMPTS.md`** - System prompts
5. **`templates/index.html`** - Web UI

### Testing Recommendations
1. Start with health check
2. Test risk assessment with PT-101 to PT-110
3. Test chat with various clinical questions
4. Try multi-turn conversation (follow-up questions)
5. Test guardrails (non-clinical questions should be refused)

### Known Limitations
- In-memory session storage (not persistent across restarts)
- No user authentication
- No rate limiting
- Gemini 2.0 Flash is experimental (may change)

---

## ✅ Submission Checklist

- [x] Code is clean and well-documented
- [x] All required features implemented
- [x] Tests pass
- [x] README.md is comprehensive
- [x] PROMPTS.md documents system prompts
- [x] .gitignore prevents committing secrets
- [x] .env.example provides configuration template
- [x] Docker deployment works
- [x] Web UI is functional
- [x] API documentation is available

---

**Repository Status: Ready for Submission** ✅

**Last Updated: February 7, 2026**
