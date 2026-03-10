// ═══════════════════════════════════════════════════════
// SCEG FUTURISTIC DASHBOARD — app.js
// ═══════════════════════════════════════════════════════
const ROOMS = [
    { n: "Lab A1", t: "lab", e: "🔬", b: 420, d: 8 }, { n: "Lab B2", t: "lab", e: "🔬", b: 380, d: 6 },
    { n: "Lecture 101", t: "lec", e: "🎓", b: 850, d: 12 }, { n: "Lecture 202", t: "lec", e: "🎓", b: 780, d: 10 },
    { n: "Office A", t: "off", e: "🏢", b: 220, d: 5 }, { n: "Office B", t: "off", e: "🏢", b: 180, d: 4 },
    { n: "Server Rm", t: "srv", e: "🖥️", b: 2100, d: 18 }, { n: "Library", t: "com", e: "📚", b: 350, d: 7 },
    { n: "Cafeteria", t: "com", e: "☕", b: 600, d: 9 }, { n: "Gym", t: "com", e: "🏋️", b: 480, d: 6 },
    { n: "Admin", t: "off", e: "🏢", b: 260, d: 5 }, { n: "Workshop", t: "lab", e: "🔧", b: 550, d: 10 },
    { n: "Auditorium", t: "lec", e: "🎭", b: 1200, d: 15 }, { n: "Lounge", t: "com", e: "🛋️", b: 300, d: 5 },
    { n: "Research", t: "lab", e: "🧪", b: 680, d: 12 },
];
const C = ['#00ffc8', '#00d4ff', '#7c3aed', '#ec4899', '#f59e0b', '#06b6d4', '#ef4444', '#84cc16', '#f97316', '#6366f1'];
const R = (a, b) => Math.floor(Math.random() * (b - a + 1)) + a;
const RF = (a, b) => Math.random() * (b - a) + a;

function genRoom(r) {
    const h = new Date().getHours(), of = h >= 6 && h <= 18 ? Math.max(.1, Math.sin(Math.PI * (h - 6) / 12)) : .15;
    const oc = Math.max(0, Math.round(of * 10 + (Math.random() - .5) * 4));
    const pw = Math.max(50, Math.round(r.b * (.3 + .7 * Math.min(1, oc / 5)) + (Math.random() - .5) * r.b * .1));
    return {
        ...r, oc, pw, tp: (22 + (Math.random() - .5) * 3).toFixed(1), hm: (45 + (Math.random() - .5) * 16).toFixed(1),
        co: R(400, 1200), ad: Math.max(1, r.d - R(0, 3)), as: RF(0, 1).toFixed(2)
    };
}
let RS = ROOMS.map(genRoom);

// ── Particles ──
function initParticles() {
    const cv = document.getElementById('particles-bg');
    if (!cv) return;
    const cx = cv.getContext('2d');
    cv.width = window.innerWidth; cv.height = window.innerHeight;
    const pts = []; for (let i = 0; i < 80; i++)pts.push({
        x: Math.random() * cv.width, y: Math.random() * cv.height,
        vx: (Math.random() - .5) * .3, vy: (Math.random() - .5) * .3, r: Math.random() * 2 + .5
    });
    function draw() {
        cx.clearRect(0, 0, cv.width, cv.height);
        pts.forEach(p => {
            p.x += p.vx; p.y += p.vy;
            if (p.x < 0) p.x = cv.width; if (p.x > cv.width) p.x = 0; if (p.y < 0) p.y = cv.height; if (p.y > cv.height) p.y = 0;
            cx.beginPath(); cx.arc(p.x, p.y, p.r, 0, Math.PI * 2); cx.fillStyle = 'rgba(0,255,200,0.15)'; cx.fill();
        });
        // Lines
        for (let i = 0; i < pts.length; i++)for (let j = i + 1; j < pts.length; j++) {
            const dx = pts[i].x - pts[j].x, dy = pts[i].y - pts[j].y, dist = Math.sqrt(dx * dx + dy * dy);
            if (dist < 120) {
                cx.beginPath(); cx.moveTo(pts[i].x, pts[i].y); cx.lineTo(pts[j].x, pts[j].y);
                cx.strokeStyle = `rgba(0,255,200,${0.06 * (1 - dist / 120)})`; cx.stroke();
            }
        }
        requestAnimationFrame(draw);
    }
    draw();
    window.addEventListener('resize', () => { cv.width = window.innerWidth; cv.height = window.innerHeight; });
}

