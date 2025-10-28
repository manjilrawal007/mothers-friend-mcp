"""Core MCP orchestrator: accepts Nemotron outputs, detects tool calls,
executes tools, and maintains a reasoning trace.

This orchestrator supports:
- Multi-step tool calling (tool chains)
- Detailed reasoning trace logs in JSONL format
- Mock and real mode operation
- Error handling and recovery

The reasoning trace is designed to be transparent for judges to understand
how the agent makes decisions.
"""
from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from .tools import get_tool_schema_list, call_tool, REASONING_LOG


# Convert to JSONL format (one JSON object per line)
REASONING_LOG_JSONL = REASONING_LOG.parent / "reasoning_log.jsonl"


def _mock_nemotron_response(user_message: str, iteration: int = 0) -> dict:
    """A tiny mocking of Nemotron reasoning: picks tool calls based on keywords.

    For example, messages that contain 'bleed' trigger multi-step response:
    1. Get CHW for the area
    2. Send alert to mother
    3. Schedule visit with CHW
    
    The iteration parameter allows for multi-step tool calling.
    """
    um = user_message.lower()
    
    if "bleed" in um or "bleeding" in um:
        if iteration == 0:
            return {
                "content": "Detecting heavy bleeding - this is a medical emergency. Step 1: Finding nearest CHW.",
                "tool_call": {
                    "name": "get_chw_for_area",
                    "arguments": {"area": "local"},
                },
                "continue_reasoning": True,
            }
        elif iteration == 1:
            return {
                "content": "CHW found. Step 2: Sending urgent alert to mother.",
                "tool_call": {
                    "name": "send_alert",
                    "arguments": {
                        "mother_id": "m1",
                        "message": "URGENT: Heavy bleeding detected. A community health worker will visit you soon. Seek immediate care if bleeding worsens.",
                        "mode": "mock"
                    },
                },
                "continue_reasoning": True,
            }
        elif iteration == 2:
            return {
                "content": "Alert sent. Step 3: Scheduling emergency visit.",
                "tool_call": {
                    "name": "schedule_visit",
                    "arguments": {"mother_id": "m1", "chw_id": "chw1"},
                },
                "continue_reasoning": False,
            }
    
    if "fever" in um or "temperature" in um:
        if iteration == 0:
            return {
                "content": "Mother reports fever. Checking her status and assigning CHW for follow-up.",
                "tool_call": {
                    "name": "get_mother_status",
                    "arguments": {"mother_id": "m1"},
                },
                "continue_reasoning": True,
            }
        elif iteration == 1:
            return {
                "content": "Status retrieved. Assigning CHW for home visit.",
                "tool_call": {
                    "name": "get_chw_for_area",
                    "arguments": {"area": "local"},
                },
                "continue_reasoning": True,
            }
        elif iteration == 2:
            return {
                "content": "CHW assigned. Scheduling visit.",
                "tool_call": {
                    "name": "schedule_visit",
                    "arguments": {"mother_id": "m1", "chw_id": "chw1"},
                },
                "continue_reasoning": False,
            }
    
    # Default: no action needed, just respond
    return {
        "content": "Thank you for the update. Everything seems normal. Please continue monitoring and report any concerns.",
        "continue_reasoning": False,
    }


def _append_reasoning_log_jsonl(entry: dict) -> None:
    """Append reasoning trace to JSONL file (one JSON object per line)."""
    REASONING_LOG_JSONL.parent.mkdir(parents=True, exist_ok=True)
    with REASONING_LOG_JSONL.open("a") as f:
        f.write(json.dumps(entry) + "\n")


def _append_reasoning_log(entry: dict) -> None:
    """Append reasoning trace to JSON file (for backward compatibility)."""
    REASONING_LOG.parent.mkdir(parents=True, exist_ok=True)
    logs: List[dict] = []
    if REASONING_LOG.exists():
        try:
            logs = json.loads(REASONING_LOG.read_text())
        except Exception:
            logs = []
    logs.append(entry)
    REASONING_LOG.write_text(json.dumps(logs, indent=2))


