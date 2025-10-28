# Mother's Friend - Fast MCP Server
## AI-Powered Maternal Health Companion
### NVIDIA Agents for Impact Hackathon

[![Python](https://img.shields.io/badge/Python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.104+-green.svg)](https://fastapi.tiangolo.com/)
[![NVIDIA NIM](https://img.shields.io/badge/NVIDIA-NIM%20Compatible-76B900.svg)](https://www.nvidia.com/)
[![MCP](https://img.shields.io/badge/MCP-Protocol-orange.svg)](https://modelcontextprotocol.io)

---

## 🎯 Project Overview

**Mother's Friend** is an AI-powered postnatal care companion that uses NVIDIA Nemotron and Model Context Protocol (MCP) to provide intelligent, multi-step reasoning for maternal health emergencies in low-resource settings.

### Key Features

✅ **Fast MCP Server** - Production-ready FastAPI microservice  
✅ **Multi-Step Reasoning** - Intelligent tool chain execution  
✅ **4 Healthcare Tools** - send_alert, schedule_visit, get_chw_for_area, get_mother_status  
✅ **Transparent AI** - Complete reasoning trace logging  
✅ **NVIDIA NIM Ready** - Compatible with Nemotron deployment  
✅ **MCP Inspector Support** - Real-time visualization of reasoning  

---

## 🏗️ Architecture

```
Mother (User) → Fast MCP Server (REST API)
                      ↓
              MCP Orchestrator
                      ↓
         Multi-Step Reasoning Engine
                      ↓
    ┌─────────┬──────────┬──────────┐
    ▼         ▼          ▼          ▼
send_alert  schedule  get_chw  get_status
            _visit   _for_area
                      ↓
           Reasoning Traces (JSON/JSONL)
```

---

## 🚀 Quick Start

### Prerequisites

- Python 3.11+
- Node.js (for MCP Inspector)
- pip

### Installation

```bash
# Clone the repository
git clone https://github.com/manjilrawal007/mothers-friend-mcp.git
cd mothers-friend-mcp/maternal-companion

# Install dependencies
pip install -r requirements.txt

# Start the Fast MCP Server
uvicorn backend.fast_mcp_server:app --host 0.0.0.0 --port 8000
```

### Access the API

- **API Documentation**: http://localhost:8000/docs
- **Health Check**: http://localhost:8000/health
- **API Status**: http://localhost:8000/v1/status

---

## 💡 Usage Examples

### Test Emergency Scenario

```bash
curl -X POST http://localhost:8000/v1/agent/process \
  -H "Content-Type: application/json" \
  -d '{
    "user_message": "I have heavy bleeding and feel dizzy",
    "mode": "mock"
  }'
```

**Response includes:**
- Final response with action summary
- Session ID
- Tool calls executed (3-step chain)
- Complete reasoning trace

### View Available Tools

```bash
curl http://localhost:8000/v1/tools
```

---

## 🔧 MCP Inspector Integration

### Setup Inspector

```bash
# Install MCP Inspector
npm install -g @modelcontextprotocol/inspector

# Launch Inspector
npx @modelcontextprotocol/inspector python mcp_server.py
```

**Features:**
- Visual tool exploration
- Real-time reasoning trace
- Step-by-step execution flow
- Tool call results

See [CONNECT_MCP_INSPECTOR.md](CONNECT_MCP_INSPECTOR.md) for detailed instructions.

---

## 📊 Multi-Step Reasoning Example

### Emergency Bleeding Scenario:

```
User: "I have heavy bleeding"
    ↓
Step 1: Detect emergency (Nemotron reasoning)
    ↓
Step 2: Execute get_chw_for_area
    ↓
Step 3: Execute send_alert (SMS via Twilio)
    ↓
Step 4: Execute schedule_visit
    ↓
Result: Complete reasoning trace + Actions taken
```

---

## 🛠️ Tech Stack

- **Backend**: FastAPI, Python 3.11+
- **AI/ML**: NVIDIA Nemotron (via NIM), MCP Protocol
- **Communication**: Twilio (SMS alerts)
- **Data Storage**: CSV (demo), easily replaceable with database
- **Testing**: pytest, curl
- **Documentation**: OpenAPI/Swagger, Markdown

---

## 📁 Project Structure

```
maternal-companion/
├── backend/
│   ├── fast_mcp_server.py      # Main FastAPI server
│   ├── api.py                   # Additional API endpoints
│   ├── twilio_service.py        # Twilio integration
│   └── mcp/
│       ├── orchestrator.py      # Multi-step reasoning engine
│       ├── tools.py             # Tool implementations
│       ├── __init__.py          # Package exports
│       └── README.md            # MCP documentation
├── data/
│   ├── mothers.csv              # Mother registry
│   └── chws.csv                 # Health worker registry
├── mcp_server.py                # Stdio MCP server for Inspector
├── test_mcp.py                  # Unit tests
├── FAST_MCP_SUMMARY.md          # Implementation guide
├── MCP_INSPECTOR_GUIDE.md       # Inspector setup
├── CONNECT_MCP_INSPECTOR.md     # Connection instructions
└── requirements.txt             # Python dependencies
```

---

## 🧪 Testing

### Run Unit Tests

```bash
python test_mcp.py
```

### Test Scenarios

1. **Emergency Bleeding** - 3 tool chain
2. **Fever Alert** - Status check + assignment
3. **Normal Check-in** - Conversational response

All tests include:
- ✅ Multi-step reasoning verification
- ✅ Tool execution validation
- ✅ Reasoning trace structure check

---

## 📚 Documentation

- [**FAST_MCP_SUMMARY.md**](FAST_MCP_SUMMARY.md) - Complete implementation guide
- [**MCP_INSPECTOR_GUIDE.md**](MCP_INSPECTOR_GUIDE.md) - Inspector setup and usage
- [**CONNECT_MCP_INSPECTOR.md**](CONNECT_MCP_INSPECTOR.md) - Connection instructions
- [**backend/mcp/README.md**](backend/mcp/README.md) - MCP layer documentation

---

## 🎯 NVIDIA NIM Integration

### Tool Schemas

All tools follow OpenAI function calling format and are compatible with NVIDIA NIM:

```python
# Get tool schemas
response = requests.get("http://localhost:8000/v1/tools")
tools = response.json()["tools"]

# Pass to Nemotron via NIM
nim_response = requests.post(
    "https://integrate.api.nvidia.com/v1/chat/completions",
    headers={"Authorization": f"Bearer {API_KEY}"},
    json={
        "model": "nvidia/nemotron-4-340b-instruct",
        "messages": [...],
        "tools": tools
    }
)
```

---

## 🌟 Key Highlights for Judges

1. **Multi-Agent Architecture** - Coordinated tool execution
2. **Transparent Reasoning** - Every decision logged and traceable
3. **Production-Ready** - REST API with 10+ endpoints
4. **Extensible** - Easy to add new tools
5. **Real-World Impact** - Reduces maternal mortality in low-resource settings

---

## 🚀 Deployment

### Docker (Recommended)

```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY maternal-companion/ .
CMD ["uvicorn", "backend.fast_mcp_server:app", "--host", "0.0.0.0", "--port", "8000"]
```

### Cloud Platforms

- AWS ECS
- Azure Container Instances
- Google Cloud Run
- Heroku

---

## 📝 License

MIT License - See LICENSE file for details

---

## 👥 Contributors

- **Manjil Rawal** - [@manjilrawal007](https://github.com/manjilrawal007)

Built for NVIDIA Agents for Impact Hackathon 2025

---

## 🤝 Contributing

Contributions welcome! Please feel free to submit a Pull Request.

---

## 📧 Contact

For questions or collaboration:
- GitHub: [@manjilrawal007](https://github.com/manjilrawal007)
- Project: Mother's Friend - Maternal Health AI Companion

---

**Status**: ✅ Production Ready | 🎯 Hackathon Demo Ready | 🚀 NVIDIA NIM Compatible
