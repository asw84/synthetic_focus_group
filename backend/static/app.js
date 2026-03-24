/* ══════════════════════════════════════════════
   SFG — Frontend App
   ══════════════════════════════════════════════ */

const API = '/api';
let token = localStorage.getItem('sfg_token');
let currentUser = null;
let currentProjectId = null;
let pollTimer = null;

// === API Helper ===
async function api(path, opts = {}) {
    const headers = { ...opts.headers };
    if (token) headers['Authorization'] = `Bearer ${token}`;
    if (opts.json) {
        headers['Content-Type'] = 'application/json';
        opts.body = JSON.stringify(opts.json);
    }
    const res = await fetch(`${API}${path}`, { ...opts, headers });
    if (res.status === 401) { logout(); throw new Error('Unauthorized'); }
    return res;
}

// === Navigation ===
function showScreen(id) {
    document.querySelectorAll('.screen').forEach(s => s.classList.remove('active'));
    document.getElementById(id).classList.add('active');
}

// === Auth ===
document.querySelectorAll('.auth-tab').forEach(tab => {
    tab.addEventListener('click', () => {
        document.querySelectorAll('.auth-tab').forEach(t => t.classList.remove('active'));
        document.querySelectorAll('.auth-form').forEach(f => f.classList.remove('active'));
        tab.classList.add('active');
        document.getElementById(`${tab.dataset.tab}-form`).classList.add('active');
        document.getElementById('auth-error').classList.add('hidden');
    });
});

document.getElementById('login-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    await doAuth('/auth/login', {
        email: document.getElementById('login-email').value,
        password: document.getElementById('login-password').value,
    });
});

document.getElementById('register-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    await doAuth('/auth/register', {
        email: document.getElementById('reg-email').value,
        password: document.getElementById('reg-password').value,
    });
});

async function doAuth(path, body) {
    const errEl = document.getElementById('auth-error');
    errEl.classList.add('hidden');
    try {
        const res = await fetch(`${API}${path}`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(body),
        });
        const data = await res.json();
        if (!res.ok) throw new Error(data.detail || 'Ошибка');
        token = data.access_token;
        localStorage.setItem('sfg_token', token);
        await loadUser();
        showScreen('dashboard-screen');
        loadProjects();
    } catch (err) {
        errEl.textContent = err.message;
        errEl.classList.remove('hidden');
    }
}

async function loadUser() {
    const res = await api('/auth/me');
    currentUser = await res.json();
    document.getElementById('user-email').textContent = currentUser.email;
    // Set avatar
    const initial = (currentUser.email || 'U')[0].toUpperCase();
    document.querySelectorAll('.sidebar-avatar').forEach(el => el.textContent = initial);
    // Welcome text
    const welcomeEl = document.getElementById('welcome-text');
    if (welcomeEl) {
        const name = currentUser.email.split('@')[0];
        welcomeEl.textContent = `Добро пожаловать, ${name}! 👋`;
    }
}

function logout() {
    token = null;
    currentUser = null;
    localStorage.removeItem('sfg_token');
    showScreen('auth-screen');
}
document.getElementById('logout-btn').addEventListener('click', logout);

