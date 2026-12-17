import { useState } from 'react';
import { ChatPanel } from '@/components/chat/ChatPanel';
import { Card } from '@/components/ui/Card';
import type { ChatMessage } from '@/types';

interface ChatbotTabProps {
  resultId: number;
}

export function ChatbotTab({ resultId }: ChatbotTabProps) {
  const [messages, setMessages] = useState<ChatMessage[]>([]);

  return (
    <Card className="h-[600px] overflow-hidden flex flex-col">
      <ChatPanel
        resultId={resultId}
        messages={messages}
        setMessages={setMessages}
        placeholder="Ask me anything about your resume..."
        emptyHint="Ask about your skills, experience, or how to improve your resume for a specific role."
      />
    </Card>
  );
}
