# How to Connect MCP Inspector to Mother's Friend

## ✅ Current Status

Both services are running:
- ✅ Fast MCP Server: http://localhost:8000 (PID 27572)
- ✅ MCP Inspector: http://localhost:6274 (PID 29649)
- ✅ MCP Server Bridge: `mcp_server.py` (tested and working)

---

## 🔌 Connection Instructions

### Option 1: Via Inspector UI (Recommended)

1. **Open MCP Inspector in browser**:
   ```
   http://localhost:6274/?MCP_PROXY_AUTH_TOKEN=e1151be044e06a98b25248149ae17c729a206c5e04d917db0a8a6ac67d86ce71
   ```

2. **Click "Add Server" or "Connect to Server"**

3. **Enter these details**:
   - **Server Name**: Mother's Friend MCP
   - **Command**: `python /Users/mannyking/Nvidia/maternal-companion/mcp_server.py`
   - **Type**: stdio
   - **Working Directory**: `/Users/mannyking/Nvidia/maternal-companion`

4. **Click "Connect"**

5. **Verify Connection**:
   - Server status should show "Connected"
   - 4 tools should appear in the tools list

### Option 2: Via Command Line

Run the MCP Inspector with the server directly:

```bash
cd /Users/mannyking/Nvidia/maternal-companion
npx @modelcontextprotocol/inspector python mcp_server.py
```

This will:
- Start the Inspector
- Auto-connect to your MCP server
- Open browser automatically

---

## 📋 What You'll See

### Tools Available (4 total):
1. **send_alert** - Send SMS alert to a mother
2. **schedule_visit** - Schedule CHW home visit  
3. **get_chw_for_area** - Find nearest community health worker
4. **get_mother_status** - Retrieve mother's registry record

### Server Information:
- **Name**: mothers-friend-mcp
- **Version**: 1.0.0
- **Protocol**: MCP 2024-11-05
- **Capabilities**: Tools, Resources

---

## 🧪 Testing After Connection

### Test 1: View Tools
In the Inspector Tools tab, you should see all 4 tools with their schemas.

### Test 2: Execute a Tool
Try `get_mother_status`:
```json
{
  "mother_id": "m1"
}
```

### Test 3: Emergency Scenario
The server will automatically trigger multi-step reasoning when appropriate messages are detected.

---

## 🎬 Demo Workflow

### For Hackathon Demonstration:

1. **Show Connection**: Display the Inspector UI with 4 tools connected

2. **Execute Emergency Tool**: Use Inspector to call `send_alert`
   - This triggers the Fast MCP server
   - Shows multi-step reasoning
   - Displays 3 tool chain: get_chw → send_alert → schedule_visit

3. **Show Reasoning Trace**: 
   - Point out the detailed reasoning steps
   - Highlight tool execution results
   - Demonstrate transparency

4. **Explain Architecture**:
   ```
   MCP Inspector → mcp_server.py → Fast MCP (port 8000) → Tools
                                     ↓
                            Reasoning Traces (JSONL)
   ```

---

## 🔧 Troubleshooting

### Connection Error?

**Step 1**: Verify Fast MCP is running
```bash
curl http://localhost:8000/health
# Should return: {"status": "healthy", ...}
```

**Step 2**: Test MCP server manually
```bash
cd maternal-companion
echo '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{}}' | python mcp_server.py
# Should return JSON response
```

**Step 3**: Check processes
```bash
ps aux | grep -E "(uvicorn|mcp-inspector)" | grep -v grep
```

### Restart if Needed

**Restart Fast MCP Server**:
```bash
pkill -f "uvicorn backend.fast_mcp_server"
cd maternal-companion
uvicorn backend.fast_mcp_server:app --host 127.0.0.1 --port 8000 > /tmp/mcp_server.log 2>&1 &
```

**Restart MCP Inspector**:
```bash
pkill mcp-inspector
mcp-inspector > /tmp/mcp_inspector.log 2>&1 &
```

---

## 📊 Live Demo Example

### What judges will see:

1. **Inspector UI** showing 4 connected tools
2. **Click tool** → See JSON schema
3. **Execute tool** → Watch reasoning unfold
4. **View results** → Multi-step chain visible
5. **Check traces** → Transparent decision-making

### Example Tool Execution Flow:
```
User Action in Inspector:
  └─> Call send_alert(mother_id="m1", message="Emergency")
        └─> mcp_server.py receives request
              └─> Calls Fast MCP /v1/agent/process
                    └─> Nemotron reasoning (mocked)
                          └─> Tool 1: get_chw_for_area
                          └─> Tool 2: send_alert  
                          └─> Tool 3: schedule_visit
                                └─> Returns complete reasoning trace
                                      └─> Displayed in Inspector
```

---

## 🎯 Key Points for Judges

1. **Multi-Agent Architecture**: MCP orchestrates multiple tools
2. **Transparency**: Every decision logged and traceable
3. **NVIDIA NIM Ready**: Tool schemas compatible with Nemotron
4. **Production-Ready**: REST API + MCP protocol support
5. **Extensible**: Easy to add new tools

---

## 📚 Additional Resources

- **Fast MCP API**: http://localhost:8000/docs
- **Server Status**: http://localhost:8000/v1/status
- **Health Check**: http://localhost:8000/health
- **MCP Guide**: `MCP_INSPECTOR_GUIDE.md`
- **Full Summary**: `FAST_MCP_SUMMARY.md`

---

## ✅ Verification Checklist

- [ ] Fast MCP server running (port 8000)
- [ ] MCP Inspector running (port 6274)
- [ ] mcp_server.py tested and working
- [ ] Inspector UI accessible in browser
- [ ] Server connected in Inspector
- [ ] 4 tools visible in tools list
- [ ] Tool execution successful
- [ ] Reasoning traces visible

---

**Status**: Ready for Connection
**Last Updated**: October 28, 2025
