/**
 * HYBO-CityInsideOut: Origin / Data Management & Administrative Console
 * Supports:
 * - Multi-format Document Ingestion (PDF, DOCX, XLSX, XLS, CSV, TXT, JSON, PY, IPYNB, MD)
 * - Official Account Verification Queue (Approve / Reject)
 * - Audit Trail Explorer
 * - Hugging Face & Supabase System Configuration Inspector
 */

const AdminModule = {
  selectedFile: null,

  init() {
    this.setupDropzone();
    this.setupUploadForm();
  },

  setupDropzone() {
    const dropzone = document.getElementById('upload-dropzone');
    const fileInput = document.getElementById('file-input');

    if (!dropzone || !fileInput) return;

    dropzone.addEventListener('click', () => fileInput.click());

    fileInput.addEventListener('change', (e) => {
      if (e.target.files.length > 0) {
        this.handleFileSelected(e.target.files[0]);
      }
    });

    dropzone.addEventListener('dragover', (e) => {
      e.preventDefault();
      dropzone.classList.add('dragover');
    });

    dropzone.addEventListener('dragleave', () => {
      dropzone.classList.remove('dragover');
    });

    dropzone.addEventListener('drop', (e) => {
      e.preventDefault();
      dropzone.classList.remove('dragover');
      if (e.dataTransfer.files.length > 0) {
        this.handleFileSelected(e.dataTransfer.files[0]);
      }
    });
  },

  handleFileSelected(file) {
    this.selectedFile = file;
    const info = document.getElementById('selected-file-info');
    if (info) {
      info.style.display = 'block';
      info.innerHTML = `
        <div style="background: rgba(6, 182, 212, 0.1); border: 1px solid var(--accent-cyan); padding: 0.75rem 1rem; border-radius: var(--radius-sm); margin-top: 0.75rem; display: flex; justify-content: space-between; align-items: center;">
          <div>
            <strong>📄 ${file.name}</strong> 
            <span style="font-size: 0.75rem; color: var(--text-secondary); margin-left: 0.5rem;">(${(file.size / 1024).toFixed(1)} KB)</span>
          </div>
          <button class="btn btn-secondary" style="padding: 0.2rem 0.5rem; font-size: 0.75rem;" onclick="AdminModule.clearSelectedFile()">✕ Change</button>
        </div>
      `;
    }
  },

  clearSelectedFile() {
    this.selectedFile = null;
    const fileInput = document.getElementById('file-input');
    if (fileInput) fileInput.value = '';
    const info = document.getElementById('selected-file-info');
    if (info) info.style.display = 'none';
  },

  setupUploadForm() {
    const btn = document.getElementById('submit-upload-btn');
    if (!btn) return;

    btn.addEventListener('click', async () => {
      if (!this.selectedFile) {
        HYBO.showToast('Please select a file to ingest.', 'error');
        return;
      }

      if (!HYBO.token) {
        HYBO.showToast('Authentication required to upload documents.', 'error');
        HYBO.openAuthModal();
        return;
      }

      const formData = new FormData();
      formData.append('file', this.selectedFile);
      formData.append('department', document.getElementById('doc-department').value);
      formData.append('district', document.getElementById('doc-district').value);
      formData.append('category', document.getElementById('doc-category').value);
      formData.append('source', document.getElementById('doc-source').value);
      formData.append('source_url', document.getElementById('doc-url').value);
      formData.append('access_level', document.getElementById('doc-access-level').value);
      formData.append('required_role', document.getElementById('doc-required-role').value);

      this.updatePipelineProgress('upload');

      try {
        btn.disabled = true;
        btn.textContent = 'Processing Pipeline... ⏳';

        const res = await fetch('/api/documents/upload', {
          method: 'POST',
          headers: { 'Authorization': `Bearer ${HYBO.token}` },
          body: formData
        });

        if (res.ok) {
          const result = await res.json();
          this.updatePipelineProgress('indexed');
          HYBO.showToast(`Document "${result.filename}" successfully embedded & indexed into pgvector!`);
          this.clearSelectedFile();
          this.loadDocuments();
        } else {
          const err = await res.json();
          HYBO.showToast(err.detail || 'Upload failed', 'error');
          this.resetPipelineProgress();
        }
      } catch (e) {
        HYBO.showToast('Upload failed: ' + e.message, 'error');
        this.resetPipelineProgress();
      } finally {
        btn.disabled = false;
        btn.textContent = 'Initiate Document Ingestion Pipeline 🚀';
      }
    });
  },

  updatePipelineProgress(step) {
    const steps = ['upload', 'extract', 'chunk', 'embed', 'indexed'];
    const targetIdx = steps.indexOf(step);

    steps.forEach((s, idx) => {
      const el = document.getElementById(`step-${s}`);
      if (!el) return;
      el.classList.remove('completed', 'active');
      if (idx < targetIdx) {
        el.classList.add('completed');
      } else if (idx === targetIdx) {
        el.classList.add('active');
      }
    });
  },

  resetPipelineProgress() {
    ['upload', 'extract', 'chunk', 'embed', 'indexed'].forEach(s => {
      const el = document.getElementById(`step-${s}`);
      if (el) el.classList.remove('completed', 'active');
    });
  },

  async loadDocuments() {
    const tbody = document.getElementById('documents-table-body');
    if (!tbody) return;

    try {
      const headers = {};
      if (HYBO.token) headers['Authorization'] = `Bearer ${HYBO.token}`;

      const res = await fetch('/api/documents/list', { headers });
      if (res.ok) {
        const docs = await res.json();
        tbody.innerHTML = '';
        if (docs.length === 0) {
          tbody.innerHTML = '<tr><td colspan="7" style="text-align: center; color: var(--text-muted);">No documents available for your current permission level.</td></tr>';
          return;
        }

        docs.forEach(doc => {
          const tr = document.createElement('tr');
          const isConfidential = doc.access_level === 'CONFIDENTIAL_ADMIN';
          const isInternal = doc.access_level === 'OFFICIAL_INTERNAL';
          const badgeClass = isConfidential ? 'badge-danger' : (isInternal ? 'badge-warning' : 'badge-success');

          tr.innerHTML = `
            <td><strong>📄 ${doc.filename}</strong></td>
            <td>${doc.department}</td>
            <td><span class="badge ${badgeClass}">${doc.access_level}</span></td>
            <td>${doc.required_role}</td>
            <td><span class="badge badge-info">${doc.processing_status}</span></td>
            <td>${doc.version}</td>
            <td>
              ${HYBO.currentUser && HYBO.currentUser.role === 'ADMIN' ? 
                `<button class="btn btn-danger" style="padding: 0.2rem 0.5rem; font-size: 0.75rem;" onclick="AdminModule.deleteDoc('${doc.document_id}')">Delete</button>` 
                : `<span style="font-size: 0.75rem; color: var(--text-muted);">Protected</span>`}
            </td>
          `;
          tbody.appendChild(tr);
        });
      }
    } catch (e) {
      console.warn("Docs load failed:", e);
    }
  },

  async deleteDoc(docId) {
    if (!confirm('Are you sure you want to delete this document and all its pgvector embeddings?')) return;
    try {
      const res = await fetch(`/api/documents/${docId}`, {
        method: 'DELETE',
        headers: { 'Authorization': `Bearer ${HYBO.token}` }
      });
      if (res.ok) {
        HYBO.showToast('Document deleted successfully.');
        this.loadDocuments();
      }
    } catch (e) {
      HYBO.showToast('Delete failed: ' + e.message, 'error');
    }
  },

  async loadOfficialDocuments() {
    const container = document.getElementById('official-docs-container');
    if (!container) return;

    try {
      const headers = {};
      if (HYBO.token) headers['Authorization'] = `Bearer ${HYBO.token}`;

      const res = await fetch('/api/documents/list', { headers });
      if (res.ok) {
        const docs = await res.json();
        container.innerHTML = '';
        
        docs.forEach(doc => {
          const card = document.createElement('div');
          card.className = 'service-card';
          const isInternal = doc.access_level === 'OFFICIAL_INTERNAL';
          
          card.innerHTML = `
            <div>
              <div class="service-card-header">
                <span class="service-dept-tag">${doc.department}</span>
                <span class="badge ${isInternal ? 'badge-warning' : 'badge-success'}">${doc.access_level}</span>
              </div>
              <h3>${doc.filename}</h3>
              <p>Category: <strong>${doc.category}</strong> | District: <strong>${doc.district}</strong></p>
              <div class="service-contact-info">
                <div>Source: ${doc.source}</div>
                <div>Status: <span class="badge badge-info">${doc.processing_status}</span> (v${doc.version})</div>
              </div>
            </div>
            <div style="display: flex; gap: 0.5rem; margin-top: 0.5rem;">
              <button class="btn btn-secondary" style="flex-grow: 1; font-size: 0.75rem;" onclick="ChatModule.openWithPrompt('Explain the key procedures in document: ${doc.filename}')">
                Query with RAG 💬
              </button>
            </div>
          `;
          container.appendChild(card);
        });
      }
    } catch (e) {
      console.warn("Official docs load failed:", e);
    }
  },

  async loadPendingOfficials() {
    const tbody = document.getElementById('pending-officials-body');
    if (!tbody) return;

    if (!HYBO.token || (HYBO.currentUser && HYBO.currentUser.role !== 'ADMIN')) {
      tbody.innerHTML = '<tr><td colspan="7" style="text-align: center; color: var(--text-muted);">Admin privileges required to view the official verification queue.</td></tr>';
      return;
    }

    try {
      const res = await fetch('/api/admin/pending-officials', {
        headers: { 'Authorization': `Bearer ${HYBO.token}` }
      });
      if (res.ok) {
        const list = await res.json();
        tbody.innerHTML = '';
        if (list.length === 0) {
          tbody.innerHTML = '<tr><td colspan="7" style="text-align: center; color: #34d399;">✅ No pending official accounts awaiting verification.</td></tr>';
          return;
        }

        list.forEach(item => {
          const tr = document.createElement('tr');
          tr.innerHTML = `
            <td><strong>${item.full_name}</strong></td>
            <td>${item.email}</td>
            <td><code style="color: var(--accent-cyan);">${item.gov_employee_id || 'N/A'}</code></td>
            <td>${item.department}</td>
            <td>${item.designation}</td>
            <td><span class="badge badge-warning">Pending Approval</span></td>
            <td>
              <div style="display: flex; gap: 0.35rem;">
                <button class="btn btn-success" style="padding: 0.2rem 0.55rem; font-size: 0.75rem;" onclick="AdminModule.decideOfficial('${item.id}', 'approve')">Approve</button>
                <button class="btn btn-danger" style="padding: 0.2rem 0.55rem; font-size: 0.75rem;" onclick="AdminModule.decideOfficial('${item.id}', 'reject')">Reject</button>
              </div>
            </td>
          `;
          tbody.appendChild(tr);
        });
      }
    } catch (e) {
      console.warn("Pending officials load failed:", e);
    }
  },

  async decideOfficial(userId, decision) {
    try {
      const res = await fetch('/api/admin/verify-official', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${HYBO.token}`
        },
        body: JSON.stringify({
          user_id: userId,
          decision: decision
        })
      });

      if (res.ok) {
        const data = await res.json();
        HYBO.showToast(data.message);
        this.loadPendingOfficials();
        this.loadAuditLogs();
      } else {
        const err = await res.json();
        HYBO.showToast(err.detail || 'Decision failed', 'error');
      }
    } catch (e) {
      HYBO.showToast('Action failed: ' + e.message, 'error');
    }
  },

  async loadAuditLogs() {
    const tbody = document.getElementById('audit-logs-body');
    if (!tbody) return;

    if (!HYBO.token) return;

    try {
      const res = await fetch('/api/admin/audit-logs?limit=25', {
        headers: { 'Authorization': `Bearer ${HYBO.token}` }
      });
      if (res.ok) {
        const logs = await res.json();
        tbody.innerHTML = '';
        logs.forEach(log => {
          const tr = document.createElement('tr');
          const isSuccess = log.status === 'SUCCESS';
          tr.innerHTML = `
            <td><span style="font-size: 0.75rem; color: var(--text-muted);">${new Date(log.created_at).toLocaleTimeString()}</span></td>
            <td><strong>${log.action}</strong></td>
            <td><span class="badge badge-info">${log.user_role}</span></td>
            <td>${log.resource_type}</td>
            <td><span class="badge ${isSuccess ? 'badge-success' : 'badge-danger'}">${log.status}</span></td>
            <td><code style="font-size: 0.75rem;">${JSON.stringify(log.details)}</code></td>
          `;
          tbody.appendChild(tr);
        });
      }
    } catch (e) {
      console.warn("Audit logs load failed:", e);
    }
  },

  async loadSystemConfig() {
    const container = document.getElementById('system-config-display');
    if (!container) return;

    if (!HYBO.token) return;

    try {
      const res = await fetch('/api/admin/system-config', {
        headers: { 'Authorization': `Bearer ${HYBO.token}` }
      });
      if (res.ok) {
        const cfg = await res.json();
        container.innerHTML = `
          <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); gap: 1rem;">
            <div class="stat-card">
              <span class="stat-label">Hugging Face LLM Model</span>
              <span style="font-size: 0.95rem; font-weight: 700; color: #fde047; margin-top: 0.3rem;">${cfg.hf_llm_model}</span>
              <span style="font-size: 0.7rem; color: var(--text-muted); margin-top: 0.2rem;">Configured via HF_LLM_MODEL</span>
            </div>
            <div class="stat-card">
              <span class="stat-label">Multilingual Embedding Model</span>
              <span style="font-size: 0.95rem; font-weight: 700; color: #38bdf8; margin-top: 0.3rem;">${cfg.hf_embedding_model}</span>
              <span style="font-size: 0.7rem; color: var(--text-muted); margin-top: 0.2rem;">${cfg.embedding_dimensions} Dimensions (En, Te, Hi, Ur)</span>
            </div>
            <div class="stat-card">
              <span class="stat-label">Database & Vector Engine</span>
              <span style="font-size: 0.95rem; font-weight: 700; color: #34d399; margin-top: 0.3rem;">
                ${cfg.supabase_configured ? 'Supabase pgvector (Cloud)' : 'Local pgvector SQLite Adapter'}
              </span>
              <span style="font-size: 0.7rem; color: var(--text-muted); margin-top: 0.2rem;">Storage: ${cfg.supabase_storage_bucket}</span>
            </div>
            <div class="stat-card">
              <span class="stat-label">Supported Ingestion Formats</span>
              <span style="font-size: 0.85rem; font-weight: 600; color: var(--text-primary); margin-top: 0.3rem;">
                ${cfg.supported_file_extensions.join(', ').toUpperCase()}
              </span>
              <span style="font-size: 0.7rem; color: var(--text-muted); margin-top: 0.2rem;">Chunk size: ${cfg.chunk_size} chars (overlap: ${cfg.chunk_overlap})</span>
            </div>
          </div>
        `;
      }
    } catch (e) {
      console.warn("System config load failed:", e);
    }
  }
};

window.addEventListener('DOMContentLoaded', () => AdminModule.init());
