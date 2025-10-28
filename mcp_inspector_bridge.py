"""
MCP Inspector Bridge for Fast MCP Server

This script bridges the REST API Fast MCP server with the MCP Inspector's
stdio-based protocol, allowing real-time visualization of reasoning traces.
"""
import sys
import json
import requests
import asyncio
from datetime import datetime

FAST_MCP_URL = "http://localhost:8000"
MCP_INSPECTOR_URL = "http://localhost:6274"
PROXY_PORT = 6277

def send_mcp_message(msg_type: str, data: dict):
    """Send a message in MCP Inspector format."""
    message = {
        "jsonrpc": "2.0",
        "id": datetime.now().timestamp(),
        "method": msg_type,
        "params": data
    }
    print(json.dumps(message), flush=True)

def handle_initialize():
    """Handle MCP initialize request."""
    tools_response = requests.get(f"{FAST_MCP_URL}/v1/tools")
    tools = tools_response.json()["tools"]
    
    send_mcp_message("initialize", {
        "protocolVersion": "0.1.0",
        "capabilities": {
            "tools": {
                "listChanged": True
            }
        },
        "serverInfo": {
            "name": "Mother's Friend Fast MCP",
            "version": "1.0.0"
        }
    })
    
    # Send available tools
    send_mcp_message("tools/list", {
        "tools": tools
    })

def handle_tools_call(tool_name: str, arguments: dict):
    """Handle tool execution request."""
    # Make request to Fast MCP server
    response = requests.post(
        f"{FAST_MCP_URL}/v1/agent/process",
        json={
            "user_message": f"Execute tool: {tool_name}",
            "mode": "mock"
        }
    )
    
    result = response.json()
    
    # Send back reasoning trace
    send_mcp_message("tools/call_result", {
        "result": result["final_response"],
        "reasoning": result["reasoning"],
        "tool_calls": result["tool_calls"]
    })

def main():
    """Main bridge loop."""
    print("🌉 MCP Inspector Bridge Starting...", file=sys.stderr)
    print(f"📡 Fast MCP Server: {FAST_MCP_URL}", file=sys.stderr)
    print(f"🔍 MCP Inspector: {MCP_INSPECTOR_URL}", file=sys.stderr)
    print("", file=sys.stderr)
    
    # Check if servers are running
    try:
        requests.get(f"{FAST_MCP_URL}/health", timeout=2)
        print("✅ Fast MCP Server is reachable", file=sys.stderr)
    except:
        print("❌ Fast MCP Server not reachable at localhost:8000", file=sys.stderr)
        sys.exit(1)
    
    try:
        requests.get(f"{MCP_INSPECTOR_URL}", timeout=2)
        print("✅ MCP Inspector is reachable", file=sys.stderr)
    except:
        print("❌ MCP Inspector not reachable at localhost:6274", file=sys.stderr)
        sys.exit(1)
    
    print("\n🚀 Bridge is ready! Listening for MCP Inspector requests...\n", file=sys.stderr)
    
    # Read stdin for MCP Inspector requests
    for line in sys.stdin:
        try:
            request = json.loads(line)
            method = request.get("method", "")
            
            if method == "initialize":
                handle_initialize()
            elif method.startswith("tools/"):
                params = request.get("params", {})
                handle_tools_call(params.get("name"), params.get("arguments", {}))
                
        except json.JSONDecodeError:
            continue
        except Exception as e:
            print(f"Error: {e}", file=sys.stderr)

if __name__ == "__main__":
    main()
