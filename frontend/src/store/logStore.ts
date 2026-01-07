/**
 * Log Store - Zustand state management for logs
 * Manages real-time log streaming and filtering
 */

import { create } from 'zustand';
import { devtools } from 'zustand/middleware';

export interface LogEntry {
  id: string;
  timestamp: string;
  level: 'debug' | 'info' | 'warning' | 'error';
  source: string;
  message: string;
  metadata?: Record<string, any>;
}

interface LogState {
  logs: LogEntry[];
  filter: {
    level: 'all' | 'debug' | 'info' | 'warning' | 'error';
    source: string | null;
    search: string;
  };
  autoScroll: boolean;
  maxLogs: number;

  // Actions
  addLog: (log: LogEntry) => void;
  addLogs: (logs: LogEntry[]) => void;
  clearLogs: () => void;
  setFilter: (filter: Partial<LogState['filter']>) => void;
  setAutoScroll: (autoScroll: boolean) => void;
  getFilteredLogs: () => LogEntry[];
}

export const useLogStore = create<LogState>()(
  devtools(
    (set, get) => ({
      logs: [],
      filter: {
        level: 'all',
        source: null,
        search: '',
      },
      autoScroll: true,
      maxLogs: 1000,

      addLog: (log) => {
        set((state) => {
          const logs = [...state.logs, log];
          // Keep only last maxLogs entries
          if (logs.length > state.maxLogs) {
            logs.shift();
          }
          return { logs };
        });
      },

      addLogs: (newLogs) => {
        set((state) => {
          const logs = [...state.logs, ...newLogs];
          // Keep only last maxLogs entries
          while (logs.length > state.maxLogs) {
            logs.shift();
          }
          return { logs };
        });
      },

      clearLogs: () => set({ logs: [] }),

      setFilter: (filter) => {
        set((state) => ({
          filter: { ...state.filter, ...filter },
        }));
      },

      setAutoScroll: (autoScroll) => set({ autoScroll }),

      getFilteredLogs: () => {
        const { logs, filter } = get();
        
        return logs.filter((log) => {
          // Level filter
          if (filter.level !== 'all' && log.level !== filter.level) {
            return false;
          }

          // Source filter
          if (filter.source && log.source !== filter.source) {
            return false;
          }

          // Search filter
          if (filter.search) {
            const searchLower = filter.search.toLowerCase();
            return (
              log.message.toLowerCase().includes(searchLower) ||
              log.source.toLowerCase().includes(searchLower)
            );
          }

          return true;
        });
      },
    }),
    { name: 'LogStore' }
  )
);
