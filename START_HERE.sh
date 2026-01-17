#!/bin/bash
# AutoCoder V2.0 - Guaranteed Working Startup Script

echo "=========================================="
echo "AutoCoder V2.0 - Starting System"
echo "=========================================="

cd /run/media/zarigata/42A0B8BDA0B8B8AD/ARTIFICIAL-INTELIGENCE/AutoCoder

# Kill any existing servers
echo "Stopping existing servers..."
pkill -9 -f "python.*server" 2>/dev/null
pkill -9 -f "python.*autocoder" 2>/dev/null
sleep 1

# Start the simple server
echo "Starting server..."
python3 simple_server.py > /tmp/autocoder_server.log 2>&1 &
SERVER_PID=$!
echo "Server PID: $SERVER_PID"
echo $SERVER_PID > /tmp/autocoder.pid

# Wait for server to start
echo "Waiting for server to start..."
sleep 3

# Test the server
echo "Testing server..."
HEALTH=$(curl -s http://localhost:5123/health 2>&1)
if [ $? -eq 0 ]; then
    echo "✓ Server is responding!"
    echo "  Response: $HEALTH"
else
    echo "✗ Server not responding"
    echo "  Check logs: cat /tmp/autocoder_server.log"
    exit 1
fi

echo ""
echo "=========================================="
echo "✓ Server is running successfully!"
echo "=========================================="
echo ""
echo "Next steps:"
echo "1. Open Chrome browser"
echo "2. Go to: http://localhost:5123"
echo "3. Press Ctrl+Shift+Delete to clear cache"
echo "4. Select 'Cached images and files'"
echo "5. Click 'Clear data'"
echo "6. Press Ctrl+Shift+R to hard reload"
echo "7. Status should show 'CONNECTED' (green)"
echo ""
echo "Server logs: /tmp/autocoder_server.log"
echo "Server PID: $SERVER_PID"
echo ""
echo "To stop server: kill $SERVER_PID"
echo "=========================================="
