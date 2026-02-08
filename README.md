# NG12 Cancer Risk Assessor

A production-ready Clinical Decision Support Agent built with Google Vertex AI Gemini, implementing intelligent risk assessment and conversational querying of NICE NG12 clinical guidelines.

## Overview

This application provides two core functionalities:
1. **Risk Assessor** (Part 1) - Analyzes patient symptoms against NG12 guidelines to determine cancer risk
2. **Chat Mode** (Part 2) - Conversational interface for querying NG12 clinical guidelines with multi-turn support

### Tech Stack

- **LLM**: Google Vertex AI Gemini 2.0 Flash
- **Embeddings**: sentence-transformers/all-MiniLM-L6-v2 (local)
- **Vector Database**: ChromaDB (persistent)
- **Backend**: FastAPI
- **Deployment**: Docker (optional)

---

## Quick Start

### Prerequisites

- **Python**: 3.11 or higher
- **Google Cloud**: Project with Vertex AI API enabled and billing configured
- **NG12 PDF**: Download the NICE NG12 clinical guidelines (instructions below)

### Installation

```bash
# 1. Clone or navigate to repository
cd tech_accessment

# 2. Create virtual environment
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Download NG12 PDF
# Visit: https://www.nice.org.uk/guidance/ng12/resources/suspected-cancer-recognition-and-referral-pdf-1837268071621
# Save as: ng12-guidelines.pdf in project root

# 5. Set up environment variables
cp .env.example .env
# Edit .env with your Google Cloud project ID

# 6. Set Google Cloud credentials
export GOOGLE_APPLICATION_CREDENTIALS="$(pwd)/your-service-account-key.json"

# 7. Ingest NG12 guidelines into vector database
python scripts/ingest_ng12.py ./ng12-guidelines.pdf --reset

# 8. Start the server
./run_app.sh
# Or: uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

### Access the Application

- **Web UI**: http://localhost:8000
- **API Docs**: http://localhost:8000/docs
- **Health Check**: http://localhost:8000/health

---

## Google Cloud Setup

### 1. Create Google Cloud Project

```bash
# Visit Google Cloud Console
https://console.cloud.google.com

# Create new project or select existing one
# Note your PROJECT_ID (e.g., my-ng12-project-123456)
```

### 2. Enable Required APIs

```bash
# Enable Vertex AI API
gcloud services enable aiplatform.googleapis.com --project=YOUR_PROJECT_ID

# Or visit:
https://console.cloud.google.com/apis/library/aiplatform.googleapis.com
```

### 3. Enable Billing

Ensure billing is enabled for your project. New users receive $300 in free credits.

https://console.cloud.google.com/billing

### 4. Create Service Account

```bash
# Via gcloud CLI
gcloud iam service-accounts create ng12-assessor \
    --display-name="NG12 Cancer Assessor" \
    --project=YOUR_PROJECT_ID

# Grant Vertex AI User role
gcloud projects add-iam-policy-binding YOUR_PROJECT_ID \
    --member="serviceAccount:ng12-assessor@YOUR_PROJECT_ID.iam.gserviceaccount.com" \
    --role="roles/aiplatform.user"

# Create and download JSON key
gcloud iam service-accounts keys create ./gcp-key.json \
    --iam-account=ng12-assessor@YOUR_PROJECT_ID.iam.gserviceaccount.com
```

**Or via Console:**
1. Go to: https://console.cloud.google.com/iam-admin/serviceaccounts
2. Click "CREATE SERVICE ACCOUNT"
3. Name: `ng12-assessor`
4. Role: Select "Vertex AI User"
5. Create JSON key and download

### 5. Configure Environment

Edit `.env` file:

```bash
GOOGLE_CLOUD_PROJECT=your-project-id-here
GOOGLE_CLOUD_LOCATION=us-central1
VERTEX_MODEL_NAME=gemini-2.0-flash-exp
```

Set credentials:

```bash
export GOOGLE_APPLICATION_CREDENTIALS="$(pwd)/gcp-key.json"
```

---

## Configuration

### Environment Variables

Copy `.env.example` to `.env` and configure:

```bash
# Required
GOOGLE_CLOUD_PROJECT=your-project-id        # Your GCP project ID
GOOGLE_CLOUD_LOCATION=us-central1           # Vertex AI region
VERTEX_MODEL_NAME=gemini-2.0-flash-exp      # Gemini model

