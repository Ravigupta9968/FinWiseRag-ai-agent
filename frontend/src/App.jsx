import { useState } from 'react';
import axios from 'axios';
import FileUpload from './components/FileUpload';
import ChatInterface from './components/ChatInterface';
import './index.css';

const API_URL = import.meta.env.VITE_API_URL || 'https://finwiserag-backend.onrender.com';

function getSessionId() {
  try {
    let id = localStorage.getItem('finwise_session');
    if (!id) {
      id = crypto.randomUUID();
      localStorage.setItem('finwise_session', id);
    }
    return id;
  } catch {
    return crypto.randomUUID();
  }
}
const HEADERS = { 'X-Session-Id': getSessionId() };

export default function App() {
  const [files, setFiles] = useState([]);
  const [indexed, setIndexed] = useState([]);
  const [suggestions, setSuggestions] = useState([]);
  const [messages, setMessages] = useState([]);
  const [query, setQuery] = useState('');
  const [loading, setLoading] = useState(false);
  const [status, setStatus] = useState({ state: 'idle', text: '' });
  const [drawer, setDrawer] = useState(false);

  const addFiles = (list) => {
    const pdfs = Array.from(list).filter((f) => f.name.toLowerCase().endsWith('.pdf'));
    if (pdfs.length) setFiles((prev) => [...prev, ...pdfs]);
  };

  const handleIndex = async () => {
    if (!files.length) return;
    setStatus({ state: 'indexing', text: 'Reading and indexing your files. The first request can take a minute.' });
    const body = new FormData();
    files.forEach((f) => body.append('files', f));
    try {
      const up = await axios.post(`${API_URL}/upload`, body, { headers: HEADERS });
      setSuggestions(up.data.suggestions || []);
      setIndexed(files.map((f) => f.name));
      setFiles([]);
      setMessages([]);
      setStatus({ state: 'ready', text: 'Ready. Ask anything about these files.' });
      setDrawer(false);
    } catch (err) {
      const detail = err.response?.data?.detail;
      setStatus({ state: 'error', text: typeof detail === 'string' ? detail : 'Upload failed. Check that the backend is running.' });
    }
  };

  const handleSend = async (override) => {
    const question = (typeof override === 'string' ? override : query).trim();
    if (!question || loading) return;
    const history = messages
      .filter((m) => !m.error)
      .slice(-6)
      .map((m) => ({ role: m.role, content: m.content }));
    setMessages([...messages, { role: 'user', content: question }]);
    setQuery('');
    setLoading(true);
    try {
      const res = await axios.post(`${API_URL}/chat`, { question, history }, { headers: HEADERS });
      setMessages((p) => [...p, { role: 'ai', content: res.data.response, source: res.data.source_context }]);
    } catch (err) {
      const limited = err.response?.status === 429;
      setMessages((p) => [...p, {
        role: 'ai',
        error: true,
        content: limited ? err.response.data.detail : 'Could not reach the server. Check your connection and try again.',
      }]);
    }
    setLoading(false);
  };

  return (
    <div className="app">
      <FileUpload
        files={files}
        setFiles={setFiles}
        onAdd={addFiles}
        indexed={indexed}
        status={status}
        onIndex={handleIndex}
        open={drawer}
        onClose={() => setDrawer(false)}
      />
      <ChatInterface
        messages={messages}
        query={query}
        setQuery={setQuery}
        onSend={handleSend}
        loading={loading}
        ready={indexed.length > 0}
        suggestions={suggestions}
        files={files}
        onAdd={addFiles}
        onIndex={handleIndex}
        status={status}
        indexed={indexed}
        onNew={() => setMessages([])}
        onMenu={() => setDrawer(true)}
      />
    </div>
  );
}