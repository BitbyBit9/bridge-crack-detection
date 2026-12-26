import React, { useState, useEffect, useRef } from 'react';
import { api } from '../services/api';
import { ChatMessage } from '../types';
import { DisclaimerBanner } from '../components/DisclaimerBanner';
import { 
  Bot, 
  Send, 
  User, 
  Sparkles, 
  BookOpen, 
  CheckCircle, 
  Layers,
  Database,
  ArrowRight
} from 'lucide-react';

export const AIAssistant: React.FC = () => {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState<string>('');
  const [loading, setLoading] = useState<boolean>(false);
  const messagesEndRef = useRef<HTMLDivElement | null>(null);

  const presetQuestions = [
    "Summarize the latest bridge inspection.",
    "Which bridge has the most recorded defects?",
    "Explain how preliminary crack severity is calculated.",
    "Compare recent inspection findings.",
    "What are ACI 224R permissible crack widths for concrete bridges?"
  ];

  useEffect(() => {
    async function loadInitial() {
      try {
        const history = await api.getChatHistory();
        if (history && history.length > 0) {
          setMessages(history);
        } else {
          setMessages([
            {
              role: 'assistant',
              content: (
                "Hello! I am your AI Bridge Inspection Assistant. I am grounded in your project's " +
                "PostgreSQL inspection database and bridge engineering guidelines (IRC SP-18, ACI 224R, FHWA BIM). " +
                "Ask me about any bridge asset, inspection timeline, or crack severity criteria."
              )
            }
          ]);
        }
      } catch (err) {
        console.error(err);
      }
    }
    loadInitial();
  }, []);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const handleSend = async (textToSend?: string) => {
    const text = textToSend || input;
    if (!text.trim() || loading) return;

    const userMsg: ChatMessage = { role: 'user', content: text };
    setMessages(prev => [...prev, userMsg]);
    setInput('');
    setLoading(true);

    try {
      const response = await api.sendChatMessage(text);
      setMessages(prev => [...prev, response]);
    } catch (err) {
      setMessages(prev => [
        ...prev, 
        { role: 'assistant', content: "Sorry, I encountered an error querying the bridge inspection database." }
      ]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <DisclaimerBanner />

      <div className="flex flex-col md:flex-row justify-between items-start md:items-center gap-4">
        <div>
          <h2 className="text-xl font-bold text-slate-800">RAG Bridge Engineering Assistant</h2>
          <p className="text-xs text-slate-500 mt-1">Contextually grounded in real database inspections and structural crack engineering specifications.</p>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-4 gap-6">
        {/* Preset Queries Sidebar */}
        <div className="space-y-3">
          <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-sm space-y-3">
            <h3 className="text-xs font-bold text-slate-800 uppercase tracking-wider flex items-center">
              <Sparkles className="w-3.5 h-3.5 mr-1.5 text-blue-600" /> Grounded Presets
            </h3>
            <div className="space-y-2">
              {presetQuestions.map((q, idx) => (
                <button
                  key={idx}
                  onClick={() => handleSend(q)}
                  className="w-full text-left p-2.5 rounded-lg border border-slate-200/80 bg-slate-50 hover:bg-blue-50 hover:border-blue-300 text-slate-700 text-[11px] font-medium transition-all leading-snug flex items-center justify-between"
                >
                  <span>{q}</span>
                  <ArrowRight className="w-3 h-3 text-slate-400 flex-shrink-0 ml-1" />
                </button>
              ))}
            </div>
          </div>

          <div className="bg-blue-50 border border-blue-200 p-4 rounded-xl text-[11px] text-blue-800 space-y-2">
            <span className="font-bold flex items-center">
              <Database className="w-3.5 h-3.5 mr-1 text-blue-600" /> Zero Hallucination Guarantee
            </span>
            <p className="leading-relaxed">
              Responses are anchored directly to PostgreSQL database inspection records and verified domain guidelines.
            </p>
          </div>
        </div>

        {/* Chat Window */}
        <div className="lg:col-span-3 bg-white rounded-xl border border-slate-200 shadow-sm flex flex-col h-[560px]">
          {/* Chat Messages Log */}
          <div className="flex-1 overflow-y-auto p-5 space-y-4">
            {messages.map((msg, i) => (
              <div
                key={i}
                className={`flex space-x-3 max-w-[85%] ${
                  msg.role === 'user' ? 'ml-auto flex-row-reverse space-x-reverse' : ''
                }`}
              >
                <div
                  className={`w-8 h-8 rounded-full flex items-center justify-center flex-shrink-0 text-white shadow-sm ${
                    msg.role === 'user' ? 'bg-slate-700' : 'bg-blue-600'
                  }`}
                >
                  {msg.role === 'user' ? <User className="w-4 h-4" /> : <Bot className="w-4 h-4" />}
                </div>

                <div className="space-y-2">
                  <div
                    className={`p-3.5 rounded-2xl text-xs leading-relaxed ${
                      msg.role === 'user'
                        ? 'bg-blue-600 text-white rounded-tr-none'
                        : 'bg-slate-100 text-slate-800 rounded-tl-none whitespace-pre-wrap'
                    }`}
                  >
                    {msg.content}
                  </div>

                  {msg.sources && msg.sources.length > 0 && (
                    <div className="flex flex-wrap gap-1.5 pt-1">
                      {msg.sources.map((src, sIdx) => (
                        <span
                          key={sIdx}
                          className="inline-flex items-center text-[10px] bg-slate-100 border border-slate-200 text-slate-600 px-2 py-0.5 rounded"
                        >
                          <BookOpen className="w-3 h-3 mr-1 text-blue-500" />
                          {src.title}
                        </span>
                      ))}
                    </div>
                  )}
                </div>
              </div>
            ))}
            {loading && (
              <div className="flex space-x-3 max-w-[85%]">
                <div className="w-8 h-8 rounded-full bg-blue-600 flex items-center justify-center text-white">
                  <Bot className="w-4 h-4" />
                </div>
                <div className="bg-slate-100 p-3.5 rounded-2xl rounded-tl-none text-xs text-slate-500 flex items-center space-x-2">
                  <div className="w-2 h-2 rounded-full bg-blue-600 animate-ping" />
                  <span>Synthesizing grounded inspection answer...</span>
                </div>
              </div>
            )}
            <div ref={messagesEndRef} />
          </div>

          {/* Input Bar */}
          <div className="p-4 border-t border-slate-200 bg-slate-50 rounded-b-xl flex items-center space-x-2">
            <input
              type="text"
              placeholder="Ask a bridge question (e.g., 'Summarize latest inspection on Sangam Road Flyover')..."
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={(e) => e.key === 'Enter' && handleSend()}
              className="flex-1 bg-white border border-slate-200 rounded-lg px-4 py-2.5 text-xs focus:ring-2 focus:ring-blue-500 focus:outline-none"
            />
            <button
              onClick={() => handleSend()}
              disabled={loading || !input.trim()}
              className="px-4 py-2.5 bg-blue-600 hover:bg-blue-700 disabled:bg-slate-300 text-white rounded-lg text-xs font-semibold flex items-center transition-colors"
            >
              <Send className="w-4 h-4 mr-1.5" /> Send
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};

