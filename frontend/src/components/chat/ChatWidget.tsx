import { useEffect, useState } from 'react';
import { MessageSquare, X, Bot } from 'lucide-react';
import { ChatPanel } from './ChatPanel';
import { useResult } from '@/context/ResultContext';
import type { ChatMessage } from '@/types';
import { APP_KEYS, storage } from '@/lib/storage';

// Chat threads are scoped per-resume — without this, the widget kept a
// single global history, so asking about résumé B would still send A's
// transcript as conversation context (and vice versa) after switching.
function chatKeyFor(resultId: number | null | undefined): string {
  return resultId != null ? `${APP_KEYS.chatHistory}_${resultId}` : APP_KEYS.chatHistory;
}

export function ChatWidget() {
  const [open, setOpen] = useState(false);
  const { result, isGuest } = useResult();
  const activeKey = chatKeyFor(result?.result_id);

  const [messages, setMessages] = useState<ChatMessage[]>(() => {
    return storage.getJSON<ChatMessage[]>(activeKey) || [];
  });

  // Active resume changed (including logout, which clears `result`) — load
  // that resume's own thread instead of continuing the previous one.
  useEffect(() => {
    setMessages(storage.getJSON<ChatMessage[]>(activeKey) || []);
  }, [activeKey]);

  useEffect(() => {
    storage.setJSON(activeKey, messages);
  }, [activeKey, messages]);

  useEffect(() => {
    const onLogout = () => {
      storage.remove(APP_KEYS.chatHistory);
      setMessages([]);
    };
    window.addEventListener('resumeai:logout', onLogout);
    return () => window.removeEventListener('resumeai:logout', onLogout);
  }, []);

  return (
    <>
      {!open && (
        <button
          onClick={() => setOpen(true)}
          aria-label="Open chat assistant"
          className="fixed bottom-5 right-5 z-[150] h-14 w-14 rounded-full bg-sky-600 hover:bg-sky-500 text-white shadow-xl shadow-sky-600/30 flex items-center justify-center transition-all hover:scale-105 active:scale-95 animate-scale-in"
        >
          <MessageSquare size={24} />
          <span className="absolute -top-1 -right-1 h-3.5 w-3.5 rounded-full bg-emerald-400 border-2 border-white" />
        </button>
      )}

      {open && (
        <div className="fixed bottom-5 right-5 z-[150] w-[350px] h-[500px] max-w-[calc(100vw-2rem)] max-h-[calc(100vh-2rem)] bg-white border border-slate-200 rounded-2xl shadow-2xl flex flex-col overflow-hidden animate-slide-up">
          <div className="flex items-center justify-between px-4 py-3 border-b border-slate-200 bg-white/95 backdrop-blur">
            <div className="flex items-center gap-2.5">
              <div className="w-9 h-9 rounded-lg bg-sky-50 border border-sky-200 flex items-center justify-center">
                <Bot size={18} className="text-sky-600" />
              </div>
              <div>
                <p className="text-sm font-semibold text-slate-900">Resume Assistant</p>
                <p className="text-[11px] text-slate-500">{result ? 'Active resume context' : 'No resume active'}</p>
              </div>
            </div>
            <button
              onClick={() => setOpen(false)}
              aria-label="Close chat"
              className="h-8 w-8 rounded-lg hover:bg-slate-100 text-slate-500 hover:text-slate-800 flex items-center justify-center transition-colors"
            >
              <X size={18} />
            </button>
          </div>
          <div className="flex-1 overflow-hidden">
            <ChatPanel
              resultId={result?.result_id ?? null}
              messages={messages}
              setMessages={setMessages}
              compact
              guest={isGuest}
              emptyHint={result ? 'Ask anything about your resume.' : 'Upload a resume first to chat about it.'}
            />
          </div>
        </div>
      )}
    </>
  );
}