def process_agent_message(
    user_message: str,
    nemotron_response: Optional[dict] = None,
    mode: str = "mock",
    max_iterations: int = 5
) -> dict:
    """Run the MCP reasoning loop with support for multi-step tool calling.

    Args:
        user_message: raw text from the mother.
        nemotron_response: optional pre-generated Nemotron output following the
            pattern {"content": str, "tool_call": {"name": str, "arguments": {...}}, 
            "continue_reasoning": bool}
        mode: "mock" or "real" - determines whether to actually call external services
        max_iterations: maximum number of tool calls to prevent infinite loops

    Returns: dict with `final_response`, `reasoning` trace, and `tool_calls` list.
    """
    session_id = f"session_{datetime.utcnow().timestamp()}"
    reasoning: List[dict] = []
    tool_calls_executed: List[dict] = []
    
    # Initial step
    reasoning.append({
        "step": 0,
        "action": "received_message",
        "timestamp": datetime.utcnow().isoformat(),
        "detail": user_message,
    })

    iteration = 0
    continue_reasoning = True
    accumulated_context = f"User message: {user_message}\n"
    final_response = ""
    
    while continue_reasoning and iteration < max_iterations:
        # 1) Get Nemotron's reasoning (mock if not provided)
        if nemotron_response and iteration == 0:
            nem = nemotron_response
        else:
            nem = _mock_nemotron_response(user_message, iteration)
        
        reasoning.append({
            "step": iteration + 1,
            "action": "nemotron_reasoning",
            "timestamp": datetime.utcnow().isoformat(),
            "thought": nem.get("content", ""),
            "detail": nem,
        })
        
        accumulated_context += f"Reasoning step {iteration + 1}: {nem.get('content', '')}\n"
        final_response = nem.get("content", "")

        # 2) Check if there's a tool call
        tool_call = nem.get("tool_call")
        if tool_call:
            name = tool_call.get("name")
            args = tool_call.get("arguments", {})
            
            reasoning.append({
                "step": iteration + 1.5,
                "action": "tool_call_detected",
                "timestamp": datetime.utcnow().isoformat(),
                "tool": name,
                "arguments": args,
            })
            
            # 3) Execute the tool
            try:
                # Pass mode to tools that support it
                if name == "send_alert" and "mode" not in args:
                    args["mode"] = mode
                
                tool_result = call_tool(name, args)
                
                reasoning.append({
                    "step": iteration + 2,
                    "action": "tool_executed",
                    "timestamp": datetime.utcnow().isoformat(),
                    "tool": name,
                    "arguments": args,
                    "result": tool_result,
                    "success": tool_result.get("ok", False),
                })
                
                tool_calls_executed.append({
                    "tool": name,
                    "arguments": args,
                    "result": tool_result,
                    "success": tool_result.get("ok", False),
                })
                
                accumulated_context += f"Tool {name} executed: {tool_result}\n"
                
            except Exception as e:
                error_msg = f"Error executing tool {name}: {str(e)}"
                reasoning.append({
                    "step": iteration + 2,
                    "action": "tool_error",
                    "timestamp": datetime.utcnow().isoformat(),
                    "tool": name,
                    "error": error_msg,
                })
                accumulated_context += f"Error: {error_msg}\n"
                continue_reasoning = False
                break
        
        # 4) Check if we should continue reasoning
        continue_reasoning = nem.get("continue_reasoning", False)
        iteration += 1
    
    # Build final response summary
    if tool_calls_executed:
        actions_summary = "\n".join([
            f"- {tc['tool']}: {'Success' if tc['success'] else 'Failed'}"
            for tc in tool_calls_executed
        ])
        final_response = f"{final_response}\n\nActions taken:\n{actions_summary}"
    
    # Create comprehensive trace
    trace = {
        "session_id": session_id,
        "timestamp": datetime.utcnow().isoformat(),
        "user_message": user_message,
        "mode": mode,
        "iterations": iteration,
        "reasoning_steps": reasoning,
        "tool_calls": tool_calls_executed,
        "final_response": final_response,
        "accumulated_context": accumulated_context,
    }
    
    # Log to both formats
    _append_reasoning_log(trace)
    _append_reasoning_log_jsonl(trace)

    return {
        "final_response": final_response,
        "reasoning": trace,
        "tool_calls": tool_calls_executed,
        "session_id": session_id,
    }


def get_available_tools() -> list[dict]:
    """Return list of available tool schemas for Nemotron prompt."""
    return get_tool_schema_list()
