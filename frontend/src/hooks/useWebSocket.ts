/**
 * WebSocket Hook - Real-time connection to backend
 * Handles WebSocket connection, reconnection, and message handling
 */

import { useEffect, useRef, useCallback } from 'react';
import { useProjectStore } from '../store/projectStore';
import { useLogStore } from '../store/logStore';

interface WebSocketMessage {
  type: 'task_update' | 'execution_update' | 'log' | 'error' | 'user_input_request';
  data: any;
}

interface UseWebSocketOptions {
  projectId: string;
  onMessage?: (message: WebSocketMessage) => void;
  onError?: (error: Event) => void;
  reconnectInterval?: number;
  maxReconnectAttempts?: number;
}

export const useWebSocket = ({
  projectId,
  onMessage,
  onError,
  reconnectInterval = 3000,
  maxReconnectAttempts = 10,
}: UseWebSocketOptions) => {
  const wsRef = useRef<WebSocket | null>(null);
  const reconnectAttemptsRef = useRef(0);
  const reconnectTimeoutRef = useRef<number>();

  const { updateTask, updateExecution } = useProjectStore();
  const { addLog } = useLogStore();

  const connect = useCallback(() => {
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      return;
    }

    // Use current host for WebSocket connection (works with nginx proxy)
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
    const wsUrl = `${protocol}//${window.location.host}/ws/${projectId}`;
    const ws = new WebSocket(wsUrl);

    ws.onopen = () => {
      console.log('WebSocket connected');
      reconnectAttemptsRef.current = 0;
    };

    ws.onmessage = (event) => {
      try {
        const message: WebSocketMessage = JSON.parse(event.data);

        // Handle different message types
        switch (message.type) {
          case 'task_update':
            updateTask(message.data.task_id, message.data);
            break;

          case 'execution_update':
            updateExecution(message.data);
            break;

          case 'log':
            addLog({
              id: `${Date.now()}-${Math.random()}`,
              timestamp: new Date().toISOString(),
              level: message.data.level || 'info',
              source: message.data.source || 'system',
              message: message.data.message,
              metadata: message.data.metadata,
            });
            break;

          case 'error':
            console.error('WebSocket error message:', message.data);
            addLog({
              id: `${Date.now()}-${Math.random()}`,
              timestamp: new Date().toISOString(),
              level: 'error',
              source: 'system',
              message: message.data.message || 'Unknown error',
            });
            break;

          case 'user_input_request':
            // Handle user input requests (e.g., for secrets, git config)
            console.log('User input requested:', message.data);
            break;
        }

        // Call custom message handler
        if (onMessage) {
          onMessage(message);
        }
      } catch (error) {
        console.error('Failed to parse WebSocket message:', error);
      }
    };

    ws.onerror = (error) => {
      console.error('WebSocket error:', error);
      if (onError) {
        onError(error);
      }
    };

    ws.onclose = () => {
      console.log('WebSocket disconnected');
      wsRef.current = null;

      // Attempt reconnection
      if (reconnectAttemptsRef.current < maxReconnectAttempts) {
        reconnectAttemptsRef.current++;
        console.log(
          `Reconnecting... (attempt ${reconnectAttemptsRef.current}/${maxReconnectAttempts})`
        );
        reconnectTimeoutRef.current = setTimeout(connect, reconnectInterval);
      } else {
        console.error('Max reconnection attempts reached');
      }
    };

    wsRef.current = ws;
  }, [projectId, onMessage, onError, reconnectInterval, maxReconnectAttempts, updateTask, updateExecution, addLog]);

  const disconnect = useCallback(() => {
    if (reconnectTimeoutRef.current) {
      clearTimeout(reconnectTimeoutRef.current);
    }
    if (wsRef.current) {
      wsRef.current.close();
      wsRef.current = null;
    }
  }, []);

  const send = useCallback((message: any) => {
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify(message));
    } else {
      console.warn('WebSocket is not connected');
    }
  }, []);

  useEffect(() => {
    connect();
    return () => {
      disconnect();
    };
  }, [connect, disconnect]);

  return {
    send,
    disconnect,
    reconnect: connect,
    isConnected: wsRef.current?.readyState === WebSocket.OPEN,
  };
};
