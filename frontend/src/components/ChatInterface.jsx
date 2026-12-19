import { useEffect, useRef, useState } from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { FiArrowUp, FiCopy, FiCheck, FiExternalLink, FiMenu, FiPlus } from 'react-icons/fi';

const IDEAS = [
  { t: 'Summarize', d: 'Give me the main points in five bullets' },
  { t: 'Explain', d: 'Explain the key terms in simple words' },
  { t: 'Find numbers', d: 'Which dates, amounts or limits are mentioned?' },
  { t: 'Check a rule', d: 'What deadlines or conditions apply?' },
];

function parseSources(text = '') {
  return text.split('\n').map((l) => l.trim()).filter(Boolean).map((line) => {
    const doc = line.match(/^[-*]\s+\*\*(.+?),\s*Page\s+(\d+)\*\*:\s*(.*)$/);
    if (doc) return { type: 'doc', file: doc[1], page: doc[2], snippet: doc[3] };
    const web = line.match(/^[-*]\s+\[(.+?)\]\((https?:\/\/[^)]+)\)$/);
    if (web) return { type: 'web', title: web[1], url: web[2] };
    return null;
  }).filter(Boolean);
}

function Sources({ source }) {
  const [open, setOpen] = useState(null);
  const items = parseSources(source);
  if (!items.length) return null;
  return (
    <div className="sources">
      <div className="chips">
        {items.map((it, i) =>
          it.type === 'web' ? (
            <a key={i} className="chip" href={it.url} target="_blank" rel="noreferrer">
              <span className="chip-t">{it.title}</span><FiExternalLink size={12} />
            </a>
          ) : (
            <button key={i} className={`chip ${open === i ? 'on' : ''}`} aria-expanded={open === i} onClick={() => setOpen(open === i ? null : i)}>
              <span className="pg">p.{it.page}</span><span className="chip-t">{it.file}</span>
            </button>
          )
        )}
      </div>
      {open !== null && items[open]?.type === 'doc' && <p className="snippet">{items[open].snippet}</p>}
    </div>
  );
}

function Copy({ text }) {
  const [done, setDone] = useState(false);
  return (
    <button
      className="icon sm"
      aria-label="Copy answer"
      onClick={() => { navigator.clipboard?.writeText(text); setDone(true); setTimeout(() => setDone(false), 1500); }}
    >
      {done ? <FiCheck size={14} /> : <FiCopy size={14} />}
    </button>
  );
}

export default function ChatInterface({ messages, query, setQuery, onSend, loading, ready, indexed, onNew, onMenu, files, onAdd, onIndex, status }) {
  const end = useRef(null);
  useEffect(() => {
    const calm = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    end.current?.scrollIntoView({ behavior: calm ? 'auto' : 'smooth', block: 'end' });
  }, [messages, loading]);

  return (
    <main className="main">
      <header className="top">
        <button className="icon menu" onClick={onMenu} aria-label="Open files"><FiMenu size={20} /></button>
        <span className={`crumb ${ready ? 'on' : ''}`}>{status.state === 'indexing' ? 'Indexing...' : ready ? `${indexed.length} ${indexed.length === 1 ? 'file' : 'files'} indexed` : 'No files yet'}</span>
        {messages.length > 0 && <button className="ghost" onClick={onNew}><FiPlus size={15} /> New chat</button>}
      </header>

      <div className="scroll">
        <div className="col">
          {messages.length === 0 ? (
            <section className="hero">
              <h1>{status.state === 'indexing' ? 'Reading your documents' : 'What do you want to know from your documents?'}</h1>
              <p>Answers cite the file and page they come from.</p>
              {ready ? (
                <div className="ideas">
                  {IDEAS.map((x) => (
                    <button key={x.t} onClick={() => onSend(x.d)}>
                      <strong>{x.t}</strong><span>{x.d}</span>
                    </button>
                  ))}
                </div>
              ) : (
                <p className="start">
                  {status.state === 'indexing' ? 'Indexing your files. This can take up to a minute.' : 'Add a PDF from the left panel to get started.'}
                </p>
              )}
            </section>
          ) : (
            messages.map((m, i) =>
              m.role === 'user' ? (
                <div className="turn user" key={i}><div className="bubble">{m.content}</div></div>
              ) : (
                <div className={`turn ai ${m.error ? 'err' : ''}`} key={i}>
                  <span className="avatar">F</span>
                  <div className="body">
                    <div className="prose"><ReactMarkdown remarkPlugins={[remarkGfm]}>{m.content}</ReactMarkdown></div>
                    {m.source && <Sources source={m.source} />}
                    {!m.error && <Copy text={m.content} />}
                  </div>
                </div>
              )
            )
          )}
          {loading && (
            <div className="turn ai" role="status" aria-label="Working on your answer">
              <span className="avatar">F</span>
              <div className="body"><div className="dots"><i /><i /><i /></div></div>
            </div>
          )}
          <div ref={end} />
        </div>
      </div>

      <div className="dock">
        <form className="composer" onSubmit={(e) => { e.preventDefault(); onSend(); }}>
          <input
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder={ready ? 'Ask about your documents' : 'Ask anything, or add a PDF first'}
            aria-label="Your question"
          />
          <button type="submit" className="send" disabled={loading || !query.trim()} aria-label="Send"><FiArrowUp size={18} /></button>
        </form>
        <p className="fine">Answers can contain mistakes. Check the cited pages.</p>
      </div>
    </main>
  );
}