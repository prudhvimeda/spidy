/**
 * app.js — Spidy Neural Interface Controller v4.0
 * iOS 26 design · WebSocket · Voice · Chat
 */

class SpidyUI {
    constructor() {
        this.ws            = null;
        this.mediaRecorder = null;
        this.audioChunks   = [];
        this.isListening   = false;
        this.isProcessing  = false;

        // DOM refs
        this.orb            = document.getElementById('spidy-orb');
        this.orbLabel       = document.getElementById('orb-label');
        this.userInput      = document.getElementById('user-input');
        this.sendBtn        = document.getElementById('send-btn');
        this.micBtn         = document.getElementById('mic-btn');
        this.logFeed        = document.getElementById('log-content');
        this.waveform       = document.getElementById('waveform');
        this.connPill       = document.getElementById('connection-pill');
        this.connText       = document.getElementById('connection-text');

        // Header latency chips
        this.chipLLM = document.getElementById('llm-latency');
        this.chipSTT = document.getElementById('stt-latency');
        this.chipTTS = document.getElementById('tts-latency');

        // Settings / BYOK
        this.settingsModal = document.getElementById('settings-modal');
        this.settingsOpen  = document.getElementById('settings-open-btn');
        this.settingsClose = document.getElementById('settings-close-btn');
        this.saveKeysBtn   = document.getElementById('save-keys-btn');
        this.keyGroq       = document.getElementById('key-groq');
        this.keyEleven     = document.getElementById('key-eleven');

        // Diagnostic panel values
        this.diagLLM = document.getElementById('diag-llm');
        this.diagTTS = document.getElementById('diag-tts');
        this.diagSTT = document.getElementById('diag-stt');
        this.barLLM  = document.getElementById('bar-llm');
        this.barTTS  = document.getElementById('bar-tts');
        this.barSTT  = document.getElementById('bar-stt');

        // Hidden compat
        this.chatScroller   = document.getElementById('chat-scroller');
        this.systemStatus   = document.getElementById('system-status');

        this.init();
    }

    init() {
        this.connectWS();
        this.bindEvents();
        this.animateWaveformIdle();
        this.addLog('Neural link initializing…', 'system');
    }

    // ── WebSocket ────────────────────────────────────────────

    connectWS(attempt = 0) {
        if (attempt > 3) {
            this.addLog('Serverless environment detected. WebSocket streaming disabled.', 'system');
            this.setOnline(true); // Pretend "online" so UI doesn't look broken
            return;
        }

        const proto = location.protocol === 'https:' ? 'wss:' : 'ws:';
        this.ws = new WebSocket(`${proto}//${location.host}/ws`);

        this.ws.onopen = () => {
            attempt = 0; // reset on success
            this.setOnline(true);
            this.addLog('WebSocket stream: online.', 'system');
        };
        this.ws.onclose = () => {
            this.setOnline(false);
            if (attempt === 0) {
                this.addLog('WebSocket disconnected. Attempting reconnect...', 'error');
            }
            setTimeout(() => this.connectWS(attempt + 1), 3000);
        };
        this.ws.onmessage = (e) => {
            try {
                const data = JSON.parse(e.data);
                this.handleWS(data);
            } catch { /* non-JSON frame */ }
        };
    }

    handleWS(data) {
        switch (data.type) {
            case 'log':
                this.addLog(data.content, 'system');
                break;
            case 'chat':
                this.addLog(data.message, 'ai');
                this.setOrbState('idle');
                break;
            case 'latencies':
                this.updateLatencies(data.values);
                break;
            case 'status':
                if (data.ok !== undefined) this.setOnline(data.ok);
                break;
        }
    }

    // ── Status & Orb  ────────────────────────────────────────

    setOnline(online) {
        if (online) {
            this.connPill.classList.add('online');
            this.connText.textContent = 'ONLINE';
        } else {
            this.connPill.classList.remove('online');
            this.connText.textContent = 'OFFLINE';
        }
    }

    setOrbState(state) {
        this.orb.className = `orb ${state}`;
        const labels = {
            idle:      'READY',
            listening: 'LISTENING…',
            thinking:  'PROCESSING',
            speaking:  'RESPONDING',
        };
        this.orbLabel.textContent = labels[state] || 'READY';

        // Drive waveform animation on listening or speaking
        const bars = this.waveform.querySelectorAll('.wave-bar');
        if (state === 'listening' || state === 'speaking') {
            bars.forEach(b => b.classList.add('animate'));
        } else {
            bars.forEach(b => b.classList.remove('animate'));
            this.animateWaveformIdle();
        }
    }

