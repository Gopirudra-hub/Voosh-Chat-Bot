const express = require('express');
const bodyParser = require('body-parser');
const fetch = require('node-fetch');
const Redis = require('ioredis');
const { v4: uuidv4 } = require('uuid');

const PORT = process.env.PORT || 8080;
const QDRANT_URL = process.env.QDRANT_URL || 'http://localhost:6333';
const QDRANT_COLLECTION = process.env.QDRANT_COLLECTION || 'news_articles';
const REDIS_URL = process.env.REDIS_URL || 'redis://localhost:6379';
const EMBED_SERVICE_URL = process.env.EMBED_SERVICE_URL || 'http://localhost:5001';
const GEMINI_API_KEY = process.env.GEMINI_API_KEY || '';

const app = express();
app.use(bodyParser.json());

const redis = new Redis(REDIS_URL);

// util: append to session history in redis (keep last 50)
async function appendMessage(sessionId, msgObj) {
    const key = 'session:' + sessionId + ':history';
    const raw = await redis.get(key);
    const arr = raw ? JSON.parse(raw) : [];
    arr.push(msgObj);
    const trimmed = arr.slice(-50);
    await redis.set(key, JSON.stringify(trimmed), 'EX', 24 * 3600);
    return trimmed;
}

// create session
app.post('/session', async (req, res) => {
    const sessionId = uuidv4();
    await redis.set('session:' + sessionId + ':history', JSON.stringify([]), 'EX', 24 * 3600);
    res.json({ sessionId });
});

// get history
app.get('/history/:sessionId', async (req, res) => {
    const { sessionId } = req.params;
    const raw = await redis.get('session:' + sessionId + ':history');
    res.json({ history: raw ? JSON.parse(raw) : [] });
});

// clear session
app.post('/session/:sessionId/clear', async (req, res) => {
    const { sessionId } = req.params;
    await redis.del('session:' + sessionId + ':history');
    res.json({ ok: true });
});

// helper: call embedding service
async function embedText(text) {
    const resp = await fetch(EMBED_SERVICE_URL + '/embed', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ text })
    });
    if (!resp.ok) {
        throw new Error('embed service error');
    }
    const j = await resp.json();
    return j.vector;
}

// helper: Qdrant search (REST)
async function qdrantSearch(vector, limit = 4) {
    const url = QDRANT_URL + '/collections/' + encodeURIComponent(QDRANT_COLLECTION) + '/points/search';
    const body = {
        vector,
        limit,
        with_payload: true
    };
    const res = await fetch(url, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(body)
    });
    if (!res.ok) {
        const txt = await res.text();
        throw new Error('qdrant search error: ' + txt);
    }
    const j = await res.json();
    return j.result || j;
}

// Simple Gemini wrapper: if GEMINI_API_KEY not provided, returns a stub showing prompt and passages.
async function callGemini(prompt) {
    if (!GEMINI_API_KEY) {
        return "DEMO MODE — no Gemini key set.\n\nConstructed prompt:\n" + prompt.slice(0, 3000) + "\n\n(Full prompt omitted)";
    }

    const apiUrl = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash-exp:generateContent?key=" + GEMINI_API_KEY;
    const res = await fetch(apiUrl, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json'
        },
        body: JSON.stringify({
            contents: [{
                parts: [{
                    text: prompt
                }]
            }],
            generationConfig: {
                maxOutputTokens: 512,
                temperature: 0.1
            }
        })
    });

    if (!res.ok) {
        const t = await res.text();
        throw new Error('LLM error: ' + t);
    }

    const j = await res.json();
    if (j.candidates && j.candidates[0] && j.candidates[0].content && j.candidates[0].content.parts && j.candidates[0].content.parts[0]) {
        return j.candidates[0].content.parts[0].text;
    }
    return JSON.stringify(j);
}

app.post('/chat', async (req, res) => {
    try {
        const { sessionId, message } = req.body;
        if (!sessionId || !message) return res.status(400).json({ error: 'sessionId & message required' });

        await appendMessage(sessionId, { role: 'user', text: message, ts: Date.now() });

        // 1) embed
        const vector = await embedText(message);

        // 2) retrieve top-k
        const topk = await qdrantSearch(vector, 4);
        const passages = (topk || []).map((p, idx) => {
            const payload = p.payload || {};
            return {
                id: p.id || idx,
                url: payload.url || payload.source || '',
                text: (payload.text || payload.content || '').slice(0, 2000),
                score: p.score || 0
            };
        });

        // 3) build prompt
        const retrievedText = passages.map((p, i) => 'Passage ' + (i + 1) + ' (source: ' + p.url + '): \n' + p.text).join('\n\n---\n\n');
        const historyRaw = await redis.get('session:' + sessionId + ':history');
        const history = historyRaw ? JSON.parse(historyRaw) : [];
        const shortHistory = history.slice(-6).map(h => h.role + ': ' + h.text).join('\n');

        const prompt = 'You are a concise assistant answering based only on the supplied news passages. If answer not present, say you do not have enough information.\n\nUser question: ' + message + '\n\nPassages: \n' + retrievedText + '\n\nRecent history: \n' + shortHistory + '\n\nAnswer and cite URLs.';

        // 4) call Gemini / LLM
        const answer = await callGemini(prompt);

        // 5) append assistant message and return
        await appendMessage(sessionId, { role: 'assistant', text: answer, ts: Date.now() });
        res.json({ answer, passages });
    } catch (err) {
        console.error(err);
        res.status(500).json({ error: err.message });
    }
});

app.listen(PORT, () => console.log('Backend listening on', PORT));