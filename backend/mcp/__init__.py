"""MCP (Model Context Protocol) package exports.

This package exposes:
- `process_agent_message`: Main reasoning loop that orchestrates multi-step tool calling
- `get_available_tools`: Returns list of tool schemas for Nemotron prompt construction

The MCP layer accepts Nemotron outputs (or simulates them in mock mode), detects
tool calls, executes tools in sequence, and maintains detailed reasoning traces in
both JSON and JSONL formats for explainability.
"""
from .orchestrator import process_agent_message, get_available_tools
from .tools import get_tool_schema_list, call_tool

__all__ = [
    "process_agent_message",
    "get_available_tools",
    "get_tool_schema_list",
    "call_tool",
]
