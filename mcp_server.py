#!/usr/bin/env python3
"""
MCP Server for Mother's Friend Fast MCP
Implements stdio-based Model Context Protocol to interface with MCP Inspector
"""
import json
import sys
import asyncio
import requests
from typing import Any, Optional

FAST_MCP_URL = "http://localhost:8000"

class MCPServer:
    def __init__(self):
        self.request_id = 0
        
    def send_response(self, id: Any, result: Any = None, error: Any = None):
        """Send JSON-RPC response to stdout"""
        response = {"jsonrpc": "2.0", "id": id}
        if error:
            response["error"] = error
        else:
            response["result"] = result
        
        print(json.dumps(response), flush=True)
        sys.stderr.write(f"[MCP] Sent response: {json.dumps(response)[:100]}...\n")
    
    def send_notification(self, method: str, params: Any):
        """Send JSON-RPC notification to stdout"""
        notification = {
            "jsonrpc": "2.0",
            "method": method,
            "params": params
        }
        print(json.dumps(notification), flush=True)
    
    def handle_initialize(self, id: Any, params: dict):
        """Handle initialize request"""
        sys.stderr.write("[MCP] Handling initialize request\n")
        
        # Get tools from Fast MCP
        try:
            response = requests.get(f"{FAST_MCP_URL}/v1/tools", timeout=5)
            tools_data = response.json()
            tools = tools_data.get("tools", [])
        except Exception as e:
            sys.stderr.write(f"[MCP] Error fetching tools: {e}\n")
            tools = []
        
        result = {
            "protocolVersion": "2024-11-05",
            "capabilities": {
                "tools": {},
                "resources": {}
            },
            "serverInfo": {
                "name": "mothers-friend-mcp",
                "version": "1.0.0"
            }
        }
        
        self.send_response(id, result)
        
        # Send available tools notification
        if tools:
            sys.stderr.write(f"[MCP] Sending {len(tools)} tools\n")
    
    def handle_tools_list(self, id: Any, params: dict):
        """Handle tools/list request"""
        sys.stderr.write("[MCP] Handling tools/list request\n")
        
        try:
            response = requests.get(f"{FAST_MCP_URL}/v1/tools", timeout=5)
            tools_data = response.json()
            tools = tools_data.get("tools", [])
            
            # Convert to MCP tool format
            mcp_tools = []
            for tool in tools:
                mcp_tools.append({
                    "name": tool["name"],
                    "description": tool["description"],
                    "inputSchema": tool["parameters"]
                })
            
            result = {"tools": mcp_tools}
            self.send_response(id, result)
            
        except Exception as e:
            sys.stderr.write(f"[MCP] Error in tools/list: {e}\n")
            self.send_response(id, error={"code": -32603, "message": str(e)})
    
    def handle_tools_call(self, id: Any, params: dict):
        """Handle tools/call request"""
        tool_name = params.get("name")
        arguments = params.get("arguments", {})
        
        sys.stderr.write(f"[MCP] Handling tools/call: {tool_name}\n")
        
        try:
            # Call Fast MCP server
            response = requests.post(
                f"{FAST_MCP_URL}/v1/agent/process",
                json={
                    "user_message": f"Execute {tool_name} with {arguments}",
                    "mode": "mock"
                },
                timeout=10
            )
            
            result_data = response.json()
            
            # Extract tool results
            tool_calls = result_data.get("tool_calls", [])
            final_response = result_data.get("final_response", "")
            reasoning = result_data.get("reasoning", {})
            
            # Format result
            result = {
                "content": [
                    {
                        "type": "text",
                        "text": final_response
                    }
                ],
                "isError": False
            }
            
            self.send_response(id, result)
            
        except Exception as e:
            sys.stderr.write(f"[MCP] Error in tools/call: {e}\n")
            self.send_response(id, error={"code": -32603, "message": str(e)})
    
    def handle_request(self, request: dict):
        """Handle incoming JSON-RPC request"""
        method = request.get("method")
        params = request.get("params", {})
        req_id = request.get("id")
        
        sys.stderr.write(f"[MCP] Received: {method}\n")
        
        if method == "initialize":
            self.handle_initialize(req_id, params)
        elif method == "tools/list":
            self.handle_tools_list(req_id, params)
        elif method == "tools/call":
            self.handle_tools_call(req_id, params)
        elif method == "ping":
            self.send_response(req_id, {})
        else:
            sys.stderr.write(f"[MCP] Unknown method: {method}\n")
            self.send_response(req_id, error={"code": -32601, "message": f"Method not found: {method}"})
    
    def run(self):
        """Main server loop"""
        sys.stderr.write("=" * 60 + "\n")
        sys.stderr.write("MCP Server for Mother's Friend\n")
        sys.stderr.write("=" * 60 + "\n")
        sys.stderr.write(f"Fast MCP URL: {FAST_MCP_URL}\n")
        sys.stderr.write("Waiting for requests on stdin...\n")
        sys.stderr.write("=" * 60 + "\n")
        
        # Check if Fast MCP is running
        try:
            response = requests.get(f"{FAST_MCP_URL}/health", timeout=2)
            sys.stderr.write("✅ Fast MCP Server is reachable\n")
        except:
            sys.stderr.write("⚠️  Warning: Fast MCP Server not reachable\n")
        
        sys.stderr.write("\n")
        
        # Read from stdin
        for line in sys.stdin:
            line = line.strip()
            if not line:
                continue
            
            try:
                request = json.loads(line)
                self.handle_request(request)
            except json.JSONDecodeError as e:
                sys.stderr.write(f"[MCP] JSON decode error: {e}\n")
            except Exception as e:
                sys.stderr.write(f"[MCP] Error handling request: {e}\n")

if __name__ == "__main__":
    server = MCPServer()
    server.run()