// ── Render ──
function updTime() { document.getElementById('nav-time').textContent = new Date().toLocaleTimeString(); }

function renderKPIs() {
    const tp = RS.reduce((s, r) => s + r.pw, 0), ap = Math.round(tp / RS.length), td = RS.reduce((s, r) => s + r.d, 0),
        ad = RS.reduce((s, r) => s + r.ad, 0), at = (RS.reduce((s, r) => s + parseFloat(r.tp), 0) / RS.length).toFixed(1),
        ck = (tp * .0005 * 24).toFixed(1), ci = Math.round(tp * .008 * 24), sp = RF(5, 22).toFixed(1),
        ef = RF(72, 95).toFixed(1);
    document.getElementById('sc').textContent = ad;
    document.getElementById('fs1').textContent = ad + ' devices';
    document.getElementById('fs2').textContent = R(200, 600) + ' msg/s';
    const ks = [
        { i: '⚡', l: 'TOTAL POWER', v: tp.toLocaleString(), u: 'W', d: '↓ ' + sp + '%', dc: 'md-g', bp: R(40, 80), bc: 'var(--neon)', cc: 'c-g' },
        { i: '🌡️', l: 'AVG TEMP', v: at, u: '°C', d: 'Optimal', dc: 'md-b', bp: R(40, 70), bc: 'var(--neon2)', cc: 'c-b' },
        { i: '📡', l: 'SENSORS', v: ad, u: '/' + td, d: 'All Online', dc: 'md-g', bp: Math.round(ad / td * 100), bc: 'var(--p)', cc: 'c-p' },
        { i: '🏢', l: 'ROOMS', v: RS.length, u: '', d: '100% Coverage', dc: 'md-g', bp: 100, bc: 'var(--cy)', cc: 'c-cy' },
        { i: '🌿', l: 'CARBON', v: ck, u: 'kg/day', d: '↓ ' + R(3, 12) + '%', dc: 'md-g', bp: R(20, 60), bc: 'var(--neon)', cc: 'c-g' },
        { i: '💰', l: 'DAILY COST', v: '₹' + ci.toLocaleString(), u: '', d: 'Save ₹' + R(200, 800), dc: 'md-g', bp: R(30, 70), bc: 'var(--am)', cc: 'c-am' },
    ];
    document.getElementById('kpi').innerHTML = ks.map(k => `
        <div class="c ${k.cc}"><div class="mi">${k.i}</div><div class="ml">${k.l}</div>
        <div class="mv">${k.v} <span class="mu">${k.u}</span></div>
        <div class="md ${k.dc}">${k.d}</div>
        <div class="mbar"><div class="mbar-f" style="width:${k.bp}%;background:${k.bc};color:${k.bc}"></div></div></div>`).join('');

    // Efficiency ring
    document.getElementById('eff-val').textContent = ef + '%';
    const ring = document.getElementById('eff-ring');
    ring.setAttribute('stroke-dasharray', `${ef * 2.51} 251`);
}

function renderRooms() {
    document.getElementById('rooms').innerHTML = RS.map(r => {
        const col = r.pw < 300 ? 'var(--neon)' : r.pw < 800 ? 'var(--am)' : 'var(--rd)';
        const bc = r.oc > 3 ? 'rb-o' : r.oc > 0 ? 'rb-l' : 'rb-e';
        const bt = r.oc > 0 ? '👥 ' + r.oc : 'Empty';
        const an = r.as > 0.7 ? '<div style="color:var(--rd);font-size:.65rem;margin-top:4px">⚠️ Anomaly</div>' : '';
        return `<div class="rm"><div class="rm-e">${r.e}</div><div class="rm-n">${r.n}</div>
        <div class="rm-p" style="color:${col}">${r.pw}W</div>
        <div class="rm-d">🌡️${r.tp}°C · 💧${r.hm}%</div>
        <div class="rm-b ${bc}">${bt}</div>${an}</div>`;
    }).join('');
}

