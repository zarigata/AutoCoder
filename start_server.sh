#!/bin/bash
cd /run/media/zarigata/42A0B8BDA0B8B8AD/ARTIFICIAL-INTELIGENCE/AutoCoder
python3 autocoder.py > server_output.log 2>&1 &
echo $! > server.pid
sleep 3
if ps -p $(cat server.pid) > /dev/null; then
   echo "Server started successfully (PID: $(cat server.pid))"
   curl -s http://localhost:5123/health || echo "Server not responding yet"
else
   echo "Server failed to start"
   cat server_output.log
fi
