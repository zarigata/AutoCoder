/**
 * Chat Interface - User intervention during execution
 * Supports natural language and structured commands
 * Implements the chat system from core.md specification
 */

import React, { useState, useRef, useEffect } from 'react';
import './ChatInterface.css';

interface Message {
  id: string;
  sender: 'user' | 'system' | 'agent';
  content: string;
  timestamp: Date;
  agentName?: string;
}

interface ChatInterfaceProps {
  projectId: string;
  onSendMessage: (message: string) => void;
  messages: Message[];
}

const COMMANDS = [
  { command: '/pause', description: 'Pause execution' },
  { command: '/resume', description: 'Resume execution' },
  { command: '/skip', description: 'Skip current task' },
  { command: '/retry', description: 'Retry current task' },
  { command: '/rollback', description: 'Rollback to checkpoint' },
  { command: '/status', description: 'Show detailed status' },
  { command: '/help', description: 'Show available commands' },
];

export const ChatInterface: React.FC<ChatInterfaceProps> = ({
  projectId: _projectId,
  onSendMessage,
  messages,
}) => {
  const [input, setInput] = useState('');
  const [showSuggestions, setShowSuggestions] = useState(false);
  const [filteredCommands, setFilteredCommands] = useState(COMMANDS);
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    // Scroll to bottom when new messages arrive
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  useEffect(() => {
    // Filter commands based on input
    if (input.startsWith('/')) {
      const filtered = COMMANDS.filter((cmd) =>
        cmd.command.toLowerCase().startsWith(input.toLowerCase())
      );
      setFilteredCommands(filtered);
      setShowSuggestions(filtered.length > 0);
    } else {
      setShowSuggestions(false);
    }
  }, [input]);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (input.trim()) {
      onSendMessage(input.trim());
      setInput('');
      setShowSuggestions(false);
    }
  };

  const handleCommandClick = (command: string) => {
    setInput(command);
    setShowSuggestions(false);
    inputRef.current?.focus();
  };

  const formatTime = (date: Date): string => {
    return date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
  };

  const getMessageIcon = (sender: string): string => {
    switch (sender) {
      case 'user':
        return '👤';
      case 'system':
        return '⚙️';
      case 'agent':
        return '🤖';
      default:
        return '💬';
    }
  };

  return (
    <div className="chat-interface">
      <div className="chat-header">
        <h4>💬 Chat with System</h4>
        <button
          className="help-button"
          onClick={() => onSendMessage('/help')}
          title="Show available commands"
        >
          ?
        </button>
      </div>

      <div className="chat-messages">
        {messages.length === 0 ? (
          <div className="chat-empty">
            <div className="empty-icon">💬</div>
            <p>Start a conversation</p>
            <p className="empty-hint">
              Use natural language or type <code>/</code> for commands
            </p>
          </div>
        ) : (
          <>
            {messages.map((message) => (
              <div
                key={message.id}
                className={`message ${message.sender}`}
              >
                <div className="message-icon">
                  {getMessageIcon(message.sender)}
                </div>
                <div className="message-content">
                  <div className="message-header">
                    <span className="message-sender">
                      {message.sender === 'agent' && message.agentName
                        ? message.agentName
                        : message.sender.charAt(0).toUpperCase() +
                          message.sender.slice(1)}
                    </span>
                    <span className="message-time">
                      {formatTime(message.timestamp)}
                    </span>
                  </div>
                  <div className="message-text">{message.content}</div>
                </div>
              </div>
            ))}
            <div ref={messagesEndRef} />
          </>
        )}
      </div>

      <div className="chat-input-container">
        {showSuggestions && (
          <div className="command-suggestions">
            {filteredCommands.map((cmd) => (
              <div
                key={cmd.command}
                className="suggestion-item"
                onClick={() => handleCommandClick(cmd.command)}
              >
                <span className="suggestion-command">{cmd.command}</span>
                <span className="suggestion-description">
                  {cmd.description}
                </span>
              </div>
            ))}
          </div>
        )}

        <form onSubmit={handleSubmit} className="chat-input-form">
          <input
            ref={inputRef}
            type="text"
            className="chat-input"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Ask a question or give instruction..."
            autoComplete="off"
          />
          <button
            type="submit"
            className="chat-send-button"
            disabled={!input.trim()}
          >
            Send
          </button>
        </form>

        <div className="chat-hints">
          <span className="hint-item">
            💡 Tip: Type <code>/</code> to see available commands
          </span>
        </div>
      </div>
    </div>
  );
};