function renderAlerts() {
    const ts = [{ t: 'Power Spike', d: 'Sudden power increase', s: 'high' }, { t: 'Lights On Empty', d: 'Lights in unoccupied room', s: 'medium' },
    { t: 'HVAC Anomaly', d: 'HVAC outside schedule', s: 'high' }, { t: 'Standby Waste', d: 'Devices in standby', s: 'low' },
    { t: 'Temp Deviation', d: 'Temperature off setpoint', s: 'medium' }, { t: 'CO₂ High', d: 'CO₂ exceeds limit', s: 'medium' },
    { t: 'Peak Demand', d: 'Approaching peak threshold', s: 'high' }, { t: 'Occupancy Mismatch', d: 'Power vs occupancy mismatch', s: 'medium' }];
    const als = []; for (let i = 0; i < R(5, 8); i++) {
        const a = ts[R(0, ts.length - 1)], rm = ROOMS[R(0, ROOMS.length - 1)].n;
        als.push({ ...a, rm, pw: R(20, 200) + 'W', cf: (RF(.7, .99) * 100).toFixed(0), ti: new Date(Date.now() - R(0, 30) * 6e4).toLocaleTimeString() });
    }
    als.sort((a, b) => ({ high: 0, medium: 1, low: 2 }[a.s]) - ({ high: 0, medium: 1, low: 2 }[b.s]));
    document.getElementById('ac').textContent = als.length + ' ACTIVE';
    document.getElementById('al').innerHTML = als.map(a => {
        const cl = a.s === 'high' ? 'ai-h' : a.s === 'medium' ? 'ai-m' : 'ai-l', ic = a.s === 'high' ? '🔴' : a.s === 'medium' ? '🟡' : '🟢';
        return `<div class="ai ${cl}"><div class="ai-i">${ic}</div><div><div class="ai-t">${a.t} — ${a.rm}</div>
        <div class="ai-d">${a.d}</div><div class="ai-m2">⏱ ${a.ti} · ${a.pw} · ${a.cf}% conf</div></div></div>`;
    }).join('');
}

function renderRecs() {
    const as = [{ a: 'Auto lighting off', x: 'Room empty 30+ min' }, { a: 'HVAC optimize', x: 'Adjust temp 2°C' },
    { a: 'Device power-down', x: 'Standby devices detected' }, { a: 'Solar redirect', x: 'Solar > campus load' },
    { a: 'Load shifting', x: 'Move to off-peak hours' }, { a: 'LED retrofit', x: '60% lighting savings' },
    { a: 'Insulation upgrade', x: 'Reduce HVAC 25%' }, { a: 'Smart scheduling', x: 'Auto-schedule equipment' }];
    const rs = []; for (let i = 0; i < R(4, 7); i++) {
        const a = as[R(0, as.length - 1)], rm = ROOMS[R(0, ROOMS.length - 1)].n;
        rs.push({ ...a, rm, sw: R(15, 120), sk: RF(.5, 8).toFixed(1), pr: ['HIGH', 'MEDIUM', 'LOW'][R(0, 2)], ro: R(3, 18) });
    }
    document.getElementById('rl').innerHTML = rs.map(r => {
        const ic = r.pr === 'HIGH' ? '🔴' : r.pr === 'MEDIUM' ? '🟡' : '🟢';
        return `<div class="ri"><div class="ri-t">${ic} ${r.rm}: ${r.a}</div><div class="ri-b">${r.x}</div>
        <div class="ri-f"><span class="ri-s">💚 ${r.sw}W (${r.sk} kWh/day)</span><span class="ri-r">ROI: ${r.ro}mo</span></div></div>`;
    }).join('');
}

