"""
FastAPI service exposing Twilio-backed messaging helpers.

Run with:
    uvicorn backend.api:app --reload --port 8080
"""

from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel

from .twilio_service import (
    TwilioConfigError,
    initiate_call,
    send_sms,
)
from .mcp import process_agent_message


class SMSRequest(BaseModel):
    to: str
    body: str
    from_number: str | None = None
    messaging_service_sid: str | None = None


class SMSResponse(BaseModel):
    sid: str


class VoiceRequest(BaseModel):
    to: str
    from_number: str | None = None
    twiml_url: str | None = None
    twiml: str | None = None


class VoiceResponse(BaseModel):
    sid: str


app = FastAPI(title="Maternal Companion Backend", version="0.1.0")


@app.get("/healthz")
def healthcheck():
    return {"status": "ok"}


@app.post("/notify/sms", response_model=SMSResponse, status_code=status.HTTP_202_ACCEPTED)
def notify_sms(payload: SMSRequest):
    try:
        sid = send_sms(
            to=payload.to,
            body=payload.body,
            from_number=payload.from_number,
            messaging_service_sid=payload.messaging_service_sid,
        )
    except TwilioConfigError as exc:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc
    return SMSResponse(sid=sid)


@app.post("/notify/voice", response_model=VoiceResponse, status_code=status.HTTP_202_ACCEPTED)
def notify_voice(payload: VoiceRequest):
    try:
        sid = initiate_call(
            to=payload.to,
            from_number=payload.from_number,
            twiml_url=payload.twiml_url,
            twiml=payload.twiml,
        )
    except TwilioConfigError as exc:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc
    return VoiceResponse(sid=sid)


class MCPRequest(BaseModel):
    user_message: str
    mode: str | None = "mock"  # "mock" or "real"
    max_iterations: int | None = 5


class MCPResponse(BaseModel):
    final_response: str
    session_id: str
    tool_calls: list[dict]
    reasoning: dict


@app.post("/mcp/process", response_model=MCPResponse)
def mcp_process(payload: MCPRequest):
    """Process a user message through the MCP reasoning loop.
    
    This endpoint demonstrates multi-agent reasoning:
    1. Receives message from mother
    2. Runs Nemotron reasoning (mocked for demo)
    3. Executes tool calls in sequence (e.g., send_alert, schedule_visit)
    4. Returns detailed reasoning trace for explainability
    
    Args:
        user_message: The message from the mother (e.g., "I have heavy bleeding")
        mode: "mock" (default) or "real" - controls whether to actually call Twilio
        max_iterations: Maximum number of reasoning steps (default: 5)
    
    Returns:
        Comprehensive response with final message, tool execution results, and
        transparent reasoning trace showing how the agent made decisions.
    """
    result = process_agent_message(
        user_message=payload.user_message,
        mode=payload.mode or "mock",
        max_iterations=payload.max_iterations or 5
    )
    return MCPResponse(**result)


@app.get("/mcp/tools")
def get_tools():
    """Get list of available MCP tools with their schemas.
    
    This endpoint returns the JSON schemas for all tools that can be called
    by the Nemotron agent, following OpenAI function calling format.
    """
    from .mcp import get_available_tools
    return {"tools": get_available_tools()}


@app.get("/mcp/example")
def mcp_example():
    """Get example requests and responses for testing the MCP system."""
    return {
        "examples": [
            {
                "name": "Emergency - Heavy Bleeding",
                "request": {
                    "user_message": "I have heavy bleeding and feel dizzy",
                    "mode": "mock"
                },
                "expected_actions": [
                    "get_chw_for_area (find nearest health worker)",
                    "send_alert (send urgent SMS)",
                    "schedule_visit (schedule emergency visit)"
                ]
            },
            {
                "name": "Fever Alert",
                "request": {
                    "user_message": "I have a fever and headache",
                    "mode": "mock"
                },
                "expected_actions": [
                    "get_mother_status (check registry)",
                    "get_chw_for_area (assign CHW)",
                    "schedule_visit (schedule visit)"
                ]
            },
            {
                "name": "Normal Check-in",
                "request": {
                    "user_message": "Baby is feeding well and sleeping",
                    "mode": "mock"
                },
                "expected_actions": [
                    "No tools called - routine follow-up response"
                ]
            }
        ]
    }
