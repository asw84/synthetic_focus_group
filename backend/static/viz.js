/* ══════════════════════════════════════════════
   SFG — Visualization Engine
   Sentiment Timeline + Interaction Graph
   ══════════════════════════════════════════════ */

// ====== Theme Colors (match CSS vars) ======
const VIZ = {
    positive: '#34d399',
    negative: '#f87171',
    neutral: '#60a5fa',
    accent: '#7c6ef0',
    accentLight: '#a99dff',
    pink: '#f472b6',
    warning: '#fbbf24',
    textPrimary: '#f0eff4',
    textSecondary: '#9492a6',
    textMuted: '#5c5a6e',
    bgCard: '#16161f',
    bgBase: '#0a0a10',
    border: 'rgba(255, 255, 255, 0.06)',
    gridLine: 'rgba(255, 255, 255, 0.04)',
};

// ====== DPR-aware Canvas Setup ======
function setupCanvas(canvas) {
    const dpr = window.devicePixelRatio || 1;
    const rect = canvas.getBoundingClientRect();
    canvas.width = rect.width * dpr;
    canvas.height = rect.height * dpr;
    const ctx = canvas.getContext('2d');
    ctx.scale(dpr, dpr);
    return { ctx, w: rect.width, h: rect.height, dpr };
}

// ====== Smooth Bezier Curve Drawing ======
function drawSmoothLine(ctx, points, tension = 0.3) {
    if (points.length < 2) return;
    ctx.beginPath();
    ctx.moveTo(points[0].x, points[0].y);

    for (let i = 0; i < points.length - 1; i++) {
        const p0 = points[Math.max(0, i - 1)];
        const p1 = points[i];
        const p2 = points[i + 1];
        const p3 = points[Math.min(points.length - 1, i + 2)];

        const cp1x = p1.x + (p2.x - p0.x) * tension;
        const cp1y = p1.y + (p2.y - p0.y) * tension;
        const cp2x = p2.x - (p3.x - p1.x) * tension;
        const cp2y = p2.y - (p3.y - p1.y) * tension;

        ctx.bezierCurveTo(cp1x, cp1y, cp2x, cp2y, p2.x, p2.y);
    }
}

// ══════════════════════════════════════════════
//  SENTIMENT TIMELINE
// ══════════════════════════════════════════════

