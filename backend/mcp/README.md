# MCP (Model Context Protocol) Layer Documentation

## Overview

The MCP layer is the core orchestration system for Mother's Friend that connects NVIDIA Nemotron's reasoning capabilities to real-world actions through tool calling and execution.

## Architecture

```
User Message
    ↓
[Nemotron Reasoning - via NIM]
    ↓
[MCP Orchestrator]
    ↓
├── Detects tool calls in Nemotron output
├── Executes tools (send_alert, schedule_visit, etc.)
├── Maintains reasoning trace
└── Returns result + full trace to user
```

## Key Features

### 1. Multi-Step Tool Calling
The orchestrator supports chaining multiple tool calls in sequence:
- **Emergency scenario**: Get CHW → Send Alert → Schedule Visit
- **Fever scenario**: Check Status → Assign CHW → Schedule Visit

### 2. Transparent Reasoning Logs
All decisions are logged in both JSON and JSONL formats:
- `data/reasoning_log.json` - Full session logs with all details
- `data/reasoning_log.jsonl` - Line-delimited format for streaming analysis

### 3. Mock and Real Modes
- **Mock Mode**: Simulates tool execution without calling external APIs (Twilio)
- **Real Mode**: Executes actual tool calls (sends SMS, updates database)

### 4. Error Handling
Graceful error recovery with detailed error logging in reasoning trace.

## Available Tools

### 1. `send_alert(mother_id, message, mode)`
Sends an SMS alert to a mother via Twilio.

**Schema:**
```json
{
  "name": "send_alert",
  "description": "Send an SMS alert to a mother by id",
  "parameters": {
    "type": "object",
    "properties": {
      "mother_id": {"type": "string"},
      "message": {"type": "string"},
      "mode": {"type": "string", "enum": ["mock", "real"]}
    },
    "required": ["mother_id", "message"]
  }
}
```

### 2. `schedule_visit(mother_id, chw_id)`
Schedules a community health worker visit.

**Schema:**
```json
{
  "name": "schedule_visit",
  "description": "Schedule a CHW visit for a mother",
  "parameters": {
    "type": "object",
    "properties": {
      "mother_id": {"type": "string"},
      "chw_id": {"type": "string"}
    },
    "required": ["mother_id", "chw_id"]
  }
}
```

### 3. `get_chw_for_area(area)`
Finds the nearest community health worker for an area.

**Schema:**
```json
{
  "name": "get_chw_for_area",
  "description": "Return nearest community health worker for an area",
  "parameters": {
    "type": "object",
    "properties": {
      "area": {"type": "string"}
    },
    "required": ["area"]
  }
}
```

### 4. `get_mother_status(mother_id)`
Retrieves a mother's registry record.

**Schema:**
```json
{
  "name": "get_mother_status",
  "description": "Return the registry record for a mother",
  "parameters": {
    "type": "object",
    "properties": {
      "mother_id": {"type": "string"}
    },
    "required": ["mother_id"]
  }
}
```

## Usage Examples

### Basic Usage (Python)

```python
from backend.mcp import process_agent_message

# Process a message with mock mode
result = process_agent_message(
    user_message="I have heavy bleeding",
    mode="mock",
    max_iterations=5
)

print(result["final_response"])
print(result["tool_calls"])
print(result["reasoning"])
```

### API Usage (HTTP)

```bash
# Test the MCP endpoint
curl -X POST http://localhost:8080/mcp/process \
  -H "Content-Type: application/json" \
  -d '{
    "user_message": "I have heavy bleeding and feel dizzy",
    "mode": "mock"
  }'
```

### Get Available Tools

```python
from backend.mcp import get_available_tools

tools = get_available_tools()
# Returns list of tool schemas for Nemotron prompt
```

## Reasoning Trace Format

Each session produces a comprehensive trace:

