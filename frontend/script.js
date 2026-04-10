const chatFeed = document.getElementById('chatFeed');
const userInput = document.getElementById('userInput');
const sendBtn = document.getElementById('sendBtn');

// Set input value when clicking suggestion chips
function setInput(text) {
    userInput.value = text;
    userInput.focus();
}

// Format markdown-like code blocks and newlines to HTML
function formatResponse(text) {
    // Replace newlines with <br>
    let formatted = text.replace(/\n/g, '<br>');
    // Bold markdown ** text
    formatted = formatted.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>');
    return `<p>${formatted}</p>`;
}

async function handleSend() {
    const text = userInput.value.trim();
    if (!text) return;

    // 1. Add User Message to UI
    appendMessage(text, 'user');
    userInput.value = '';
    sendBtn.disabled = true;

    // 2. Add Loading Indicator
    const loaderId = appendLoading();
    chatFeed.scrollTop = chatFeed.scrollHeight;

    try {
        // 3. Send HTTP Request to FastAPI Backend
        const response = await fetch('http://localhost:8000/chat', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ message: text })
        });

        if (!response.ok) {
            throw new Error(`HTTP Error: ${response.status}`);
        }

        const data = await response.json();

        // 4. Remove Loader & Show AI Response
        removeLoader(loaderId);
        appendMessage(data.response, 'ai', false, data.source);

    } catch (error) {
        removeLoader(loaderId);
        appendMessage(`Error connecting to server. Is the FastAPI backend running?\n\nDetails: ${error.message}`, 'ai');
    }

    sendBtn.disabled = false;
    userInput.focus();
    chatFeed.scrollTop = chatFeed.scrollHeight;
}

function appendMessage(text, type, raw = true, source = null) {
    const wrapper = document.createElement('div');
    wrapper.classList.add('message', `${type}-message`, 'animate-entry');

    const iconClass = type === 'user' ? 'fa-user' : 'fa-robot';
    const contentHtml = raw ? `<p>${text}</p>` : formatResponse(text);

    let sourceHtml = '';
    if (source) {
        sourceHtml = `<div class="source-label"><i class="fa-solid fa-file-invoice"></i> Source: ${source}</div>`;
    }

    wrapper.innerHTML = `
        <div class="avatar"><i class="fa-solid ${iconClass}"></i></div>
        <div class="message-content">
            ${contentHtml}
            ${sourceHtml}
        </div>
    `;
    chatFeed.appendChild(wrapper);
}

function appendLoading() {
    const id = 'loader-' + Date.now();
    const wrapper = document.createElement('div');
    wrapper.id = id;
    wrapper.classList.add('message', 'ai-message', 'animate-entry');

    wrapper.innerHTML = `
        <div class="avatar"><i class="fa-solid fa-robot"></i></div>
        <div class="message-content">
            <div class="typing-indicator">
                <div class="typing-dot"></div>
                <div class="typing-dot"></div>
                <div class="typing-dot"></div>
            </div>
        </div>
    `;
    chatFeed.appendChild(wrapper);
    return id;
}

function removeLoader(id) {
    const loader = document.getElementById(id);
    if (loader) loader.remove();
}

// Event Listeners
sendBtn.addEventListener('click', handleSend);
userInput.addEventListener('keypress', (e) => {
    if (e.key === 'Enter') {
        handleSend();
    }
});

// Document Upload Handler
const docUpload = document.getElementById('docUpload');
docUpload.addEventListener('change', async (e) => {
    const file = e.target.files[0];
    if (!file) return;

    // Reset input
    e.target.value = '';

    const formData = new FormData();
    formData.append('file', file);

    const loaderId = appendLoading();
    appendMessage(`Uploading document: ${file.name}...`, 'user');

    try {
        const response = await fetch('http://localhost:8000/upload', {
            method: 'POST',
            body: formData
        });

        const data = await response.json();
        removeLoader(loaderId);

        if (response.ok && data.status === 'success') {
            appendMessage(`✅ Successfully uploaded **${file.name}** and rebuilt the knowledge base! You can now ask questions about it.`, 'ai', false);
            fetchDocuments(); // Refresh the documents list
        } else {
            throw new Error(data.message || 'Upload failed');
        }
    } catch (error) {
        removeLoader(loaderId);
        appendMessage(`❌ Error uploading document: ${error.message}`, 'ai', false);
    }
});

// Fetch and render documents in the sidebar
async function fetchDocuments() {
    try {
        const response = await fetch('http://localhost:8000/documents');
        if (!response.ok) throw new Error('Failed to fetch documents');

        const data = await response.json();
        const documentList = document.getElementById('documentList');

        documentList.innerHTML = ''; // clear existing

        if (data.documents && data.documents.length > 0) {
            data.documents.forEach(doc => {
                const card = document.createElement('div');
                card.className = 'doc-card';
                card.innerHTML = `
                    <div class="doc-info" title="${doc}">
                        <i class="fa-regular fa-file-lines"></i>
                        <span class="doc-name">${doc}</span>
                    </div>
                    <button class="delete-doc-btn" onclick="deleteDocument('${doc}')" title="Delete Document">
                        <i class="fa-solid fa-trash-can"></i>
                    </button>
                `;
                documentList.appendChild(card);
            });
        } else {
            documentList.innerHTML = '<div style="color: var(--text-muted); font-size: 0.8rem; padding: 0.5rem 0;">No documents uploaded.</div>';
        }
    } catch (error) {
        console.error('Error fetching documents:', error);
    }
}

// Delete a document
async function deleteDocument(filename) {
    if (!confirm(`Are you sure you want to delete ${filename}?`)) return;

    try {
        const response = await fetch(`http://localhost:8000/document/${filename}`, {
            method: 'DELETE'
        });

        if (!response.ok) throw new Error('Failed to delete document');

        // Refresh the documents list immediately
        fetchDocuments();
    } catch (error) {
        alert('Error deleting document: ' + error.message);
        console.error(error);
    }
}

// Initial fetch on page load
document.addEventListener('DOMContentLoaded', fetchDocuments);