function renderSentimentTimeline(canvasId, actions) {
    const canvas = document.getElementById(canvasId);
    if (!canvas || !actions.length) return;

    const { ctx, w, h } = setupCanvas(canvas);

    // --- Data Processing ---
    const roundMap = {};
    for (const a of actions) {
        if (!roundMap[a.round_num]) roundMap[a.round_num] = { positive: 0, negative: 0, neutral: 0, total: 0 };
        const s = a.sentiment || 'neutral';
        if (roundMap[a.round_num][s] !== undefined) roundMap[a.round_num][s]++;
        roundMap[a.round_num].total++;
    }

    const rounds = Object.keys(roundMap).map(Number).sort((a, b) => a - b);
    if (rounds.length < 1) return;

    const data = rounds.map(r => {
        const d = roundMap[r];
        const t = d.total || 1;
        return {
            round: r,
            positive: (d.positive / t) * 100,
            negative: (d.negative / t) * 100,
            neutral: (d.neutral / t) * 100,
        };
    });

    // --- Layout ---
    const pad = { top: 30, right: 30, bottom: 50, left: 55 };
    const chartW = w - pad.left - pad.right;
    const chartH = h - pad.top - pad.bottom;

    const xScale = (i) => pad.left + (chartW / Math.max(1, data.length - 1)) * i;
    const yScale = (v) => pad.top + chartH - (v / 100) * chartH;

    // --- Background ---
    ctx.fillStyle = VIZ.bgBase;
    ctx.fillRect(0, 0, w, h);

    // --- Grid ---
    ctx.strokeStyle = VIZ.gridLine;
    ctx.lineWidth = 1;
    for (let pct = 0; pct <= 100; pct += 25) {
        const y = yScale(pct);
        ctx.beginPath();
        ctx.moveTo(pad.left, y);
        ctx.lineTo(w - pad.right, y);
        ctx.stroke();
    }

    // --- Y-axis labels ---
    ctx.fillStyle = VIZ.textMuted;
    ctx.font = '11px Inter, sans-serif';
    ctx.textAlign = 'right';
    ctx.textBaseline = 'middle';
    for (let pct = 0; pct <= 100; pct += 25) {
        ctx.fillText(`${pct}%`, pad.left - 10, yScale(pct));
    }

    // --- X-axis labels ---
    ctx.textAlign = 'center';
    ctx.textBaseline = 'top';
    data.forEach((d, i) => {
        ctx.fillText(`R${d.round}`, xScale(i), h - pad.bottom + 12);
    });

    // --- Title ---
    ctx.fillStyle = VIZ.textMuted;
    ctx.font = '10px Inter, sans-serif';
    ctx.textAlign = 'center';
    ctx.fillText('РАУНДЫ', w / 2, h - 8);

    // --- Animated Drawing ---
    const startTime = performance.now();
    const ANIM_DURATION = 1200;

    function drawFrame(now) {
        const elapsed = now - startTime;
        const progress = Math.min(1, elapsed / ANIM_DURATION);
        const eased = 1 - Math.pow(1 - progress, 3); // easeOutCubic
        const visibleCount = Math.ceil(data.length * eased);

        // Clear chart area
        ctx.fillStyle = VIZ.bgBase;
        ctx.fillRect(pad.left - 1, pad.top - 1, chartW + 2, chartH + 2);

        // Redraw grid
        ctx.strokeStyle = VIZ.gridLine;
        ctx.lineWidth = 1;
        for (let pct = 0; pct <= 100; pct += 25) {
            const y = yScale(pct);
            ctx.beginPath();
            ctx.moveTo(pad.left, y);
            ctx.lineTo(w - pad.right, y);
            ctx.stroke();
        }

        // Draw each sentiment line
        const series = [
            { key: 'positive', color: VIZ.positive, label: '👍 Позитив' },
            { key: 'negative', color: VIZ.negative, label: '👎 Негатив' },
            { key: 'neutral',  color: VIZ.neutral,  label: '🤔 Нейтрал' },
        ];

        for (const s of series) {
            const points = data.slice(0, visibleCount).map((d, i) => ({
                x: xScale(i),
                y: yScale(d[s.key]),
            }));

            if (points.length < 1) continue;

            // Gradient fill
            const gradient = ctx.createLinearGradient(0, pad.top, 0, pad.top + chartH);
            const c = s.color;
            gradient.addColorStop(0, c.replace(')', ', 0.25)').replace('rgb', 'rgba'));
            gradient.addColorStop(1, c.replace(')', ', 0.0)').replace('rgb', 'rgba'));
            // Use hex to rgba
            const hexToRgba = (hex, alpha) => {
                const r = parseInt(hex.slice(1, 3), 16);
                const g = parseInt(hex.slice(3, 5), 16);
                const b = parseInt(hex.slice(5, 7), 16);
                return `rgba(${r},${g},${b},${alpha})`;
            };
            const gradFill = ctx.createLinearGradient(0, pad.top, 0, pad.top + chartH);
            gradFill.addColorStop(0, hexToRgba(c, 0.2));
            gradFill.addColorStop(1, hexToRgba(c, 0.0));

            // Fill area
            ctx.fillStyle = gradFill;
            ctx.beginPath();
            ctx.moveTo(points[0].x, yScale(0));
            for (const p of points) ctx.lineTo(p.x, p.y);
            ctx.lineTo(points[points.length - 1].x, yScale(0));
            ctx.closePath();
            ctx.fill();

            // Line with glow
            ctx.shadowColor = hexToRgba(c, 0.4);
            ctx.shadowBlur = 8;
            ctx.strokeStyle = c;
            ctx.lineWidth = 2.5;
            ctx.lineJoin = 'round';
            ctx.lineCap = 'round';
            drawSmoothLine(ctx, points);
            ctx.stroke();
            ctx.shadowBlur = 0;

            // Data points
            for (const p of points) {
                ctx.beginPath();
                ctx.arc(p.x, p.y, 4, 0, Math.PI * 2);
                ctx.fillStyle = VIZ.bgCard;
                ctx.fill();
                ctx.strokeStyle = c;
                ctx.lineWidth = 2;
                ctx.stroke();
            }
        }

        if (progress < 1) {
            requestAnimationFrame(drawFrame);
        } else {
            drawLegend(ctx, series, w, pad);
            drawTooltipZone(canvas, data, xScale, yScale, pad, series, w, h);
        }
    }

    requestAnimationFrame(drawFrame);
}

