"""Fast MCP Server - FastAPI microservice exposing MCP layer via HTTP.

This server implements the Model Context Protocol (MCP) as a REST API,
making it compatible with NVIDIA NIM and containerized deployments.

Architecture:
- FastAPI for HTTP interface
- MCP orchestrator for agent reasoning
- Tool registry for dynamic tool discovery
- Reasoning trace endpoint for explainability

Run with:
    uvicorn backend.fast_mcp_server:app --host 0.0.0.0 --port 8000 --reload
"""
from __future__ import annotations

import json
import logging
from datetime import datetime
from typing import Any, Dict, List, Optional
from pathlib import Path

from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from .mcp import process_agent_message, get_available_tools
from .mcp.tools import REASONING_LOG
from .mcp.orchestrator import REASONING_LOG_JSONL

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="Fast MCP Server - Mother's Friend",
    description="MCP (Model Context Protocol) server for maternal health AI agents",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Add CORS middleware for browser access
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============================================================================
# Request/Response Models
# ============================================================================

class AgentMessage(BaseModel):
    """Message from user/mother to the AI agent."""
    user_message: str = Field(..., description="The message from the mother")
    mode: str = Field(default="mock", description="Operation mode: 'mock' or 'real'")
    max_iterations: int = Field(default=5, description="Maximum reasoning iterations")
    mother_id: Optional[str] = Field(None, description="Optional mother ID for context")
    
    class Config:
        json_schema_extra = {
            "example": {
                "user_message": "I have heavy bleeding and feel dizzy",
                "mode": "mock",
                "max_iterations": 5,
                "mother_id": "m1"
            }
        }


class ToolCall(BaseModel):
    """Represents a single tool execution."""
    tool: str
    arguments: Dict[str, Any]
    result: Dict[str, Any]
    success: bool


class ReasoningStep(BaseModel):
    """Single step in the reasoning chain."""
    step: float
    action: str
    timestamp: str
    detail: Optional[Any] = None
    thought: Optional[str] = None
    tool: Optional[str] = None
    arguments: Optional[Dict[str, Any]] = None
    result: Optional[Dict[str, Any]] = None
    success: Optional[bool] = None


class AgentResponse(BaseModel):
    """Complete response from the MCP agent."""
    final_response: str
    session_id: str
    tool_calls: List[ToolCall]
    reasoning: Dict[str, Any]
    
    class Config:
        json_schema_extra = {
            "example": {
                "final_response": "Emergency response initiated. CHW assigned and alert sent.",
                "session_id": "session_1234567890.123",
                "tool_calls": [
                    {
                        "tool": "get_chw_for_area",
                        "arguments": {"area": "local"},
                        "result": {"ok": True, "chw": {"id": "chw1", "name": "Maria"}},
                        "success": True
                    }
                ],
                "reasoning": {"timestamp": "2025-10-28T18:30:00", "iterations": 3}
            }
        }


class ToolSchema(BaseModel):
    """OpenAI-style function calling schema for a tool."""
    name: str
    description: str
    parameters: Dict[str, Any]


class ToolsResponse(BaseModel):
    """Response containing available tools."""
    tools: List[ToolSchema]
    count: int
    
    class Config:
        json_schema_extra = {
            "example": {
                "tools": [
                    {
                        "name": "send_alert",
                        "description": "Send an SMS alert to a mother",
                        "parameters": {
                            "type": "object",
                            "properties": {
                                "mother_id": {"type": "string"},
                                "message": {"type": "string"}
                            }
                        }
                    }
                ],
                "count": 4
            }
        }


class HealthResponse(BaseModel):
    """Health check response."""
    status: str
    timestamp: str
    version: str
    mcp_status: str


class ReasoningLogResponse(BaseModel):
    """Response containing reasoning trace logs."""
    logs: List[Dict[str, Any]]
    count: int
    format: str


# ============================================================================
# Core MCP Endpoints
# ============================================================================