# Optional (defaults shown)
CHROMA_PERSIST_DIR=./chroma_db              # Vector DB location
CHROMA_COLLECTION_NAME=ng12_guidelines      # Collection name
PATIENTS_FILE=./data/patients.json          # Patient data
RAG_TOP_K=5                                 # Retrieved documents
CHAT_HISTORY_TURNS=6                        # Conversation memory
TEMPERATURE_ASSESSOR=0.1                    # LLM temp for assessor
TEMPERATURE_CHAT=0.2                        # LLM temp for chat
```

### Model Selection

The application uses **Gemini 2.0 Flash (Experimental)** for optimal balance of speed and quality. Alternative models:

- `gemini-2.0-flash-exp` - Current (fastest, recommended)
- `gemini-1.5-flash` - Stable alternative
- `gemini-1.5-pro` - Higher quality, slower

---

## Usage

### Web Interface

1. **Open browser**: http://localhost:8000

2. **Assessor Tab**:
   - Select patient ID (PT-101 to PT-110)
   - Click "Assess Risk"
   - View decision, reasoning, and NG12 citations

3. **Chat Tab**:
   - Enter clinical question about NG12 guidelines
   - Supports multi-turn conversations
   - Provides citations with page numbers

### API Endpoints

#### Health Check

```bash
curl http://localhost:8000/health
```

Response:
```json
{
  "status": "ok",
  "chroma_path": "/path/to/chroma_db",
  "patients_count": 10
}
```

#### Risk Assessment

```bash
curl -X POST http://localhost:8000/api/assess \
  -H 'Content-Type: application/json' \
  -d '{"patient_id": "PT-101"}'
```

Response:
```json
{
  "decision": "Urgent Investigation",
  "reasoning": "Patient presents with unexplained fatigue...",
  "citations": [
    {
      "source": "NG12",
      "page": 15,
      "chunk_id": "ng12_0015_01",
      "excerpt": "Relevant guideline text..."
    }
  ]
}
```

#### Chat Query

```bash
curl -X POST http://localhost:8000/chat \
  -H 'Content-Type: application/json' \
  -d '{
    "session_id": "session-1",
    "message": "What symptoms trigger urgent lung cancer referral?"
  }'
```

Response:
```json
{
  "session_id": "session-1",
  "answer": "According to NG12 guidelines...",
  "citations": [
    {
      "source": "NG12",
      "page": 8,
      "chunk_id": "ng12_0008_02",
      "excerpt": "Relevant text..."
    }
  ],
  "refused": false
}
```

#### Chat Follow-up (Multi-turn)

```bash
# Same session_id maintains conversation context
curl -X POST http://localhost:8000/chat \
  -H 'Content-Type: application/json' \
  -d '{
    "session_id": "session-1",
    "message": "What about if the patient is under 40?"
  }'
```

#### Get Chat History

```bash
curl http://localhost:8000/chat/session-1/history
```

#### Clear Chat Session

```bash
curl -X DELETE http://localhost:8000/chat/session-1
```

---

## Docker Deployment

### Build Image

```bash
docker build -t ng12-assessor .
```

### Run Container

```bash
# Prerequisites: Vector database must be built first
python scripts/ingest_ng12.py ./ng12-guidelines.pdf --reset

# Run container
docker run --rm -p 8000:8000 \
  -e GOOGLE_CLOUD_PROJECT=your-project-id \
  -e GOOGLE_CLOUD_LOCATION=us-central1 \
  -e VERTEX_MODEL_NAME=gemini-2.0-flash-exp \
  -e GOOGLE_APPLICATION_CREDENTIALS=/secrets/key.json \
  -v /path/to/your-key.json:/secrets/key.json:ro \
  -v $(pwd)/chroma_db:/app/chroma_db \
  ng12-assessor
```

### Using .env file

```bash
docker run --rm -p 8000:8000 \
  --env-file .env \
  -e GOOGLE_APPLICATION_CREDENTIALS=/secrets/key.json \
  -v /path/to/your-key.json:/secrets/key.json:ro \
  -v $(pwd)/chroma_db:/app/chroma_db \
  ng12-assessor