function drawLegend(ctx, series, w, pad) {
    const legendY = 12;
    const labels = series.map(s => s.label);
    const totalWidth = labels.reduce((sum, l) => sum + ctx.measureText(l).width + 34, 0);
    let x = w / 2 - totalWidth / 2;

    ctx.font = '11px Inter, sans-serif';
    ctx.textAlign = 'left';
    ctx.textBaseline = 'middle';

    for (const s of series) {
        // Colored dot
        ctx.beginPath();
        ctx.arc(x + 6, legendY, 4, 0, Math.PI * 2);
        ctx.fillStyle = s.color;
        ctx.fill();

        // Label
        ctx.fillStyle = VIZ.textSecondary;
        ctx.fillText(s.label, x + 16, legendY);
        x += ctx.measureText(s.label).width + 34;
    }
}

function drawTooltipZone(canvas, data, xScale, yScale, pad, series, w, h) {
    const tooltip = document.getElementById('viz-tooltip');
    if (!tooltip) return;

    canvas.addEventListener('mousemove', (e) => {
        const rect = canvas.getBoundingClientRect();
        const mx = e.clientX - rect.left;
        const my = e.clientY - rect.top;

        // Find closest data point
        let closestIdx = -1;
        let minDist = Infinity;
        for (let i = 0; i < data.length; i++) {
            const dx = Math.abs(mx - xScale(i));
            if (dx < minDist) { minDist = dx; closestIdx = i; }
        }

        if (closestIdx >= 0 && minDist < 40 && my > pad.top && my < h - pad.bottom) {
            const d = data[closestIdx];
            tooltip.innerHTML = `
                <div class="viz-tooltip-title">Раунд ${d.round}</div>
                <div class="viz-tooltip-row"><span style="color:${VIZ.positive}">●</span> Позитив: ${d.positive.toFixed(0)}%</div>
                <div class="viz-tooltip-row"><span style="color:${VIZ.negative}">●</span> Негатив: ${d.negative.toFixed(0)}%</div>
                <div class="viz-tooltip-row"><span style="color:${VIZ.neutral}">●</span> Нейтрал: ${d.neutral.toFixed(0)}%</div>
            `;
            tooltip.style.display = 'block';
            tooltip.style.left = `${e.clientX + 12}px`;
            tooltip.style.top = `${e.clientY - 10}px`;
        } else {
            tooltip.style.display = 'none';
        }
    });

    canvas.addEventListener('mouseleave', () => {
        tooltip.style.display = 'none';
    });
}


// ══════════════════════════════════════════════
//  INTERACTION GRAPH (Force-Directed)
// ══════════════════════════════════════════════

