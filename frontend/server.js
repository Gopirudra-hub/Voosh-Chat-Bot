const express = require('express');
const path = require('path');
const fetch = require('node-fetch');

const app = express();
const PORT = process.env.PORT || 3000;
const BACKEND_URL = process.env.BACKEND_URL || 'http://backend:8080';

app.use(express.json());
app.use(express.static(path.join(__dirname, 'public')));

// Proxy routes to backend
app.post('/session-proxy', async (req, res) => {
    try {
        const response = await fetch(`${BACKEND_URL}/session`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' }
        });
        const data = await response.json();
        res.json(data);
    } catch (error) {
        res.status(500).json({ error: error.message });
    }
});

app.post('/chat-proxy', async (req, res) => {
    try {
        const response = await fetch(`${BACKEND_URL}/chat`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(req.body)
        });
        const data = await response.json();
        res.json(data);
    } catch (error) {
        res.status(500).json({ error: error.message });
    }
});

app.get('/history-proxy/:sessionId', async (req, res) => {
    try {
        const response = await fetch(`${BACKEND_URL}/history/${req.params.sessionId}`);
        const data = await response.json();
        res.json(data);
    } catch (error) {
        res.status(500).json({ error: error.message });
    }
});

app.post('/session-proxy/:sessionId/clear', async (req, res) => {
    try {
        const response = await fetch(`${BACKEND_URL}/session/${req.params.sessionId}/clear`, {
            method: 'POST'
        });
        const data = await response.json();
        res.json(data);
    } catch (error) {
        res.status(500).json({ error: error.message });
    }
});

app.get('/api/health', (req, res) => res.json({ ok: true }));

app.listen(PORT, () => console.log('Frontend static server on', PORT));