@app.post("/v1/agent/process", response_model=AgentResponse, status_code=status.HTTP_200_OK)
async def process_message(message: AgentMessage):
    """Process a user message through the MCP reasoning loop.
    
    This is the main endpoint for agent interaction. It:
    1. Receives a message from the mother
    2. Runs multi-step reasoning with tool calling
    3. Executes necessary actions (alerts, scheduling, etc.)
    4. Returns comprehensive response with reasoning trace
    
    The reasoning trace shows exactly how the agent made decisions,
    providing full transparency for judges and auditors.
    """
    try:
        logger.info(f"Processing message: {message.user_message[:50]}... (mode={message.mode})")
        
        result = process_agent_message(
            user_message=message.user_message,
            mode=message.mode,
            max_iterations=message.max_iterations
        )
        
        logger.info(f"Completed session {result['session_id']} with {len(result['tool_calls'])} tool calls")
        
        return AgentResponse(**result)
        
    except Exception as e:
        logger.error(f"Error processing message: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to process message: {str(e)}"
        )


@app.get("/v1/tools", response_model=ToolsResponse)
async def list_tools():
    """Get list of available MCP tools with their JSON schemas.
    
    Returns tool definitions in OpenAI function calling format,
    compatible with NVIDIA NIM and other LLM providers.
    
    These schemas can be passed to Nemotron to enable tool calling.
    """
    try:
        tools = get_available_tools()
        return ToolsResponse(tools=tools, count=len(tools))
    except Exception as e:
        logger.error(f"Error listing tools: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list tools: {str(e)}"
        )


@app.get("/v1/tools/{tool_name}")
async def get_tool_schema(tool_name: str):
    """Get schema for a specific tool by name."""
    try:
        tools = get_available_tools()
        for tool in tools:
            if tool['name'] == tool_name:
                return tool
        
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Tool '{tool_name}' not found"
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting tool schema: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get tool schema: {str(e)}"
        )


# ============================================================================
# Reasoning Trace Endpoints
# ============================================================================

@app.get("/v1/reasoning/logs", response_model=ReasoningLogResponse)
async def get_reasoning_logs(limit: int = 10, format: str = "json"):
    """Get recent reasoning trace logs.
    
    Args:
        limit: Maximum number of log entries to return
        format: Log format - "json" or "jsonl"
    
    Returns detailed reasoning traces showing how the agent made decisions.
    """
    try:
        if format == "jsonl" and REASONING_LOG_JSONL.exists():
            # Read JSONL format
            with open(REASONING_LOG_JSONL, 'r') as f:
                lines = f.readlines()
                logs = [json.loads(line) for line in lines[-limit:]]
            return ReasoningLogResponse(logs=logs, count=len(logs), format="jsonl")
        
        elif REASONING_LOG.exists():
            # Read JSON format
            with open(REASONING_LOG, 'r') as f:
                all_logs = json.load(f)
                logs = all_logs[-limit:] if isinstance(all_logs, list) else [all_logs]
            return ReasoningLogResponse(logs=logs, count=len(logs), format="json")
        
        else:
            return ReasoningLogResponse(logs=[], count=0, format=format)
            
    except Exception as e:
        logger.error(f"Error reading reasoning logs: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to read reasoning logs: {str(e)}"
        )


@app.get("/v1/reasoning/session/{session_id}")
async def get_session_trace(session_id: str):
    """Get reasoning trace for a specific session."""
    try:
        # Try JSONL first
        if REASONING_LOG_JSONL.exists():
            with open(REASONING_LOG_JSONL, 'r') as f:
                for line in f:
                    log = json.loads(line)
                    if log.get('session_id') == session_id:
                        return log
        
        # Try JSON
        if REASONING_LOG.exists():
            with open(REASONING_LOG, 'r') as f:
                logs = json.load(f)
                if isinstance(logs, list):
                    for log in logs:
                        if log.get('session_id') == session_id:
                            return log
        
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Session '{session_id}' not found"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting session trace: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get session trace: {str(e)}"
        )


# ============================================================================
# Health and Status Endpoints
# ============================================================================

@app.get("/health", response_model=HealthResponse)
@app.get("/healthz", response_model=HealthResponse)
async def health_check():
    """Health check endpoint for container orchestration."""
    return HealthResponse(
        status="healthy",
        timestamp=datetime.utcnow().isoformat(),
        version="1.0.0",
        mcp_status="operational"
    )