function renderInteractionGraph(canvasId, actions, agents) {
    const canvas = document.getElementById(canvasId);
    if (!canvas || !actions.length || !agents.length) return;

    const { ctx, w, h } = setupCanvas(canvas);

    // --- Build Graph Data ---
    const agentMap = {};
    for (const a of agents) {
        agentMap[a.id] = {
            id: a.id,
            name: a.name,
            role: a.role,
            stance: a.initial_stance || 'neutral',
            messageCount: 0,
            x: w / 2 + (Math.random() - 0.5) * w * 0.6,
            y: h / 2 + (Math.random() - 0.5) * h * 0.6,
            vx: 0, vy: 0,
            radius: 8,
        };
    }

    // Count messages & build edges
    const edgeMap = {};
    for (const a of actions) {
        if (agentMap[a.agent_id]) agentMap[a.agent_id].messageCount++;
        if (a.target_agent_id && a.agent_id !== a.target_agent_id) {
            const key = [a.agent_id, a.target_agent_id].sort().join('→');
            if (!edgeMap[key]) edgeMap[key] = { source: a.agent_id, target: a.target_agent_id, weight: 0 };
            edgeMap[key].weight++;
        }
    }

    const nodes = Object.values(agentMap).filter(n => n.messageCount > 0);
    const edges = Object.values(edgeMap);

    // Size nodes by activity
    const maxMsg = Math.max(...nodes.map(n => n.messageCount), 1);
    for (const n of nodes) {
        n.radius = 10 + (n.messageCount / maxMsg) * 18;
    }

    // ---  Color by stance ---
    const stanceColor = (s) => ({
        positive: VIZ.positive,
        negative: VIZ.negative,
        neutral: VIZ.neutral,
    }[s] || VIZ.textMuted);

    // --- Force Simulation ---
    const centerX = w / 2, centerY = h / 2;
    const REPULSION = 3500;
    const ATTRACTION = 0.005;
    const CENTER_GRAVITY = 0.03;
    const DAMPING = 0.88;
    let iteration = 0;
    const MAX_ITERATIONS = 200;

    function simulate() {
        // Reset forces
        for (const n of nodes) { n.fx = 0; n.fy = 0; }

        // Repulsion (node-node)
        for (let i = 0; i < nodes.length; i++) {
            for (let j = i + 1; j < nodes.length; j++) {
                const a = nodes[i], b = nodes[j];
                let dx = a.x - b.x, dy = a.y - b.y;
                let dist = Math.sqrt(dx * dx + dy * dy) || 1;
                let force = REPULSION / (dist * dist);
                let fx = (dx / dist) * force, fy = (dy / dist) * force;
                a.fx += fx; a.fy += fy;
                b.fx -= fx; b.fy -= fy;
            }
        }

        // Attraction (edges)
        for (const e of edges) {
            const a = agentMap[e.source], b = agentMap[e.target];
            if (!a || !b) continue;
            let dx = b.x - a.x, dy = b.y - a.y;
            let dist = Math.sqrt(dx * dx + dy * dy) || 1;
            let force = dist * ATTRACTION * Math.log(1 + e.weight);
            a.fx += (dx / dist) * force;
            a.fy += (dy / dist) * force;
            b.fx -= (dx / dist) * force;
            b.fy -= (dy / dist) * force;
        }

        // Center gravity
        for (const n of nodes) {
            n.fx += (centerX - n.x) * CENTER_GRAVITY;
            n.fy += (centerY - n.y) * CENTER_GRAVITY;
        }

        // Apply forces
        for (const n of nodes) {
            n.vx = (n.vx + n.fx) * DAMPING;
            n.vy = (n.vy + n.fy) * DAMPING;
            n.x += n.vx;
            n.y += n.vy;
            // Bounds
            n.x = Math.max(n.radius + 20, Math.min(w - n.radius - 20, n.x));
            n.y = Math.max(n.radius + 20, Math.min(h - n.radius - 20, n.y));
        }
    }

    function draw() {
        ctx.fillStyle = VIZ.bgBase;
        ctx.fillRect(0, 0, w, h);

        // Draw edges
        const maxWeight = Math.max(...edges.map(e => e.weight), 1);
        for (const e of edges) {
            const a = agentMap[e.source], b = agentMap[e.target];
            if (!a || !b) continue;
            const alpha = 0.1 + (e.weight / maxWeight) * 0.5;
            const lineWidth = 1 + (e.weight / maxWeight) * 3;

            ctx.strokeStyle = `rgba(124, 110, 240, ${alpha})`;
            ctx.lineWidth = lineWidth;
            ctx.beginPath();

            // Curved edge
            const midX = (a.x + b.x) / 2;
            const midY = (a.y + b.y) / 2;
            const dx = b.x - a.x, dy = b.y - a.y;
            const perpX = -dy * 0.15, perpY = dx * 0.15;

            ctx.moveTo(a.x, a.y);
            ctx.quadraticCurveTo(midX + perpX, midY + perpY, b.x, b.y);
            ctx.stroke();
        }

        // Draw nodes
        for (const n of nodes) {
            const color = stanceColor(n.stance);

            // Glow
            ctx.shadowColor = color;
            ctx.shadowBlur = 12;

            // Node circle with gradient
            const grad = ctx.createRadialGradient(n.x, n.y, 0, n.x, n.y, n.radius);
            grad.addColorStop(0, color);
            const hexToRgba = (hex, alpha) => {
                const r = parseInt(hex.slice(1, 3), 16);
                const g = parseInt(hex.slice(3, 5), 16);
                const b = parseInt(hex.slice(5, 7), 16);
                return `rgba(${r},${g},${b},${alpha})`;
            };
            grad.addColorStop(1, hexToRgba(color, 0.6));

            ctx.fillStyle = grad;
            ctx.beginPath();
            ctx.arc(n.x, n.y, n.radius, 0, Math.PI * 2);
            ctx.fill();

            ctx.shadowBlur = 0;

            // Border
            ctx.strokeStyle = hexToRgba(color, 0.8);
            ctx.lineWidth = 1.5;
            ctx.stroke();

            // Label
            ctx.fillStyle = VIZ.textPrimary;
            ctx.font = `${Math.max(9, Math.min(12, n.radius * 0.8))}px Inter, sans-serif`;
            ctx.textAlign = 'center';
            ctx.textBaseline = 'top';
            const shortName = n.name.length > 12 ? n.name.slice(0, 11) + '…' : n.name;
            ctx.fillText(shortName, n.x, n.y + n.radius + 4);
        }

        // Legend
        drawGraphLegend(ctx, w, h);
    }

    // Animate
    function animate() {
        if (iteration < MAX_ITERATIONS) {
            simulate();
            draw();
            iteration++;
            requestAnimationFrame(animate);
        } else {
            draw(); // Final paint
            addGraphInteractivity(canvas, nodes, agentMap, edges, w, h);
        }
    }

    animate();
}

