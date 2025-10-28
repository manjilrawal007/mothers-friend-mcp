#!/bin/bash

echo "=========================================="
echo "Testing Fast MCP Server"
echo "=========================================="

# Start server in background
echo "Starting server..."
cd maternal-companion
uvicorn backend.fast_mcp_server:app --host 127.0.0.1 --port 8000 > /tmp/mcp_server.log 2>&1 &
SERVER_PID=$!

# Wait for server to start
echo "Waiting for server to start..."
sleep 5

# Test endpoints
echo ""
echo "Test 1: Root endpoint"
curl -s http://localhost:8000/ && echo ""

echo ""
echo "Test 2: Health check"
curl -s http://localhost:8000/health && echo ""

echo ""
echo "Test 3: Get tools"
curl -s http://localhost:8000/v1/tools && echo ""

echo ""
echo "Test 4: Process message (emergency)"
curl -s -X POST http://localhost:8000/v1/agent/process \
  -H "Content-Type: application/json" \
  -d '{"user_message": "I have heavy bleeding", "mode": "mock"}' && echo ""

echo ""
echo "=========================================="
echo "Tests complete!"
echo "=========================================="

# Kill server
kill $SERVER_PID 2>/dev/null
wait $SERVER_PID 2>/dev/null

echo "Server stopped"