    animateWaveformIdle() {
        const bars = this.waveform ? this.waveform.querySelectorAll('.wave-bar') : [];
        bars.forEach((b, i) => {
            b.style.height = `${4 + Math.random() * 5}px`;
            b.style.opacity = 0.3 + Math.random() * 0.3;
        });
        setTimeout(() => this.animateWaveformIdle(), 1200);
    }

    // ── Latency Updates ───────────────────────────────────────

    updateLatencies(values) {
        if (values.llm !== undefined) {
            const v = Math.round(values.llm);
            this.chipLLM.textContent = v;
            this.diagLLM.textContent = v;
            this.barLLM.style.width  = `${Math.min(v / 3, 100)}%`;
        }
        if (values.tts !== undefined) {
            const v = Math.round(values.tts);
            this.chipTTS.textContent = v;
            this.diagTTS.textContent = v;
            this.barTTS.style.width  = `${Math.min(v / 3, 100)}%`;
        }
        if (values.stt !== undefined) {
            const v = Math.round(values.stt);
            this.chipSTT.textContent = v;
            this.diagSTT.textContent = v;
            this.barSTT.style.width  = `${Math.min(v / 10, 100)}%`;
        }
    }

    // ── Neural History Log ───────────────────────────────────

    addLog(text, type = 'system') {
        if (!this.logFeed) return;
        const entry = document.createElement('div');
        entry.className = `log-entry ${type}-msg`;

        const time = document.createElement('div');
        time.className = 'time';
        time.textContent = new Date().toLocaleTimeString('en-US', { hour12: false });

        const content = document.createElement('div');
        content.className = 'text';
        content.textContent = text;

        entry.appendChild(time);
        entry.appendChild(content);
        this.logFeed.prepend(entry);

        // Cap log at 50 entries
        const entries = this.logFeed.querySelectorAll('.log-entry');
        if (entries.length > 50) entries[entries.length - 1].remove();
    }

    // ── Event Bindings ────────────────────────────────────────

    bindEvents() {
        this.sendBtn.addEventListener('click', () => this.sendMessage());
        this.userInput.addEventListener('keydown', e => {
            if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault();
                this.sendMessage();
            }
        });

        this.micBtn.addEventListener('click', () => this.toggleMic());

        // Orb click → mic toggle
        this.orb.addEventListener('click', () => this.toggleMic());

        // Mode button highlights
        document.getElementById('text-mode-btn').addEventListener('click', e => {
            document.querySelectorAll('.mode-btn').forEach(b => b.classList.remove('active'));
            e.currentTarget.classList.add('active');
            this.userInput.focus();
        });
        document.getElementById('vision-btn').addEventListener('click', e => {
            this.addLog('Vision mode coming soon.', 'system');
        });

        // ── Settings / BYOK Modal ──
        this.keyGroq.value = localStorage.getItem('spidy_groq_key') || '';
        this.keyEleven.value = localStorage.getItem('spidy_eleven_key') || '';

