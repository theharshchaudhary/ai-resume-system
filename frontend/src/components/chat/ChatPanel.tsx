import { useEffect, useRef, useState } from 'react';
import { Send, Bot, User, AlertCircle } from 'lucide-react';
import { api, ApiError } from '@/lib/api';
import { useToast } from '@/context/ToastContext';
import type { ChatMessage } from '@/types';

interface ChatPanelProps {
  resultId: number | null;
  messages: ChatMessage[];
  setMessages: (m: ChatMessage[]) => void;
  placeholder?: string;
  emptyHint?: string;
  compact?: boolean;
  guest?: boolean;
}

export function ChatPanel({ resultId, messages, setMessages, placeholder = 'Ask me anything about your resume...', emptyHint, compact = false, guest = false }: ChatPanelProps) {
  const [input, setInput] = useState('');
  const [typing, setTyping] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const scrollRef = useRef<HTMLDivElement>(null);
  const { toast } = useToast();

  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [messages, typing]);

  const send = async () => {
    const text = input.trim();
    if (!text || typing) return;

    if (resultId === null || resultId === undefined) {
      setError('Upload a resume first to chat about it');
      return;
    }
    setError(null);
    const newMessages = [...messages, { role: 'user' as const, content: text }];
    setMessages(newMessages);
    setInput('');
    setTyping(true);

    try {
      const history = newMessages.slice(0, -1).map((m) => ({ role: m.role, content: m.content }));
      const res = guest
        ? await api.askGuestChatbot(resultId, text, history)
        : await api.askChatbot(resultId, text, history);
      setMessages([...newMessages, { role: 'assistant', content: res.message || res.response || "No response from server." }]);
    } catch (e) {
      const msg = e instanceof ApiError ? e.detail : 'Could not connect to server. Make sure the backend is running.';
      toast(msg, 'error');
      setError(msg);
    } finally {
      setTyping(false);
    }
  };

  const handleKey = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      send();
    }
  };

  return (
    <div className="flex flex-col h-full">
      <div ref={scrollRef} className={`flex-1 overflow-y-auto px-4 ${compact ? 'py-3' : 'py-5'} space-y-4`}>
        {messages.length === 0 && !typing && (
          <div className="flex flex-col items-center justify-center h-full text-center py-10">
            <div className="w-14 h-14 rounded-2xl bg-sky-50 border border-sky-200 flex items-center justify-center mb-4">
              <Bot size={26} className="text-sky-600" />
            </div>
            <p className="text-slate-700 font-medium">Resume Assistant</p>
            <p className="text-sm text-slate-500 mt-1 max-w-xs">
              {emptyHint || (resultId === null ? 'Upload a resume first to chat about it' : 'Ask about your skills, experience, or how to improve your resume.')}
            </p>
          </div>
        )}

        {messages.map((m, i) => (
          <div key={i} className={`flex gap-2.5 ${m.role === 'user' ? 'justify-end' : 'justify-start'} animate-fade-in`}>
            {m.role === 'assistant' && (
              <div className="w-8 h-8 rounded-lg bg-sky-50 border border-sky-200 flex items-center justify-center shrink-0 mt-0.5">
                <Bot size={16} className="text-sky-600" />
              </div>
            )}
            <div
              className={`max-w-[80%] rounded-2xl px-4 py-2.5 text-sm leading-relaxed ${
                m.role === 'user'
                  ? 'bg-sky-600 text-white rounded-br-sm'
                  : 'bg-slate-100 text-slate-800 rounded-bl-sm border border-slate-200'
              }`}
            >
              {m.content}
            </div>
            {m.role === 'user' && (
              <div className="w-8 h-8 rounded-lg bg-slate-100 border border-slate-200 flex items-center justify-center shrink-0 mt-0.5">
                <User size={16} className="text-slate-500" />
              </div>
            )}
          </div>
        ))}

        {typing && (
          <div className="flex gap-2.5 justify-start animate-fade-in">
            <div className="w-8 h-8 rounded-lg bg-sky-50 border border-sky-200 flex items-center justify-center shrink-0 mt-0.5">
              <Bot size={16} className="text-sky-600" />
            </div>
            <div className="bg-slate-100 rounded-2xl rounded-bl-sm border border-slate-200 px-4 py-3.5 flex items-center gap-1.5">
              <span className="w-2 h-2 rounded-full bg-slate-400 typing-dot" style={{ animationDelay: '0ms' }} />
              <span className="w-2 h-2 rounded-full bg-slate-400 typing-dot" style={{ animationDelay: '200ms' }} />
              <span className="w-2 h-2 rounded-full bg-slate-400 typing-dot" style={{ animationDelay: '400ms' }} />
            </div>
          </div>
        )}
      </div>

      {error && (
        <div className="mx-4 mb-2 flex items-center gap-2 text-xs text-red-600 bg-red-50 border border-red-200 rounded-lg px-3 py-2">
          <AlertCircle size={14} /> {error}
        </div>
      )}

      <div className="border-t border-slate-200 p-3 flex items-center gap-2">
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={handleKey}
          placeholder={placeholder}
          aria-label="Chat message"
          className="flex-1 h-11 rounded-xl bg-white border border-slate-300 text-slate-900 placeholder:text-slate-400 px-4 text-sm focus:outline-none focus:ring-2 focus:ring-sky-500/40 focus:border-sky-500 transition-all"
        />
        <button
          onClick={send}
          disabled={!input.trim() || typing}
          aria-label="Send message"
          className="h-11 w-11 shrink-0 rounded-xl bg-sky-600 hover:bg-sky-500 text-white flex items-center justify-center transition-all disabled:opacity-40 disabled:cursor-not-allowed active:scale-95 shadow-md shadow-sky-600/20"
        >
          <Send size={18} />
        </button>
      </div>
    </div>
  );
}