function renderSust() {
    const tp = RS.reduce((s, r) => s + r.pw, 0);
    const its = [{ i: '🌳', v: R(12, 35), l: 'Trees Saved' }, { i: '⚡', v: RF(5, 22).toFixed(1) + '%', l: 'Energy Reduced' },
    { i: '🌍', v: (tp * .0005 * 24).toFixed(1) + ' kg', l: 'Carbon Offset/Day' }, { i: '💧', v: R(500, 2000) + ' L', l: 'Water Saved' },
    { i: '♻️', v: R(70, 98) + '%', l: 'Renewable Usage' }];
    document.getElementById('sust').innerHTML = its.map(i => `<div class="su"><div class="su-i">${i.i}</div>
        <div class="su-v">${i.v}</div><div class="su-l">${i.l}</div></div>`).join('');
}

function renderArch() {
    const its = [{ i: '🔬', t: 'Data Collection', d: 'Async IoT sensors with MQTT protocol. Realistic power, temp, humidity, occupancy.', c: 'var(--neon)' },
    { i: '⚡', t: 'Stream Processing', d: 'Pathway real-time pipeline. Sub-second latency with queue management.', c: 'var(--neon2)' },
    { i: '🧠', t: 'AI/ML Engine', d: 'Isolation Forest, LightGBM, Z-Score, IQR, RAG recommendations.', c: 'var(--p)' },
    { i: '📊', t: 'Visualization', d: 'Interactive Chart.js, glassmorphism UI, auto-refresh, environmental monitoring.', c: 'var(--pk)' }];
    document.getElementById('arch').innerHTML = its.map(i => `<div class="ar"><div class="ar-i">${i.i}</div>
        <div class="ar-t" style="color:${i.c}">${i.t}</div><div class="ar-d">${i.d}</div></div>`).join('');
}

function renderTech() {
    const ts = [{ i: '🐍', n: 'Python', d: 'Core' }, { i: '📊', n: 'Chart.js', d: 'Charts' }, { i: '🤖', n: 'scikit-learn', d: 'ML' },
    { i: '⚡', n: 'Pathway', d: 'Streaming' }, { i: '🐳', n: 'Docker', d: 'Deploy' }, { i: '🌐', n: 'HTML/CSS/JS', d: 'Frontend' },
    { i: '🔌', n: 'MQTT', d: 'IoT Protocol' }, { i: '☁️', n: 'Snowflake', d: 'Data Lake' }];
    document.getElementById('tech').innerHTML = ts.map(t => `<div class="te"><div class="te-i">${t.i}</div>
        <div class="te-n">${t.n}</div><div class="te-d">${t.d}</div></div>`).join('');
}

function renderWeather() {
    const weathers = ['☀️ Sunny', '⛅ Partly Cloudy', '🌤️ Clear', '🌦️ Light Rain'];
    const w = weathers[R(0, weathers.length - 1)];
    const temp = R(28, 36);
    document.getElementById('ww').innerHTML = `<div class="ww-i">${w.split(' ')[0]}</div>
        <div><div class="ww-t">${temp}°C</div><div class="ww-d">${w} · Chennai Campus · Updated ${new Date().toLocaleTimeString()}</div></div>`;
}

// ── Charts ──
Chart.defaults.color = '#64748b'; Chart.defaults.borderColor = 'rgba(255,255,255,0.03)'; Chart.defaults.font.family = 'Inter';
let charts = {};

