import { useState } from 'react';
import { FiFileText, FiX, FiCheck, FiAlertCircle, FiLoader, FiPlus } from 'react-icons/fi';

export default function FileUpload({ files, setFiles, onAdd, indexed, status, onIndex, open, onClose }) {
  const [over, setOver] = useState(false);
  const busy = status.state === 'indexing';

  const add = onAdd;

  return (
    <>
      {open && <div className="scrim" onClick={onClose} />}
      <aside className={`side ${open ? 'open' : ''}`}>
        <div className="brand">
          <span className="logo">F</span>
          <div>
            <strong>FinWise</strong>
            <small>Document assistant</small>
          </div>
        </div>

        <label
          className={`drop ${over ? 'over' : ''}`}
          onDragOver={(e) => { e.preventDefault(); setOver(true); }}
          onDragLeave={() => setOver(false)}
          onDrop={(e) => { e.preventDefault(); setOver(false); add(e.dataTransfer.files); }}
        >
          <span className="drop-icon"><FiPlus size={18} /></span>
          <span className="drop-title">Add PDF files</span>
          <span className="drop-sub">Drag and drop, or browse. 15 MB each.</span>
          <input className="sr-only" type="file" accept=".pdf" multiple onChange={(e) => { add(e.target.files); e.target.value = ''; }} />
        </label>

        {files.length > 0 && (
          <>
            <h2 className="label">Ready to index</h2>
            <ul className="files">
              {files.map((f, i) => (
                <li key={`${f.name}-${i}`}>
                  <FiFileText size={16} />
                  <span className="fname" title={f.name}>{f.name}</span>
                  <span className="fsize">{(f.size / 1048576).toFixed(1)} MB</span>
                  <button className="icon" aria-label={`Remove ${f.name}`} onClick={() => setFiles((p) => p.filter((_, j) => j !== i))}>
                    <FiX size={14} />
                  </button>
                </li>
              ))}
            </ul>
            <button className="btn" onClick={onIndex} disabled={busy}>
              {busy ? 'Indexing...' : files.length > 1 ? `Index ${files.length} files` : 'Index file'}
            </button>
            {busy && <div className="bar" aria-hidden="true" />}
          </>
        )}

        {status.text && (
          <p className={`status ${status.state}`} aria-live="polite">
            {busy && <FiLoader className="spin" size={15} />}
            {status.state === 'ready' && <FiCheck size={15} />}
            {status.state === 'error' && <FiAlertCircle size={15} />}
            <span>{status.text}</span>
          </p>
        )}

        {indexed.length > 0 && (
          <>
            <h2 className="label">In this chat</h2>
            <ul className="files indexed">
              {indexed.map((n) => (
                <li key={n}><FiFileText size={16} /><span className="fname" title={n}>{n}</span></li>
              ))}
            </ul>
          </>
        )}

        <p className="note">A new index replaces the previous files. Web search is used only when your files do not cover the question.</p>
      </aside>
    </>
  );
}