// === Projects ===
async function loadProjects() {
    const res = await api('/projects');
    const projects = await res.json();
    const list = document.getElementById('projects-list');
    const empty = document.getElementById('empty-state');

    // Update stats
    document.getElementById('stat-projects').textContent = projects.length;

    // Count simulations and reports, build activity feed
    let totalSims = 0;
    let totalReports = 0;
    const allSims = [];
    for (const p of projects) {
        try {
            const simRes = await api(`/projects/${p.id}/simulations`);
            if (simRes.ok) {
                const sims = await simRes.json();
                totalSims += sims.length;
                totalReports += sims.filter(s => s.status === 'completed').length;
                sims.forEach(s => allSims.push({ ...s, projectTitle: p.title, projectId: p.id }));
            }
        } catch {}
    }
    document.getElementById('stat-sims').textContent = totalSims;
    document.getElementById('stat-reports').textContent = totalReports;

    // Render activity feed
    const actSection = document.getElementById('activity-section');
    const actList = document.getElementById('activity-list');
    if (allSims.length > 0) {
        actSection.classList.remove('hidden');
        allSims.sort((a, b) => new Date(b.created_at) - new Date(a.created_at));
        actList.innerHTML = allSims.slice(0, 5).map(s => {
            const statusMap = {
                completed: { icon: '✅', label: 'Готово', cls: 'completed' },
                running: { icon: '⏳', label: 'В процессе', cls: 'running' },
                failed: { icon: '❌', label: 'Ошибка', cls: 'failed' },
                pending: { icon: '🕐', label: 'В очереди', cls: 'pending' },
            };
            const st = statusMap[s.status] || statusMap.pending;
            const date = new Date(s.created_at).toLocaleDateString('ru', { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' });
            const agents = s.config?.num_agents || '30';
            return `
                <div class="activity-item" data-project="${s.projectId}">
                    <div class="activity-icon ${st.cls}">${st.icon}</div>
                    <div class="activity-body">
                        <div class="activity-title">${esc(s.projectTitle)}</div>
                        <div class="activity-meta">${st.label} · ${agents} агентов · ${date}</div>
                    </div>
                    <span class="activity-status ${st.cls}">${st.label}</span>
                </div>
            `;
        }).join('');
        actList.querySelectorAll('.activity-item').forEach(item => {
            item.style.cursor = 'pointer';
            item.addEventListener('click', () => openProject(item.dataset.project));
        });
    } else {
        actSection.classList.add('hidden');
    }

    if (projects.length === 0) {
        list.classList.add('hidden');
        empty.classList.remove('hidden');
        return;
    }
    empty.classList.add('hidden');
    list.classList.remove('hidden');

    list.innerHTML = projects.map(p => {
        const status = p.has_document ? 'completed' : 'pending';
        const statusText = p.has_document ? '✅ Готов' : '📄 Нет документа';
        const date = new Date(p.created_at).toLocaleDateString('ru', { day: 'numeric', month: 'short' });
        
        return `
            <div class="project-card" data-id="${p.id}">
                <div class="card-inner">
                    <div class="card-title">${esc(p.title)}</div>
                    <div class="card-footer">
                        <span class="card-status ${status}">${statusText}</span>
                        <span class="card-date">${date}</span>
                    </div>
                </div>
            </div>
        `;
    }).join('');

    list.querySelectorAll('.project-card').forEach(card => {
        card.addEventListener('click', () => openProject(card.dataset.id));
    });
}

// === New Project Modal ===
document.getElementById('new-project-btn').addEventListener('click', () => {
    document.getElementById('modal-overlay').classList.remove('hidden');
    document.getElementById('project-title-input').focus();
});
document.getElementById('modal-cancel').addEventListener('click', () => {
    document.getElementById('modal-overlay').classList.add('hidden');
});
document.getElementById('modal-overlay').addEventListener('click', (e) => {
    if (e.target === e.currentTarget) document.getElementById('modal-overlay').classList.add('hidden');
});

document.getElementById('new-project-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    const title = document.getElementById('project-title-input').value.trim();
    if (!title) return;
    await api('/projects', { method: 'POST', json: { title } });
    document.getElementById('modal-overlay').classList.add('hidden');
    document.getElementById('project-title-input').value = '';
    loadProjects();
});

// === Project Detail ===
async function openProject(id) {
    currentProjectId = id;
    const res = await api(`/projects/${id}`);
    const project = await res.json();

    document.getElementById('project-title-bar').textContent = project.title;

    // Reset
    document.getElementById('step-progress').classList.add('hidden');
    document.getElementById('step-results').classList.add('hidden');
    document.getElementById('step-launch').style.display = '';
    document.getElementById('step-upload').style.display = '';
    document.getElementById('launch-btn').disabled = !project.has_document;
    document.getElementById('launch-btn').innerHTML = '🚀 Запустить фокус-группу';

    if (project.has_document) {
        document.getElementById('file-info').classList.remove('hidden');
        document.getElementById('file-name').textContent = project.document_filename;
        document.getElementById('upload-zone').style.display = 'none';
    } else {
        document.getElementById('file-info').classList.add('hidden');
        document.getElementById('upload-zone').style.display = '';
    }

    // Check for existing simulations
    const simRes = await api(`/projects/${id}/simulations`);
    if (simRes.ok) {
        const sims = await simRes.json();
        if (sims.length > 0) {
            const latest = sims[0];
            if (latest.status === 'completed') {
                await showResults(latest.id);
            } else if (!['failed', 'completed'].includes(latest.status)) {
                startPolling(latest.id);
            }
        }
    }

    showScreen('project-screen');
}

document.getElementById('back-btn').addEventListener('click', () => {
    if (pollTimer) { clearInterval(pollTimer); pollTimer = null; }
    showScreen('dashboard-screen');
    loadProjects();
});

// === File Upload ===
const uploadZone = document.getElementById('upload-zone');
const fileInput = document.getElementById('file-input');

uploadZone.addEventListener('click', () => fileInput.click());
uploadZone.addEventListener('dragover', (e) => { e.preventDefault(); uploadZone.classList.add('dragover'); });
uploadZone.addEventListener('dragleave', () => uploadZone.classList.remove('dragover'));
uploadZone.addEventListener('drop', (e) => {
    e.preventDefault();
    uploadZone.classList.remove('dragover');
    if (e.dataTransfer.files.length) uploadFile(e.dataTransfer.files[0]);
});
fileInput.addEventListener('change', () => {
    if (fileInput.files.length) uploadFile(fileInput.files[0]);
});

async function uploadFile(file) {
    const fd = new FormData();
    fd.append('file', file);
    const res = await api(`/projects/${currentProjectId}/upload`, {
        method: 'POST',
        body: fd,
    });
    if (res.ok) {
        document.getElementById('file-info').classList.remove('hidden');
        document.getElementById('file-name').textContent = file.name;
        document.getElementById('upload-zone').style.display = 'none';
        document.getElementById('launch-btn').disabled = false;
    }
}

// === Launch Simulation ===
document.getElementById('launch-btn').addEventListener('click', async () => {
    const btn = document.getElementById('launch-btn');
    btn.disabled = true;
    btn.innerHTML = '⏳ Запускаем...';

    // Collect audience config from UI
    const audienceConfig = {
        region: document.getElementById('cfg-region')?.value || 'Россия',
        age_min: parseInt(document.getElementById('cfg-age-min')?.value) || 18,
        age_max: parseInt(document.getElementById('cfg-age-max')?.value) || 65,
        income_level: document.getElementById('cfg-income')?.value || 'mixed',
        language: ['USA', 'Europe', 'Global'].includes(document.getElementById('cfg-region')?.value) ? 'en' : 'ru',
    };
    const customCtx = document.getElementById('cfg-context')?.value?.trim();
    if (customCtx) audienceConfig.custom_context = customCtx;

    const maxAgents = parseInt(document.getElementById('cfg-agents')?.value) || 30;

    const res = await api(`/projects/${currentProjectId}/simulate`, {
        method: 'POST',
        json: {
            config: {
                max_agents: maxAgents,
                audience: audienceConfig,
            }
        }
    });
    const data = await res.json();
    startPolling(data.simulation_id);
});

// === Polling ===
const STAGE_MAP = {
    'pending': { progress: 0, stage: '' },
    'extracting': { progress: 10, stage: 'extract' },
    'generating_personas': { progress: 30, stage: 'personas' },
    'simulating': { progress: 55, stage: 'simulate' },
    'analyzing': { progress: 80, stage: 'analyze' },
    'generating_report': { progress: 90, stage: 'report' },
    'completed': { progress: 100, stage: 'report' },
};

function startPolling(simId) {
    document.getElementById('step-progress').classList.remove('hidden');
    document.getElementById('step-results').classList.add('hidden');
    document.getElementById('step-launch').style.display = 'none';

    if (pollTimer) clearInterval(pollTimer);
    pollTimer = setInterval(() => pollStatus(simId), 3000);
    pollStatus(simId);
}

async function pollStatus(simId) {
    try {
        const res = await api(`/simulations/${simId}/status`);
        const data = await res.json();
        const status = data.status;
        const info = STAGE_MAP[status] || { progress: 50, stage: '' };

        document.getElementById('progress-bar').style.width = `${info.progress}%`;
        document.getElementById('progress-status').textContent = data.progress_message || status;

        const stages = ['extract', 'personas', 'simulate', 'analyze', 'report'];
        const currentIdx = stages.indexOf(info.stage);
        stages.forEach((s, i) => {
            const el = document.getElementById(`stage-${s}`);
            el.classList.remove('active', 'done');
            if (i < currentIdx) el.classList.add('done');
            else if (i === currentIdx) el.classList.add('active');
        });

        if (status === 'completed') {
            clearInterval(pollTimer);
            pollTimer = null;
            await showResults(simId);
        } else if (status === 'failed') {
            clearInterval(pollTimer);
            pollTimer = null;
            document.getElementById('progress-status').textContent = `❌ ${data.progress_message}`;
            document.getElementById('progress-bar').style.background = 'var(--danger)';
        }
    } catch (err) {
        console.error('Poll error:', err);
    }
}

// === Results ===
async function showResults(simId) {
    currentSimId = simId;
    document.getElementById('step-progress').classList.add('hidden');
    document.getElementById('step-launch').style.display = 'none';
    document.getElementById('step-upload').style.display = 'none';
    document.getElementById('step-results').classList.remove('hidden');
    document.getElementById('inject-form')?.classList.remove('hidden');

    let allActions = [];
    let allAgents = [];

    // Load report
    const reportRes = await api(`/simulations/${simId}/report`);
    if (reportRes.ok) {
        const report = await reportRes.json();
        document.getElementById('report-content').innerHTML = markdownToHtml(report.markdown || 'Отчёт не сгенерирован');

        // Fill metric cards
        const setMetric = (id, val) => {
            const el = document.getElementById(id);
            if (el && val != null) el.textContent = typeof val === 'number' ? val.toFixed(2) : val;
        };
        setMetric('metric-risk', report.risk_score);
        setMetric('metric-sentiment', report.sentiment_avg);
        setMetric('metric-virality', report.virality_score);
        setMetric('metric-controversy', report.controversy_score);
    }

    // Load agents
    const agentsRes = await api(`/simulations/${simId}/agents`);
    if (agentsRes.ok) {
        const agents = await agentsRes.json();
        allAgents = agents;
        document.getElementById('results-meta').textContent = `${agents.length} агентов · Симуляция #${simId.slice(0,8)}`;

        document.getElementById('agents-list').innerHTML = agents.map(a => `
            <div class="agent-card">
                <div class="agent-name">${esc(a.name)}</div>
                <div class="agent-role">${esc(a.role)}</div>
                ${a.initial_stance ? `<span class="agent-stance stance-${a.initial_stance}">${stanceLabel(a.initial_stance)}</span>` : ''}
                ${!a.is_llm_driven ? '<span class="agent-stance stance-neutral">👁 Наблюдатель</span>' : ''}
            </div>
        `).join('');
    }

    // Load actions
    const actionsRes = await api(`/simulations/${simId}/actions`);
    if (actionsRes.ok) {
        const actions = await actionsRes.json();
        allActions = actions;
        const feed = document.getElementById('discussion-list');
        let html = '';
        let lastRound = -1;
        for (const a of actions) {
            if (a.round_num !== lastRound) {
                html += `<div class="round-header">Раунд ${a.round_num}</div>`;
                lastRound = a.round_num;
            }
            html += `
                <div class="msg-bubble ${a.sentiment || 'neutral'}">
                    <div>
                        <div class="msg-author">${esc(a.agent_name || 'Agent')}</div>
                        <div class="msg-role">${esc(a.action_type)}</div>
                        <div class="msg-text">${esc(a.content || '')}</div>
                    </div>
                </div>
            `;
        }
        feed.innerHTML = html || '<p class="text-muted" style="text-align:center;padding:40px">Нет сообщений</p>';
    }

    // === Render Visualizations ===
    if (allActions.length > 0 && allAgents.length > 0 && typeof renderVisualizations === 'function') {
        // Store for re-render on tab switch
        window._vizActions = allActions;
        window._vizAgents = allAgents;
        // Small delay to ensure panel is in DOM before canvas measures
        setTimeout(() => renderVisualizations(allActions, allAgents), 100);
    }
}

// === Result Tabs ===
document.querySelectorAll('.results-tab').forEach(tab => {
    tab.addEventListener('click', () => {
        document.querySelectorAll('.results-tab').forEach(t => t.classList.remove('active'));
        document.querySelectorAll('.results-panel').forEach(p => p.classList.remove('active'));
        tab.classList.add('active');
        document.getElementById(`panel-${tab.dataset.panel}`).classList.add('active');

        // Re-render visualizations when tab becomes visible
        if (tab.dataset.panel === 'visualization' && typeof renderVisualizations === 'function') {
            setTimeout(() => {
                if (window._vizActions && window._vizAgents) {
                    renderVisualizations(window._vizActions, window._vizAgents);
                }
            }, 50);
        }
    });
});

// === Download Report ===
document.getElementById('download-report-btn')?.addEventListener('click', async () => {
    if (!currentSimId) return;
    try {
        const res = await api(`/simulations/${currentSimId}/report/download`);
        if (!res.ok) throw new Error('Failed to download');
        const blob = await res.blob();
        const filename = res.headers.get('Content-Disposition')?.match(/filename="(.+)"/)?.[1] || 'SFG_Report.docx';
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = filename;
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        URL.revokeObjectURL(url);
    } catch (err) {
        console.error('Download error:', err);
    }
});

// === Injection ===
let currentSimId = null;

document.getElementById('inject-send')?.addEventListener('click', async () => {
    const input = document.getElementById('inject-message');
    const message = input.value.trim();
    if (!message || !currentSimId) return;

    const statusEl = document.getElementById('inject-status');
    const sendBtn = document.getElementById('inject-send');

    sendBtn.disabled = true;
    statusEl.className = 'inject-status running';
    statusEl.textContent = '⏳ Отправляю агентам...';
    statusEl.classList.remove('hidden');

    try {
        const res = await api(`/simulations/${currentSimId}/inject`, {
            method: 'POST',
            json: { message, additional_rounds: 3 },
        });

        if (!res.ok) {
            const err = await res.json().catch(() => ({}));
            throw new Error(err.detail || JSON.stringify(err) || 'Injection failed');
        }

        statusEl.textContent = '💬 Агенты обсуждают... (~1-3 мин)';

        // Poll for completion
        const pollInterval = setInterval(async () => {
            const statusRes = await api(`/simulations/${currentSimId}/status`);
            if (statusRes.ok) {
                const data = await statusRes.json();
                statusEl.textContent = data.progress_message;

                if (data.status === 'completed') {
                    clearInterval(pollInterval);
                    statusEl.className = 'inject-status done';
                    statusEl.textContent = '✅ Готово! Обновляю результаты...';
                    sendBtn.disabled = false;
                    input.value = '';

                    setTimeout(() => {
                        showResults(currentSimId);
                        statusEl.classList.add('hidden');
                    }, 1000);
                }
            }
        }, 3000);
    } catch (e) {
        statusEl.className = 'inject-status';
        statusEl.style.background = 'var(--danger-bg)';
        statusEl.style.color = 'var(--danger)';
        statusEl.textContent = `❌ ${e.message}`;
        sendBtn.disabled = false;
    }
});

document.getElementById('inject-message')?.addEventListener('keydown', (e) => {
    if (e.key === 'Enter') document.getElementById('inject-send')?.click();
});


// === Helpers ===
function esc(s) { const d = document.createElement('div'); d.textContent = s; return d.innerHTML; }

function stanceLabel(s) {
    return { positive: '👍 За', negative: '👎 Против', neutral: '🤔 Нейтральный' }[s] || s;
}

function markdownToHtml(md) {
    return md
        .replace(/^### (.+)$/gm, '<h3>$1</h3>')
        .replace(/^## (.+)$/gm, '<h2>$1</h2>')
        .replace(/^# (.+)$/gm, '<h1>$1</h1>')
        .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
        .replace(/\*(.+?)\*/g, '<em>$1</em>')
        .replace(/^```[\s\S]*?```$/gm, (match) => {
            const code = match.replace(/^```\w*\n?/, '').replace(/\n?```$/, '');
            return `<pre><code>${esc(code)}</code></pre>`;
        })
        .replace(/^\|(.+)\|$/gm, (match) => {
            const cells = match.split('|').filter(c => c.trim());
            if (cells.every(c => /^[\s\-:]+$/.test(c))) return '';
            return '<tr>' + cells.map(c => `<td>${c.trim()}</td>`).join('') + '</tr>';
        })
        .replace(/(<tr>.*<\/tr>\n?)+/g, '<table>$&</table>')
        .replace(/^> (.+)$/gm, '<blockquote>$1</blockquote>')
        .replace(/^- (.+)$/gm, '<li>$1</li>')
        .replace(/(<li>.*<\/li>\n?)+/g, '<ul>$&</ul>')
        .replace(/\n{2,}/g, '</p><p>')
        .replace(/^(?!<[hultbp])/gm, '')
        .replace(/\n/g, '<br>');
}

// === Init ===
async function init() {
    // Register PWA service worker
    if ('serviceWorker' in navigator) {
        navigator.serviceWorker.register('/sw.js').catch(() => {});
    }

    if (token) {
        try {
            await loadUser();
            showScreen('dashboard-screen');
            loadProjects();
        } catch {
            logout();
        }
    } else {
        showScreen('auth-screen');
    }
}
init();