function makeCharts() {
    // Power trend
    const labels = [], now = Date.now();
    for (let i = 29; i >= 0; i--)labels.push(new Date(now - i * 30000).toLocaleTimeString());
    const ds = ROOMS.slice(0, 6).map((r, i) => ({
        label: r.n,
        data: Array.from({ length: 30 }, () => r.b * (.5 + .5 * Math.random()) + (Math.random() - .5) * r.b * .1),
        borderColor: C[i], backgroundColor: C[i] + '12', fill: true, tension: .4, borderWidth: 2, pointRadius: 0
    }));
    charts.pw = new Chart(document.getElementById('chPow'), {
        type: 'line', data: { labels, datasets: ds },
        options: { responsive: true, interaction: { mode: 'index', intersect: false }, scales: { y: { title: { display: true, text: 'W' } } }, plugins: { legend: { position: 'top' } }, animation: { duration: 600 } }
    });

    // Forecast
    const fl = [], tp = RS.reduce((s, r) => s + r.pw, 0);
    for (let i = 0; i < 12; i++)fl.push(new Date(now + (i + 1) * 5 * 6e4).toLocaleTimeString());
    const pred = Array.from({ length: 12 }, (_, i) => tp + (Math.random() - .5) * tp * .04 * (i + 1));
    charts.fc = new Chart(document.getElementById('chFor'), {
        type: 'line', data: {
            labels: fl, datasets: [
                { label: 'Upper', data: pred.map(v => v + tp * .05), borderColor: 'transparent', backgroundColor: 'rgba(0,212,255,0.06)', fill: '+1', pointRadius: 0 },
                { label: 'Lower', data: pred.map(v => v - tp * .05), borderColor: 'transparent', fill: false, pointRadius: 0 },
                { label: 'Predicted', data: pred, borderColor: '#00d4ff', borderWidth: 3, tension: .4, pointRadius: 4, pointBackgroundColor: '#00d4ff', fill: false }]
        },
        options: { responsive: true, scales: { y: { title: { display: true, text: 'W' } } }, plugins: { legend: { display: false } } }
    });

    // Hourly
    const hd = Array.from({ length: 24 }, (_, h) => { const f = h >= 6 && h <= 18 ? Math.max(.2, Math.sin(Math.PI * (h - 6) / 12)) : .2; return tp * f * (.9 + Math.random() * .2) / 1e3; });
    const ch = new Date().getHours();
    charts.hr = new Chart(document.getElementById('chHr'), {
        type: 'bar', data: {
            labels: Array.from({ length: 24 }, (_, i) => `${String(i).padStart(2, '0')}:00`),
            datasets: [{ data: hd, backgroundColor: hd.map((_, i) => i === ch ? '#00ffc8' : '#00d4ff'), borderRadius: 4 }]
        },
        options: { responsive: true, plugins: { legend: { display: false } }, scales: { y: { title: { display: true, text: 'kWh' } } } }
    });

    // Donut
    charts.dn = new Chart(document.getElementById('chDon'), {
        type: 'doughnut', data: {
            labels: ['HVAC', 'Lighting', 'Computing', 'Lab', 'Others'],
            datasets: [{ data: [35, 25, 18, 12, 10], backgroundColor: C.slice(0, 5), borderWidth: 0 }]
        }, options: { responsive: true, cutout: '65%', plugins: { legend: { position: 'bottom' } } }
    });

    // Weekly
    charts.wk = new Chart(document.getElementById('chWk'), {
        type: 'bar', data: {
            labels: ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'],
            datasets: [{ label: 'Actual', data: Array.from({ length: 7 }, () => RF(80, 160)), backgroundColor: '#00d4ff', borderRadius: 4 },
            { label: 'Target', data: Array(7).fill(100), type: 'line', borderColor: '#ef4444', borderDash: [5, 5], borderWidth: 2, pointRadius: 0, fill: false }]
        },
        options: { responsive: true, plugins: { legend: { position: 'bottom' } }, scales: { y: { title: { display: true, text: 'kWh' } } } }
    });

    // Anomaly scatter
    const nm = Array.from({ length: 80 }, () => ({ x: RF(-2, 2), y: RF(-2, 2) })), an = Array.from({ length: 6 }, () => ({ x: RF(-3.5, 3.5), y: RF(-3.5, 3.5) }));
    charts.an = new Chart(document.getElementById('chAn'), {
        type: 'scatter', data: {
            datasets: [
                { label: 'Normal', data: nm, backgroundColor: 'rgba(0,212,255,0.4)', pointRadius: 5 },
                { label: 'Anomaly', data: an, backgroundColor: 'rgba(239,68,68,0.7)', pointRadius: 10, pointStyle: 'crossRot' }]
        },
        options: { responsive: true, plugins: { legend: { position: 'bottom' } } }
    });

    // Env charts
    const rn = RS.slice(0, 8).map(r => r.n);
    charts.tp = new Chart(document.getElementById('chTp'), {
        type: 'bar', data: {
            labels: rn,
            datasets: [{ data: RS.slice(0, 8).map(r => parseFloat(r.tp)), backgroundColor: RS.slice(0, 8).map(r => parseFloat(r.tp) < 24 ? '#00ffc8' : parseFloat(r.tp) < 26 ? '#f59e0b' : '#ef4444'), borderRadius: 4 }]
        },
        options: { responsive: true, indexAxis: 'y', plugins: { legend: { display: false } } }
    });
    charts.hm = new Chart(document.getElementById('chHm'), {
        type: 'bar', data: {
            labels: rn,
            datasets: [{ data: RS.slice(0, 8).map(r => parseFloat(r.hm)), backgroundColor: '#06b6d4', borderRadius: 4 }]
        },
        options: { responsive: true, indexAxis: 'y', plugins: { legend: { display: false } } }
    });
    charts.co = new Chart(document.getElementById('chCo'), {
        type: 'bar', data: {
            labels: rn,
            datasets: [{ data: RS.slice(0, 8).map(r => r.co), backgroundColor: RS.slice(0, 8).map(r => r.co < 800 ? '#00ffc8' : r.co < 1000 ? '#f59e0b' : '#ef4444'), borderRadius: 4 }]
        },
        options: { responsive: true, indexAxis: 'y', plugins: { legend: { display: false } } }
    });

    // Radar
    charts.rd = new Chart(document.getElementById('chRd'), {
        type: 'radar', data: {
            labels: ['Power Efficiency', 'HVAC Optimization', 'Lighting Control', 'Occupancy Utilization', 'Renewable Usage', 'Carbon Reduction'],
            datasets: [{
                label: 'Current', data: [RF(60, 95), RF(60, 95), RF(60, 95), RF(60, 95), RF(60, 95), RF(60, 95)],
                borderColor: '#00ffc8', backgroundColor: 'rgba(0,255,200,0.1)', borderWidth: 2, pointBackgroundColor: '#00ffc8'
            },
            { label: 'Target', data: [90, 90, 90, 90, 90, 90], borderColor: '#00d4ff', backgroundColor: 'rgba(0,212,255,0.05)', borderWidth: 2, borderDash: [5, 5], pointRadius: 0 }]
        },
        options: {
            responsive: true, scales: { r: { grid: { color: 'rgba(255,255,255,0.04)' }, ticks: { display: false }, pointLabels: { color: '#94a3b8', font: { size: 10 } } } },
            plugins: { legend: { position: 'bottom' } }
        }
    });

    // Polar
    charts.pl = new Chart(document.getElementById('chPl'), {
        type: 'polarArea', data: {
            labels: ['Lab', 'Lecture', 'Office', 'Server', 'Common'],
            datasets: [{ data: [R(300, 600), R(700, 1000), R(150, 300), R(1800, 2200), R(300, 600)], backgroundColor: C.slice(0, 5).map(c => c + '40'), borderColor: C.slice(0, 5), borderWidth: 2 }]
        },
        options: { responsive: true, plugins: { legend: { position: 'bottom' } }, scales: { r: { grid: { color: 'rgba(255,255,255,0.04)' }, ticks: { display: false } } } }
    });
}