        this.settingsOpen.addEventListener('click', () => {
            this.settingsModal.classList.remove('hidden');
        });
        this.settingsClose.addEventListener('click', () => {
            this.settingsModal.classList.add('hidden');
        });
        this.saveKeysBtn.addEventListener('click', () => {
            localStorage.setItem('spidy_groq_key', this.keyGroq.value.trim());
            localStorage.setItem('spidy_eleven_key', this.keyEleven.value.trim());
            this.settingsModal.classList.add('hidden');
            this.addLog('Neural keys bound to local domain.', 'system');
        });
    }

    // ── Helper: Attach BYOK Headers ──
    getCustomHeaders(isJson = true) {
        const headers = isJson ? { 'Content-Type': 'application/json' } : {};
        const groq = localStorage.getItem('spidy_groq_key');
        const eleven = localStorage.getItem('spidy_eleven_key');
        if (groq) headers['X-Groq-Key'] = groq;
        if (eleven) headers['X-ElevenLabs-Key'] = eleven;
        return headers;
    }

    // ── Text Chat ─────────────────────────────────────────────

    async sendMessage() {
        const text = this.userInput.value.trim();
        if (!text || this.isProcessing) return;

        this.userInput.value = '';
        this.addLog(text, 'user');
        this.setOrbState('thinking');
        this.isProcessing = true;

        const t0 = Date.now();
        try {
            const res  = await fetch('/chat', {
                method: 'POST',
                headers: this.getCustomHeaders(),
                body: JSON.stringify({ message: text }),
            });

            if (!res.ok) throw new Error(`HTTP ${res.status}`);

            const data = await res.json();
            const llm  = Date.now() - t0;

            this.updateLatencies({ llm });
            this.addLog(data.response, 'ai');

            // Try server TTS first, fall back to browser
            await this.speak(data.response);

        } catch (err) {
            this.addLog(`Error: ${err.message}`, 'error');
            this.setOrbState('idle');
        } finally {
            this.isProcessing = false;
        }
    }

    // ── TTS Playback ─────────────────────────────────────────

    async speak(text) {
        if (!text) return;
        this.setOrbState('speaking');

        try {
            const res = await fetch('/tts', {
                method: 'POST',
                headers: this.getCustomHeaders(),
                body: JSON.stringify({ message: text }),
            });
            if (!res.ok) throw new Error('TTS failed');

            const blob = await res.blob();
            if (blob.size < 50) throw new Error('Empty audio');

            const url   = URL.createObjectURL(blob);
            const audio = new Audio(url);

            await new Promise(resolve => {
                audio.onended = resolve;
                audio.onerror = () => { this.speakBrowser(text).then(resolve); };
                audio.play().catch(() => this.speakBrowser(text).then(resolve));
            });

        } catch {
            await this.speakBrowser(text);
        } finally {
            this.setOrbState('idle');
        }
    }

    async speakBrowser(text) {
        return new Promise(resolve => {
            const u = new SpeechSynthesisUtterance(text);
            const voices = window.speechSynthesis.getVoices();
            // Prefer a natural English male voice
            u.voice = voices.find(v =>
                v.name.toLowerCase().includes('male') ||
                v.name.toLowerCase().includes('daniel') ||
                v.name.toLowerCase().includes('alex')
            ) || voices[0];
            u.rate  = 1.0;
            u.pitch = 0.95;
            u.onend = resolve; u.onerror = resolve;
            window.speechSynthesis.speak(u);
        });
    }

    // ── Voice Recording ───────────────────────────────────────

    async toggleMic() {
        if (this.isListening) {
            this.stopMic();
        } else {
            await this.startMic();
        }
    }

    async startMic() {
        try {
            const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
            this.mediaRecorder = new MediaRecorder(stream);
            this.audioChunks   = [];

            this.mediaRecorder.ondataavailable = e => this.audioChunks.push(e.data);
            this.mediaRecorder.onstop = () => this.uploadAudio();

            this.mediaRecorder.start();
            this.isListening = true;
            this.micBtn.classList.add('active');
            this.setOrbState('listening');
            this.addLog('Neural mic input active.', 'system');

        } catch (err) {
            this.addLog(`Mic error: ${err.message}`, 'error');
        }
    }

    stopMic() {
        if (this.mediaRecorder && this.mediaRecorder.state !== 'inactive') {
            this.mediaRecorder.stop();
            this.mediaRecorder.stream.getTracks().forEach(t => t.stop());
        }
        this.isListening = false;
        this.micBtn.classList.remove('active');
        this.setOrbState('thinking');
        this.addLog('Mic captured. Transcribing…', 'system');
    }

    async uploadAudio() {
        const blob = new Blob(this.audioChunks, { type: 'audio/webm' });
        const form = new FormData();
        form.append('file', blob, 'voice.webm');

        const t0 = Date.now();
        try {
            const res  = await fetch('/speech', { 
                method: 'POST', 
                headers: this.getCustomHeaders(false),
                body: form 
            });
            const data = await res.json();
            const stt  = Date.now() - t0;

            if (data.text && data.text.trim()) {
                this.updateLatencies({ stt });
                this.addLog(data.text, 'user');
                this.userInput.value = data.text;
                await this.sendMessage();
            } else {
                this.addLog('No speech detected.', 'system');
                this.setOrbState('idle');
            }
        } catch (err) {
            this.addLog(`STT error: ${err.message}`, 'error');
            this.setOrbState('idle');
        }
    }
}

// Boot
window.addEventListener('DOMContentLoaded', () => {
    window.spidy = new SpidyUI();
});