function drawGraphLegend(ctx, w, h) {
    const items = [
        { color: VIZ.positive, label: 'За' },
        { color: VIZ.negative, label: 'Против' },
        { color: VIZ.neutral,  label: 'Нейтральный' },
    ];

    ctx.font = '10px Inter, sans-serif';
    ctx.textAlign = 'left';
    ctx.textBaseline = 'middle';

    let x = 14;
    const y = h - 14;

    for (const item of items) {
        ctx.beginPath();
        ctx.arc(x + 5, y, 4, 0, Math.PI * 2);
        ctx.fillStyle = item.color;
        ctx.fill();
        ctx.fillStyle = VIZ.textMuted;
        ctx.fillText(item.label, x + 14, y);
        x += ctx.measureText(item.label).width + 30;
    }

    // Info text
    ctx.fillStyle = VIZ.textMuted;
    ctx.font = '9px Inter, sans-serif';
    ctx.textAlign = 'right';
    ctx.fillText('размер = активность, линия = взаимодействие', w - 14, y);
}

function addGraphInteractivity(canvas, nodes, agentMap, edges, w, h) {
    const tooltip = document.getElementById('viz-tooltip');
    if (!tooltip) return;

    canvas.addEventListener('mousemove', (e) => {
        const rect = canvas.getBoundingClientRect();
        const mx = e.clientX - rect.left;
        const my = e.clientY - rect.top;

        let hovered = null;
        for (const n of nodes) {
            const dx = mx - n.x, dy = my - n.y;
            if (dx * dx + dy * dy < n.radius * n.radius * 1.5) {
                hovered = n;
                break;
            }
        }

        if (hovered) {
            const connections = edges.filter(e =>
                e.source === hovered.id || e.target === hovered.id
            ).length;
            const stanceText = { positive: '👍 За', negative: '👎 Против', neutral: '🤔 Нейтральный' }[hovered.stance] || hovered.stance;

            tooltip.innerHTML = `
                <div class="viz-tooltip-title">${hovered.name}</div>
                <div class="viz-tooltip-role">${hovered.role}</div>
                <div class="viz-tooltip-row">Позиция: ${stanceText}</div>
                <div class="viz-tooltip-row">Сообщений: ${hovered.messageCount}</div>
                <div class="viz-tooltip-row">Связей: ${connections}</div>
            `;
            tooltip.style.display = 'block';
            tooltip.style.left = `${e.clientX + 12}px`;
            tooltip.style.top = `${e.clientY - 10}px`;
            canvas.style.cursor = 'pointer';
        } else {
            tooltip.style.display = 'none';
            canvas.style.cursor = 'default';
        }
    });

    canvas.addEventListener('mouseleave', () => {
        tooltip.style.display = 'none';
        canvas.style.cursor = 'default';
    });
}


// ══════════════════════════════════════════════
//  PUBLIC API
// ══════════════════════════════════════════════

function renderVisualizations(actions, agents) {
    renderSentimentTimeline('viz-timeline', actions);
    renderInteractionGraph('viz-graph', actions, agents);
}