function refresh() {
    RS = ROOMS.map(genRoom); renderKPIs(); renderRooms(); renderAlerts(); renderRecs(); renderSust(); renderWeather(); updTime();
    if (charts.pw) {
        const n = new Date().toLocaleTimeString(); charts.pw.data.labels.push(n); charts.pw.data.labels.shift();
        charts.pw.data.datasets.forEach((ds, i) => { ds.data.push(ROOMS[i].b * (.5 + .5 * Math.random()) + (Math.random() - .5) * ROOMS[i].b * .1); ds.data.shift(); });
        charts.pw.update('none');
    }
}

// Nav smooth scroll
document.querySelectorAll('.nav-links a').forEach(a => {
    a.addEventListener('click', e => {
        e.preventDefault();
        const t = document.querySelector(a.getAttribute('href')); if (t) t.scrollIntoView({ behavior: 'smooth', block: 'start' });
        document.querySelectorAll('.nav-links a').forEach(x => x.classList.remove('active')); a.classList.add('active');
    });
});

// Tabs
document.querySelectorAll('.tab').forEach(t => {
    t.addEventListener('click', () => {
        const g = t.closest('.tabs').dataset.group;
        document.querySelectorAll(`.tab[data-group="${g}"]`).forEach(x => x.classList.remove('active')); t.classList.add('active');
        document.querySelectorAll(`.tc[data-group="${g}"]`).forEach(x => x.classList.remove('active'));
        document.querySelector(`.tc[data-tab="${t.dataset.tab}"]`).classList.add('active');
    });
});

