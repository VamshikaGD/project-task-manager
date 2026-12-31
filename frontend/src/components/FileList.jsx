import { useEffect, useRef, useState } from "react";

import { deleteFile, downloadFile, getFiles, uploadFile } from "../api/client";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import ErrorState from "./ErrorState";
import LoadingState from "./LoadingState";

const MAX_FILE_SIZE = 10 * 1024 * 1024;
const TYPE_LABELS = { "image/png": "PNG", "image/jpeg": "JPEG", "image/webp": "WebP", "application/pdf": "PDF" };

function formatSize(bytes) {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${Math.round(bytes / 1024)} KB`;
  return `${(bytes / 1024 / 1024).toFixed(1)} MB`;
}

// The image comes from the API client, not a direct link, so an expired
// session is refreshed first.
function ImagePreview({ file }) {
  const [url, setUrl] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    let objectUrl = "";
    downloadFile(file.id)
      .then((blob) => {
        if (!active) return;
        objectUrl = URL.createObjectURL(blob);
        setUrl(objectUrl);
      })
      .catch((requestError) => active && setError(requestError.message));
    return () => {
      active = false;
      URL.revokeObjectURL(objectUrl);
    };
  }, [file.id]);

  if (error) return <p className="form-error" role="alert">{error}</p>;
  if (!url) return <p className="file-details">Loading preview...</p>;
  return <img className="file-preview" src={url} alt={file.name} onError={() => setError("This image cannot be shown.")} />;
}

// owner is "projects/5" or "tasks/7".
export default function FileList({ owner, isArchived }) {
  const { user } = useAuth();
  const showToast = useToast();
  const fileInput = useRef(null);
  const [files, setFiles] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [uploading, setUploading] = useState(false);
  const [previewId, setPreviewId] = useState(null);

  async function loadFiles() {
    setError("");
    try {
      setFiles(await getFiles(owner));
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadFiles();
  }, [owner]);

  async function handleUpload(event) {
    const file = event.target.files[0];
    // Lets the user pick the same file again.
    event.target.value = "";
    if (!file) return;
    if (file.size > MAX_FILE_SIZE) {
      showToast("The file is too large. The limit is 10 MB", "error");
      return;
    }
    setUploading(true);
    try {
      await uploadFile(owner, file);
      showToast("File added");
      await loadFiles();
    } catch (requestError) {
      showToast(requestError.message, "error");
    } finally {
      setUploading(false);
    }
  }

  async function handleDownload(file) {
    try {
      const url = URL.createObjectURL(await downloadFile(file.id));
      const link = document.createElement("a");
      link.href = url;
      link.download = file.name;
      link.click();
      // Give the browser time to start the download.
      setTimeout(() => URL.revokeObjectURL(url), 10000);
    } catch (requestError) {
      showToast(requestError.message, "error");
    }
  }

  async function handleDelete(file) {
    if (!window.confirm(`Delete “${file.name}”? This cannot be undone.`)) return;
    try {
      await deleteFile(file.id);
      showToast("File deleted");
      await loadFiles();
    } catch (requestError) {
      showToast(requestError.message, "error");
    }
  }

  return (
    <section className="file-section">
      <div className="section-header">
        <h2>Files</h2>
        {!isArchived && <div className="section-tools">
          <span className="file-details">PNG, JPEG, WebP or PDF, up to 10 MB</span>
          <input ref={fileInput} type="file" hidden accept=".png,.jpg,.jpeg,.webp,.pdf" onChange={handleUpload} />
          <button type="button" className="primary-button" onClick={() => fileInput.current.click()} disabled={uploading}>
            {uploading ? "Uploading..." : "＋ Add file"}
          </button>
        </div>}
      </div>

      {loading && <LoadingState label="Loading files..." />}
      {!loading && error && <ErrorState message={error} onRetry={loadFiles} />}
      {!loading && !error && files.length === 0 && <p className="state-message">No files yet.</p>}
      {!error && files.map((file) => (
        <article key={file.id} className="file-item">
          <div className="file-info">
            <strong>{file.name}</strong>
            <span className="file-details">
              {TYPE_LABELS[file.content_type]} · {formatSize(file.size)} · {file.uploader_name} · {new Date(file.created_at).toLocaleString()}
              {file.task_title && ` · Task: ${file.task_title}`}
            </span>
          </div>
          <div className="task-actions">
            {file.content_type.startsWith("image/") && <button type="button" onClick={() => setPreviewId(previewId === file.id ? null : file.id)}>
              {previewId === file.id ? "Hide preview" : "Preview"}
            </button>}
            <button type="button" onClick={() => handleDownload(file)}>Download</button>
            {!isArchived && (user.role === "admin" || file.uploader_id === user.id) && <button type="button" className="delete-task" aria-label={`Delete ${file.name}`} onClick={() => handleDelete(file)}>×</button>}
          </div>
          {previewId === file.id && <ImagePreview file={file} />}
        </article>
      ))}
    </section>
  );
}