```

---

## Project Structure

```
.
├── app/
│   ├── config.py              # Configuration management
│   ├── main.py                # FastAPI application & routes
│   ├── models.py              # Pydantic models for API
│   └── services/
│       ├── assessor.py        # Risk assessment logic (Part 1)
│       ├── chat.py            # Chat service with multi-turn (Part 2)
│       ├── llm.py             # Vertex AI Gemini interface
│       ├── patient_store.py   # Patient data management
│       └── rag.py             # RAG retrieval logic
├── data/
│   └── patients.json          # Sample patient records (10 patients)
├── scripts/
│   ├── ingest_ng12.py         # PDF ingestion script
│   ├── check_vertex_auth.py   # Preflight authentication check
│   ├── check_gemini_access.py # Verify Gemini API access
│   └── test_chat_guardrail.py # Chat guardrail tests
├── templates/
│   └── index.html             # Web UI (Assessor + Chat tabs)
├── chroma_db/                 # Vector database (generated)
├── .env                       # Environment variables (create from .env.example)
├── .env.example               # Environment template
├── .gitignore                 # Git ignore rules
├── .dockerignore              # Docker ignore rules
├── Dockerfile                 # Docker configuration
├── PROMPTS.md                 # System prompts documentation
├── README.md                  # This file
├── requirements.txt           # Python dependencies
├── run_app.sh                 # Application startup script
└── ng12-guidelines.pdf        # NG12 PDF (download separately)
```

---

## Testing

### Verify Authentication

```bash
python scripts/check_vertex_auth.py
```

Expected: All checks should pass ✅

### Verify Gemini Access

```bash
export GOOGLE_APPLICATION_CREDENTIALS="$(pwd)/your-key.json"
python scripts/check_gemini_access.py
```

Expected: `✅ SUCCESS! Gemini access is working!`

### Test Chat Guardrail

```bash
python scripts/test_chat_guardrail.py
```

Expected: All 6 tests passing

### Test Endpoints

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

## Troubleshooting

### Issue: "GOOGLE_CLOUD_PROJECT not set"

**Solution**: Create `.env` file from `.env.example` and configure:

```bash
cp .env.example .env
# Edit GOOGLE_CLOUD_PROJECT in .env
```

### Issue: "Authentication failed"

**Solution**: Set `GOOGLE_APPLICATION_CREDENTIALS`:

```bash
export GOOGLE_APPLICATION_CREDENTIALS="$(pwd)/your-service-account-key.json"
python scripts/check_vertex_auth.py
```

### Issue: "404 Publisher Model not found"

**Solution**: Verify model name in `.env`:

```bash
VERTEX_MODEL_NAME=gemini-2.0-flash-exp
```

If still failing, try alternative models:
- `gemini-1.5-flash`
- `gemini-1.5-pro`

### Issue: "Collection not found"

**Solution**: Re-run ingestion:

```bash
python scripts/ingest_ng12.py ./ng12-guidelines.pdf --reset
```

### Issue: Port 8000 already in use

**Solution**: Use different port:

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8080 --reload
```

Or kill existing process:

```bash
lsof -ti:8000 | xargs kill -9
```

---

## Sample Patients

The application includes 10 sample patients for testing:

| ID | Symptoms |
|----|----------|
| PT-101 | Unexplained fatigue |
| PT-102 | Persistent cough |
| PT-103 | Weight loss |
| PT-104 | Abdominal pain |
| PT-105 | Breast lump |
| PT-106 | Rectal bleeding |
| PT-107 | Hemoptysis (coughing blood) |
| PT-108 | Hoarseness |
| PT-109 | Dysphagia (difficulty swallowing) |
| PT-110 | Hematuria (blood in urine) |

---

## Features

### Part 1: Risk Assessor

- ✅ Patient data retrieval via LLM function calling
- ✅ RAG-based guideline lookup with ChromaDB
- ✅ Structured JSON output (decision, reasoning, citations)
- ✅ Page-level citation tracking with chunk IDs
- ✅ Low temperature (0.1) for deterministic assessment

### Part 2: Chat Mode

- ✅ Conversational interface over NG12 guidelines
- ✅ Multi-turn conversation support with session memory
- ✅ Context-aware guardrails (clinical topic filtering)
- ✅ Follow-up question handling ("What about under 40?")
- ✅ Citation generation with source references
- ✅ Session management (history, clear)

### Additional Features

- ✅ Web UI with tabbed interface (Assessor + Chat)
- ✅ FastAPI with automatic OpenAPI docs
- ✅ Docker deployment support
- ✅ Preflight authentication checks
- ✅ Comprehensive error handling
- ✅ Persistent vector database

---

## Architecture

### RAG Pipeline

1. **Ingestion** (`scripts/ingest_ng12.py`):
   - Extracts text from NG12 PDF
   - Chunks text (500 chars, 100 overlap)
   - Generates embeddings (sentence-transformers)
   - Stores in ChromaDB with metadata

2. **Retrieval** (`app/services/rag.py`):
   - Semantic search over embedded chunks
   - Returns top-k relevant passages
   - Includes page numbers and chunk IDs

3. **Generation** (`app/services/llm.py`):
   - Constructs prompts with retrieved context
   - Calls Vertex AI Gemini
   - Extracts structured output with citations

### Multi-Turn Chat

- Session-based conversation history (in-memory)
- Last 6 turns maintained per session
- Context-aware guardrails check:
  1. Current message for clinical keywords
  2. Previous 3 user messages for clinical context
  3. Allows follow-ups if session has clinical history

---

## Cost Estimation

Using Gemini 2.0 Flash (Experimental):
- **Free Tier**: Currently in experimental preview (free)
- **After GA**: ~$0.01 per 1000 tokens
- **Estimated**: <$5/month for testing

Vertex AI Pricing: https://cloud.google.com/vertex-ai/pricing

---

## License

This is a technical assessment project. See `Technical_Assessment.pdf` for specification details.

---

## Documentation

- **PROMPTS.md** - System prompt documentation for assessor and chat
- **API Docs** - http://localhost:8000/docs (when server running)
- **Technical Spec** - See `Technical_Assessment.pdf`

---

## Support

For issues or questions:
1. Check troubleshooting section above
2. Verify authentication: `python scripts/check_vertex_auth.py`
3. Test Gemini access: `python scripts/check_gemini_access.py`
4. Review logs in terminal where server is running

---

**Built with love using Vertex AI Gemini and FastAPI**