// ── Interactive Predictor ──
const predForm = document.getElementById('pred-form');
if (predForm) {
    predForm.addEventListener('submit', (e) => {
        e.preventDefault();
        const rt = document.getElementById('pf-rt').value;
        const pw = parseFloat(document.getElementById('pf-pw').value);
        const tp = parseFloat(document.getElementById('pf-tp').value);
        const oc = parseInt(document.getElementById('pf-oc').value);
        const ad = parseInt(document.getElementById('pf-ad').value);
        const rb = document.getElementById('pr-res');
        rb.innerHTML = '<div class="pr-empty" style="animation:faPulse 1.5s infinite">Running AI Models...</div>';
        setTimeout(() => {
            let am = false, rx = '', nw = (pw * (1 + (Math.random() * 0.1 - 0.05))).toFixed(0);
            if (pw > 100 && oc === 0) { am = true; rx = 'High power detected in empty room. Auto-shutdown recommended for lighting and non-essential devices.'; }
            else if (tp > 26 && pw > 500) { am = true; rx = 'HVAC anomaly detected. High power consumption but temperature remains high. Check HVAC system efficiency.'; nw = (pw * 1.15).toFixed(0); }
            else if (pw > 2000 && rt !== 'Server') { am = true; rx = 'Extremely high power consumption for ' + rt + '. Immediate inspection required.'; }
            else { rx = 'Normal consumption patterns. No immediate action required. Continue standard operation.'; if (rt === 'Server') rx = 'Server room cooling functioning optimally. Power usage in expected range.'; }
            const sm = am ? '<div class="pr-stat" style="color:var(--rd)">🔴 ANOMALY DETECTED</div>' : '<div class="pr-stat" style="color:var(--g)">🟢 NORMAL OPERATION</div>';
            rb.innerHTML = `${sm}
                <div class="pr-item"><span class="pr-lbl">AI Confidence:</span> <span class="pr-val" style="color:var(--neon2)">${RF(88, 99).toFixed(1)}%</span></div>
                <div class="pr-item"><span class="pr-lbl">Predicted T+15m:</span> <span class="pr-val">${nw} W</span></div>
                <div class="pr-item"><span class="pr-lbl">Safety Priority:</span> <span class="pr-val" style="color:${am ? 'var(--am)' : 'var(--neon)'}">${am ? 'HIGH' : 'LOW'}</span></div>
                <div class="pr-rec"><strong>💡 AI Suggestion:</strong><br>${rx}</div>`;
        }, 1200);
    });
}

// Init
function init() { renderKPIs(); renderRooms(); renderAlerts(); renderRecs(); renderSust(); renderArch(); renderTech(); renderWeather(); makeCharts(); updTime(); }
init(); initParticles();
setInterval(refresh, 5000); setInterval(updTime, 1000);