@app.get("/")
async def root():
    """Root endpoint with API information."""
    return {
        "service": "Fast MCP Server - Mother's Friend",
        "version": "1.0.0",
        "description": "MCP (Model Context Protocol) server for maternal health AI agents",
        "endpoints": {
            "process": "POST /v1/agent/process - Process message through MCP",
            "tools": "GET /v1/tools - List available tools",
            "logs": "GET /v1/reasoning/logs - Get reasoning traces",
            "health": "GET /health - Health check",
            "docs": "GET /docs - Interactive API documentation"
        },
        "documentation": "/docs",
        "status": "operational"
    }


@app.get("/v1/status")
async def get_status():
    """Get detailed server status."""
    try:
        tools = get_available_tools()
        
        # Check if logs exist
        json_logs_exist = REASONING_LOG.exists()
        jsonl_logs_exist = REASONING_LOG_JSONL.exists()
        
        log_count = 0
        if jsonl_logs_exist:
            with open(REASONING_LOG_JSONL, 'r') as f:
                log_count = sum(1 for _ in f)
        elif json_logs_exist:
            with open(REASONING_LOG, 'r') as f:
                logs = json.load(f)
                log_count = len(logs) if isinstance(logs, list) else 1
        
        return {
            "status": "operational",
            "timestamp": datetime.utcnow().isoformat(),
            "version": "1.0.0",
            "mcp": {
                "tools_available": len(tools),
                "tools": [t['name'] for t in tools],
                "max_iterations": 5,
                "modes": ["mock", "real"]
            },
            "logging": {
                "json_log_exists": json_logs_exist,
                "jsonl_log_exists": jsonl_logs_exist,
                "total_sessions": log_count
            }
        }
    except Exception as e:
        logger.error(f"Error getting status: {str(e)}", exc_info=True)
        return {
            "status": "degraded",
            "error": str(e),
            "timestamp": datetime.utcnow().isoformat()
        }


# ============================================================================
# Example and Testing Endpoints
# ============================================================================

@app.get("/v1/examples")
async def get_examples():
    """Get example requests for testing the MCP server."""
    return {
        "examples": [
            {
                "name": "Emergency - Heavy Bleeding",
                "description": "Multi-step emergency response with 3 tool calls",
                "request": {
                    "user_message": "I have heavy bleeding and feel dizzy",
                    "mode": "mock",
                    "max_iterations": 5
                },
                "expected_tools": ["get_chw_for_area", "send_alert", "schedule_visit"],
                "curl": 'curl -X POST "http://localhost:8000/v1/agent/process" -H "Content-Type: application/json" -d \'{"user_message": "I have heavy bleeding and feel dizzy", "mode": "mock"}\''
            },
            {
                "name": "Fever Alert",
                "description": "Standard follow-up with CHW assignment",
                "request": {
                    "user_message": "I have a fever and headache",
                    "mode": "mock",
                    "max_iterations": 5
                },
                "expected_tools": ["get_mother_status", "get_chw_for_area", "schedule_visit"],
                "curl": 'curl -X POST "http://localhost:8000/v1/agent/process" -H "Content-Type: application/json" -d \'{"user_message": "I have a fever and headache", "mode": "mock"}\''
            },
            {
                "name": "Normal Check-in",
                "description": "Routine message with no emergency actions",
                "request": {
                    "user_message": "Baby is feeding well and sleeping",
                    "mode": "mock",
                    "max_iterations": 5
                },
                "expected_tools": [],
                "curl": 'curl -X POST "http://localhost:8000/v1/agent/process" -H "Content-Type: application/json" -d \'{"user_message": "Baby is feeding well and sleeping", "mode": "mock"}\''
            }
        ],
        "note": "Use mode='real' to actually send SMS via Twilio (requires configuration)"
    }


# ============================================================================
# Startup/Shutdown Events
# ============================================================================

@app.on_event("startup")
async def startup_event():
    """Run on server startup."""
    logger.info("=" * 60)
    logger.info("Fast MCP Server - Mother's Friend")
    logger.info("=" * 60)
    logger.info(f"Version: 1.0.0")
    logger.info(f"MCP Tools: {len(get_available_tools())}")
    logger.info(f"Documentation: http://localhost:8000/docs")