```json
{
  "session_id": "session_1698522345.123",
  "timestamp": "2025-10-28T18:30:45.123456",
  "user_message": "I have heavy bleeding",
  "mode": "mock",
  "iterations": 3,
  "reasoning_steps": [
    {
      "step": 0,
      "action": "received_message",
      "timestamp": "2025-10-28T18:30:45.123456",
      "detail": "I have heavy bleeding"
    },
    {
      "step": 1,
      "action": "nemotron_reasoning",
      "timestamp": "2025-10-28T18:30:45.234567",
      "thought": "Detecting heavy bleeding - this is a medical emergency...",
      "detail": {...}
    },
    {
      "step": 1.5,
      "action": "tool_call_detected",
      "timestamp": "2025-10-28T18:30:45.345678",
      "tool": "get_chw_for_area",
      "arguments": {"area": "local"}
    },
    {
      "step": 2,
      "action": "tool_executed",
      "timestamp": "2025-10-28T18:30:45.456789",
      "tool": "get_chw_for_area",
      "arguments": {"area": "local"},
      "result": {"ok": true, "chw": {...}},
      "success": true
    }
  ],
  "tool_calls": [
    {
      "tool": "get_chw_for_area",
      "arguments": {"area": "local"},
      "result": {"ok": true, "chw": {...}},
      "success": true
    },
    {
      "tool": "send_alert",
      "arguments": {...},
      "result": {...},
      "success": true
    },
    {
      "tool": "schedule_visit",
      "arguments": {...},
      "result": {...},
      "success": true
    }
  ],
  "final_response": "Alert sent. Emergency visit scheduled.",
  "accumulated_context": "..."
}
```

## Integration with Nemotron

### Real Nemotron Integration

In production, replace the mock responses with actual Nemotron API calls:

```python
import requests

def call_nemotron(user_message: str, tools: list, context: str) -> dict:
    """Call NVIDIA NIM API with Nemotron model."""
    response = requests.post(
        "https://integrate.api.nvidia.com/v1/chat/completions",
        headers={
            "Authorization": f"Bearer {API_KEY}",
            "Content-Type": "application/json"
        },
        json={
            "model": "nvidia/nemotron-4-340b-instruct",
            "messages": [
                {"role": "system", "content": "You are a maternal health assistant..."},
                {"role": "user", "content": user_message}
            ],
            "tools": tools,
            "tool_choice": "auto"
        }
    )
    return response.json()

# Use in orchestrator
result = process_agent_message(
    user_message="I have bleeding",
    nemotron_response=call_nemotron(user_message, get_available_tools(), "")
)
```

## Testing

### Unit Tests

```python
def test_bleeding_scenario():
    result = process_agent_message(
        user_message="I have heavy bleeding",
        mode="mock"
    )
    
    assert len(result["tool_calls"]) == 3
    assert result["tool_calls"][0]["tool"] == "get_chw_for_area"
    assert result["tool_calls"][1]["tool"] == "send_alert"
    assert result["tool_calls"][2]["tool"] == "schedule_visit"

def test_normal_scenario():
    result = process_agent_message(
        user_message="Baby is feeding well",
        mode="mock"
    )
    
    assert len(result["tool_calls"]) == 0
```

### API Testing

```bash
# Get example scenarios
curl http://localhost:8080/mcp/example

# Test emergency scenario
curl -X POST http://localhost:8080/mcp/process \
  -H "Content-Type: application/json" \
  -d '{"user_message": "I have heavy bleeding and feel dizzy", "mode": "mock"}'
```

## File Structure

```
backend/mcp/
├── __init__.py          # Package exports
├── orchestrator.py      # Core MCP reasoning loop
├── tools.py            # Tool definitions and implementations
└── README.md           # This file

data/
├── reasoning_log.json   # Full reasoning traces (JSON)
├── reasoning_log.jsonl  # Reasoning traces (JSONL format)
├── visits.csv          # Scheduled visits log
├── mothers.csv         # Mother registry
└── chws.csv            # Community health worker registry
```

## Design Principles

1. **Explainability First**: Every decision is logged and traceable
2. **Modularity**: Tools can be added/removed without changing core logic
3. **Safety**: Mock mode prevents accidental API calls during testing
4. **Scalability**: JSONL format supports streaming and large-scale analysis
5. **Error Resilience**: Graceful handling of tool failures

## Future Enhancements

- [ ] Support for parallel tool execution
- [ ] Retry logic for failed tool calls
- [ ]
