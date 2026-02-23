/**
 * FraudLens — Banking Fraud Visual Analytics Dashboard
 * =====================================================
 * Interactive dashboard for fraud pattern identification.
 * Loads pre-computed JSON data and renders charts, heatmaps,
 * network graphs, and filterable transaction tables.
 */

// ─── Global State ──────────────────────────────────────────────────────────────
let transactionData = null;
let heatmapData = null;
let clusterData = null;
let modelMetrics = null;
let networkData = null;

let currentPage = 1;
const PAGE_SIZE = 50;
let filteredTransactions = [];
let sortColumn = 'risk_score';
let sortDirection = 'desc';

// Chart instances for cleanup
let chartInstances = {};

// ─── Tab Navigation ────────────────────────────────────────────────────────────
document.querySelectorAll('.nav-tab').forEach(tab => {
    tab.addEventListener('click', () => {
        document.querySelectorAll('.nav-tab').forEach(t => t.classList.remove('active'));
        document.querySelectorAll('.tab-panel').forEach(p => p.classList.remove('active'));
        tab.classList.add('active');
        document.getElementById(`panel-${tab.dataset.tab}`).classList.add('active');
    });
});

// ─── Data Loading ──────────────────────────────────────────────────────────────
async function loadData() {
    try {
        const [txnRes, heatRes, clustRes, modelRes, netRes] = await Promise.all([
            fetch('transaction_data.json').then(r => r.json()),
            fetch('heatmap_data.json').then(r => r.json()),
            fetch('cluster_data.json').then(r => r.json()),
            fetch('model_metrics.json').then(r => r.json()),
            fetch('network_data.json').then(r => r.json()),
        ]);

        transactionData = txnRes;
        heatmapData = heatRes;
        clusterData = clustRes;
        modelMetrics = modelRes;
        networkData = netRes;

        initDashboard();
    } catch (err) {
        console.error('Failed to load data:', err);
        document.querySelector('.main-content').innerHTML = `
            <div class="loading-overlay">
                <div style="font-size:48px;">⚠️</div>
                <div class="loading-text">Failed to load data files. Please ensure JSON files are in the same directory.</div>
                <div style="font-size:12px; color: var(--text-dim);">${err.message}</div>
            </div>
        `;
    }
}

// ─── Initialize Dashboard ──────────────────────────────────────────────────────
function initDashboard() {
    renderMetrics();
    renderHourlyChart();
    renderCategoryChart();
    renderAmountDistChart();
    renderHeatmaps();
    renderClusterChart();
    renderConfusionMatrix();
    renderPRChart();
    renderROCChart();
    renderFeatureImportance();
    initTransactionTable();
    renderNetworkGraph();
}

// ─── Overview Metrics ──────────────────────────────────────────────────────────
function renderMetrics() {
    const s = transactionData.summary;
    const metrics = [
        { label: 'Total Transactions', value: s.total.toLocaleString(), change: 'Jan 1–31, 2025', type: 'neutral', icon: '📄' },
        { label: 'Fraud Detected', value: s.fraud_count.toLocaleString(), change: `${s.fraud_rate}% of total`, type: 'negative', icon: '🚨' },
        { label: 'Avg Amount', value: `$${s.avg_amount.toFixed(2)}`, change: 'Per transaction', type: 'neutral', icon: '💵' },
        { label: 'Avg Risk Score', value: s.avg_risk.toFixed(1), change: `${s.high_risk_count} high-risk flagged`, type: 'negative', icon: '⚡' },
        { label: 'Model Recall', value: `${(modelMetrics.recall * 100).toFixed(1)}%`, change: 'Fraud detection rate', type: 'positive', icon: '🎯' },
        { label: 'False Positive Rate', value: `${(modelMetrics.false_positive_rate * 100).toFixed(1)}%`, change: 'Customer friction', type: 'negative', icon: '⚖️' },
    ];

    const grid = document.getElementById('metrics-grid');
    grid.innerHTML = metrics.map(m => `
        <div class="metric-card">
            <div class="metric-label">${m.label}</div>
            <div class="metric-value">${m.value}</div>
            <div class="metric-change ${m.type}">${m.change}</div>
            <div class="metric-icon">${m.icon}</div>
        </div>
    `).join('');
}

// ─── Hourly Transaction Chart ──────────────────────────────────────────────────
function renderHourlyChart() {
    const ctx = document.getElementById('hourly-chart').getContext('2d');
    if (chartInstances['hourly']) chartInstances['hourly'].destroy();

    chartInstances['hourly'] = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: heatmapData.hours.map(h => `${h.toString().padStart(2, '0')}:00`),
            datasets: [
                {
                    label: 'Normal',
                    data: heatmapData.hourly_total.map((t, i) => t - heatmapData.hourly_fraud[i]),
                    backgroundColor: 'rgba(99, 102, 241, 0.5)',
                    borderColor: 'rgba(99, 102, 241, 0.8)',
                    borderWidth: 1,
                    borderRadius: 4,
                },
                {
                    label: 'Fraud',
                    data: heatmapData.hourly_fraud,
                    backgroundColor: 'rgba(239, 68, 68, 0.7)',
                    borderColor: 'rgba(239, 68, 68, 0.9)',
                    borderWidth: 1,
                    borderRadius: 4,
                }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { labels: { color: '#94a3b8', font: { family: 'Inter', size: 11 } } },
                tooltip: {
                    backgroundColor: 'rgba(15, 23, 42, 0.95)',
                    borderColor: 'rgba(99, 102, 241, 0.3)',
                    borderWidth: 1,
                    titleFont: { family: 'Inter' },
                    bodyFont: { family: 'JetBrains Mono', size: 11 },
                    padding: 10,
                    cornerRadius: 8,
                }
            },
            scales: {
                x: {
                    stacked: true,
                    grid: { color: 'rgba(255,255,255,0.04)' },
                    ticks: { color: '#64748b', font: { family: 'JetBrains Mono', size: 10 } },
                },
                y: {
                    stacked: true,
                    grid: { color: 'rgba(255,255,255,0.04)' },
                    ticks: { color: '#64748b', font: { family: 'JetBrains Mono', size: 10 } },
                }
            },
            animation: { duration: 1000, easing: 'easeOutQuart' },
        }
    });
}

// ─── Category Chart ────────────────────────────────────────────────────────────
function renderCategoryChart() {
    const categoryCounts = {};
    const fraudCounts = {};
    transactionData.transactions.forEach(t => {
        categoryCounts[t.category] = (categoryCounts[t.category] || 0) + 1;
        if (t.is_fraud) fraudCounts[t.category] = (fraudCounts[t.category] || 0) + 1;
    });

    const categories = Object.keys(categoryCounts).sort();
    const ctx = document.getElementById('category-chart').getContext('2d');
    if (chartInstances['category']) chartInstances['category'].destroy();

    chartInstances['category'] = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: categories,
            datasets: [
                {
                    label: 'Total',
                    data: categories.map(c => categoryCounts[c]),
                    backgroundColor: 'rgba(99, 102, 241, 0.4)',
                    borderColor: 'rgba(99, 102, 241, 0.7)',
                    borderWidth: 1,
                    borderRadius: 4,
                },
                {
                    label: 'Fraud',
                    data: categories.map(c => fraudCounts[c] || 0),
                    backgroundColor: 'rgba(239, 68, 68, 0.6)',
                    borderColor: 'rgba(239, 68, 68, 0.9)',
                    borderWidth: 1,
                    borderRadius: 4,
                }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            indexAxis: 'y',
            plugins: {
                legend: { labels: { color: '#94a3b8', font: { family: 'Inter', size: 11 } } },
                tooltip: {
                    backgroundColor: 'rgba(15, 23, 42, 0.95)',
                    borderColor: 'rgba(99, 102, 241, 0.3)',
                    borderWidth: 1,
                    bodyFont: { family: 'JetBrains Mono', size: 11 },
                    padding: 10,
                    cornerRadius: 8,
                }
            },
            scales: {
                x: {
                    grid: { color: 'rgba(255,255,255,0.04)' },
                    ticks: { color: '#64748b', font: { family: 'JetBrains Mono', size: 10 } },
                },
                y: {
                    grid: { display: false },
                    ticks: { color: '#94a3b8', font: { family: 'Inter', size: 11 } },
                }
            },
            animation: { duration: 1000, easing: 'easeOutQuart' },
        }
    });
}

// ─── Amount Distribution ───────────────────────────────────────────────────────
function renderAmountDistChart() {
    const bins = [0, 50, 100, 200, 500, 1000, 2000, 5000, 10000, 50000];
    const binLabels = bins.slice(0, -1).map((b, i) => `$${b}–$${bins[i+1]}`);

    const normalBins = new Array(bins.length - 1).fill(0);
    const fraudBins = new Array(bins.length - 1).fill(0);

    transactionData.transactions.forEach(t => {
        for (let i = 0; i < bins.length - 1; i++) {
            if (t.amount >= bins[i] && t.amount < bins[i + 1]) {
                if (t.is_fraud) fraudBins[i]++;
                else normalBins[i]++;
                break;
            }
        }
    });

    const ctx = document.getElementById('amount-dist-chart').getContext('2d');
    if (chartInstances['amount']) chartInstances['amount'].destroy();

    chartInstances['amount'] = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: binLabels,
            datasets: [
                {
                    label: 'Normal',
                    data: normalBins,
                    backgroundColor: 'rgba(6, 182, 212, 0.4)',
                    borderColor: 'rgba(6, 182, 212, 0.7)',
                    borderWidth: 1,
                    borderRadius: 4,
                },
                {
                    label: 'Fraud',
                    data: fraudBins,
                    backgroundColor: 'rgba(239, 68, 68, 0.6)',
                    borderColor: 'rgba(239, 68, 68, 0.9)',
                    borderWidth: 1,
                    borderRadius: 4,
                }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { labels: { color: '#94a3b8', font: { family: 'Inter', size: 11 } } },
                tooltip: {
                    backgroundColor: 'rgba(15, 23, 42, 0.95)',
                    borderColor: 'rgba(99, 102, 241, 0.3)',
                    borderWidth: 1,
                    bodyFont: { family: 'JetBrains Mono', size: 11 },
                    padding: 10,
                    cornerRadius: 8,
                }
            },
            scales: {
                x: {
                    grid: { color: 'rgba(255,255,255,0.04)' },
                    ticks: { color: '#64748b', font: { family: 'Inter', size: 10 }, maxRotation: 45 },
                },
                y: {
                    grid: { color: 'rgba(255,255,255,0.04)' },
                    ticks: { color: '#64748b', font: { family: 'JetBrains Mono', size: 10 } },
                }
            },
            animation: { duration: 1000, easing: 'easeOutQuart' },
        }
    });
}

// ─── Heatmaps ──────────────────────────────────────────────────────────────────
function renderHeatmaps() {
    renderHeatmap('heatmap-all', heatmapData.heatmap, heatmapData.days, false);
    renderHeatmap('heatmap-fraud', heatmapData.fraud_heatmap, heatmapData.days, true);
}

function renderHeatmap(containerId, data, days, isFraud) {
    const container = document.getElementById(containerId);
    const maxVal = Math.max(...data.flat());

    let html = '<table class="heatmap-table"><thead><tr><th>Hour</th>';
    days.forEach(d => { html += `<th>${d}</th>`; });
    html += '</tr></thead><tbody>';

    for (let hour = 0; hour < 24; hour++) {
        html += `<tr><th>${hour.toString().padStart(2, '0')}:00</th>`;
        for (let day = 0; day < 7; day++) {
            const val = data[hour][day];
            const intensity = maxVal > 0 ? val / maxVal : 0;
            const bg = isFraud
                ? getHeatColor(intensity, [[0, 'rgba(15,23,42,0.3)'], [0.3, 'rgba(239,68,68,0.2)'], [0.6, 'rgba(239,68,68,0.5)'], [1, 'rgba(239,68,68,0.9)']])
                : getHeatColor(intensity, [[0, 'rgba(15,23,42,0.3)'], [0.3, 'rgba(6,182,212,0.2)'], [0.6, 'rgba(99,102,241,0.4)'], [1, 'rgba(139,92,246,0.8)']]);
            const textColor = intensity > 0.5 ? '#fff' : '#94a3b8';
            html += `<td style="background:${bg};color:${textColor};" title="${days[day]} ${hour}:00 — ${val} transactions">${val}</td>`;
        }
        html += '</tr>';
    }

    html += '</tbody></table>';
    container.innerHTML = html;
}

function getHeatColor(intensity, stops) {
    for (let i = stops.length - 1; i >= 0; i--) {
        if (intensity >= stops[i][0]) return stops[i][1];
    }
    return stops[0][1];
}

// ─── PCA Cluster Plot ──────────────────────────────────────────────────────────
function renderClusterChart() {
    const points = clusterData.points;
    const clusterColors = [
        'rgba(99, 102, 241, 0.6)',
        'rgba(6, 182, 212, 0.6)',
        'rgba(245, 158, 11, 0.6)',
        'rgba(16, 185, 129, 0.6)',
    ];
    const fraudColor = 'rgba(239, 68, 68, 0.9)';

    // Separate fraud and normal
    const normalPoints = points.filter(p => !p.is_fraud);
    const fraudPoints = points.filter(p => p.is_fraud);

    // Group normal by cluster
    const clusterGroups = {};
    normalPoints.forEach(p => {
        if (!clusterGroups[p.cluster]) clusterGroups[p.cluster] = [];
        clusterGroups[p.cluster].push(p);
    });

    const datasets = [];
    Object.keys(clusterGroups).sort().forEach(cluster => {
        datasets.push({
            label: `Cluster ${cluster}`,
            data: clusterGroups[cluster].map(p => ({ x: p.pc1, y: p.pc2 })),
            backgroundColor: clusterColors[cluster % clusterColors.length],
            borderColor: clusterColors[cluster % clusterColors.length].replace('0.6', '0.9'),
            borderWidth: 1,
            pointRadius: 3,
            pointHoverRadius: 6,
        });
    });

    // Fraud overlay
    datasets.push({
        label: 'Fraud',
        data: fraudPoints.map(p => ({ x: p.pc1, y: p.pc2 })),
        backgroundColor: fraudColor,
        borderColor: 'rgba(239, 68, 68, 1)',
        borderWidth: 1.5,
        pointRadius: 5,
        pointHoverRadius: 8,
        pointStyle: 'triangle',
    });

    const ctx = document.getElementById('cluster-chart').getContext('2d');
    if (chartInstances['cluster']) chartInstances['cluster'].destroy();

    chartInstances['cluster'] = new Chart(ctx, {
        type: 'scatter',
        data: { datasets },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    labels: { color: '#94a3b8', font: { family: 'Inter', size: 11 }, usePointStyle: true, pointStyle: 'circle' },
                },
                tooltip: {
                    backgroundColor: 'rgba(15, 23, 42, 0.95)',
                    borderColor: 'rgba(99, 102, 241, 0.3)',
                    borderWidth: 1,
                    bodyFont: { family: 'JetBrains Mono', size: 11 },
                    padding: 10,
                    cornerRadius: 8,
                    callbacks: {
                        label: function(context) {
                            const dsi = context.datasetIndex;
                            const di = context.dataIndex;
                            const srcPoints = dsi < datasets.length - 1
                                ? clusterGroups[Object.keys(clusterGroups).sort()[dsi]]
                                : fraudPoints;
                            const p = srcPoints[di];
                            if (p) {
                                return [
                                    `TXN: ${p.txn_id}`,
                                    `Amount: $${p.amount.toFixed(2)}`,
                                    `Risk: ${p.risk_score}`,
                                    `Category: ${p.category}`,
                                ];
                            }
                            return `PC1: ${context.parsed.x.toFixed(2)}, PC2: ${context.parsed.y.toFixed(2)}`;
                        }
                    }
                }
            },
            scales: {
                x: {
                    title: { display: true, text: 'Principal Component 1', color: '#94a3b8', font: { family: 'Inter', size: 12 } },
                    grid: { color: 'rgba(255,255,255,0.04)' },
                    ticks: { color: '#64748b', font: { family: 'JetBrains Mono', size: 10 } },
                },
                y: {
                    title: { display: true, text: 'Principal Component 2', color: '#94a3b8', font: { family: 'Inter', size: 12 } },
                    grid: { color: 'rgba(255,255,255,0.04)' },
                    ticks: { color: '#64748b', font: { family: 'JetBrains Mono', size: 10 } },
                }
            },
            animation: { duration: 1200, easing: 'easeOutQuart' },
        }
    });

    // Info text
    document.getElementById('cluster-info').innerHTML = `
        K-Means (k=${clusterData.k}) clustering applied to ${clusterData.total_points.toLocaleString()} transactions.
        Showing ${clusterData.displayed_points.toLocaleString()} points (${clusterData.points.filter(p => p.is_fraud).length} fraud highlighted as red triangles).
        Clusters sized: ${clusterData.centroids.map(c => c.size.toLocaleString()).join(', ')}.
    `;
}

// ─── Transaction Table ─────────────────────────────────────────────────────────
function initTransactionTable() {
    // Populate category filter
    const catFilter = document.getElementById('category-filter');
    transactionData.summary.categories.sort().forEach(cat => {
        const opt = document.createElement('option');
        opt.value = cat;
        opt.textContent = cat;
        catFilter.appendChild(opt);
    });

    // Event listeners
    document.getElementById('risk-filter').addEventListener('input', updateTable);
    document.getElementById('category-filter').addEventListener('change', updateTable);
    document.getElementById('fraud-filter').addEventListener('change', updateTable);
    document.getElementById('search-filter').addEventListener('input', debounce(updateTable, 300));

    // Sort headers
    document.querySelectorAll('.txn-table th[data-sort]').forEach(th => {
        th.addEventListener('click', () => {
            const col = th.dataset.sort;
            if (sortColumn === col) sortDirection = sortDirection === 'asc' ? 'desc' : 'asc';
            else { sortColumn = col; sortDirection = 'desc'; }
            updateTable();
        });
    });

    updateTable();
}

function updateTable() {
    const riskMin = parseInt(document.getElementById('risk-filter').value);
    const category = document.getElementById('category-filter').value;
    const fraudStatus = document.getElementById('fraud-filter').value;
    const search = document.getElementById('search-filter').value.toLowerCase();

    filteredTransactions = transactionData.transactions.filter(t => {
        if (t.risk_score < riskMin) return false;
        if (category !== 'all' && t.category !== category) return false;
        if (fraudStatus === 'fraud' && !t.is_fraud) return false;
        if (fraudStatus === 'normal' && t.is_fraud) return false;
        if (search) {
            const searchStr = `${t.id} ${t.category} ${t.city} ${t.merchant_id} ${t.account}`.toLowerCase();
            if (!searchStr.includes(search)) return false;
        }
        return true;
    });

    // Sort
    filteredTransactions.sort((a, b) => {
        let va = a[sortColumn], vb = b[sortColumn];
        if (typeof va === 'string') { va = va.toLowerCase(); vb = vb.toLowerCase(); }
        if (va < vb) return sortDirection === 'asc' ? -1 : 1;
        if (va > vb) return sortDirection === 'asc' ? 1 : -1;
        return 0;
    });

    currentPage = 1;
    renderTablePage();
}

function renderTablePage() {
    const start = (currentPage - 1) * PAGE_SIZE;
    const end = Math.min(start + PAGE_SIZE, filteredTransactions.length);
    const pageData = filteredTransactions.slice(start, end);

    const tbody = document.getElementById('txn-tbody');
    tbody.innerHTML = pageData.map(t => {
        const riskPct = t.risk_score;
        const riskColor = riskPct >= 50 ? '#ef4444' : riskPct >= 25 ? '#f59e0b' : '#10b981';
        return `
        <tr class="${t.is_fraud ? 'fraud-row' : ''} clickable-row" onclick="highlightTransaction('${t.id}')">
            <td>${t.id}</td>
            <td>${t.timestamp}</td>
            <td>$${t.amount.toFixed(2)}</td>
            <td style="font-family: Inter, sans-serif;">${t.category}</td>
            <td style="font-family: Inter, sans-serif;">${t.city}</td>
            <td>
                <div class="risk-bar">
                    <div class="risk-bar-track"><div class="risk-bar-fill" style="width:${riskPct}%; background:${riskColor};"></div></div>
                    <span style="color:${riskColor};">${riskPct}</span>
                </div>
            </td>
            <td>${t.velocity}/hr</td>
            <td>${t.geo_jump.toFixed(1)}</td>
            <td><span class="fraud-badge ${t.is_fraud ? 'fraud' : 'normal'}">${t.is_fraud ? 'FRAUD' : 'Normal'}</span></td>
            <td>${t.is_fraud ? `<button class="page-btn" onclick="event.stopPropagation(); traceAccount('${t.account_full}')">Trace</button>` : '—'}</td>
        </tr>
        `;
    }).join('');

    // Pagination
    const totalPages = Math.ceil(filteredTransactions.length / PAGE_SIZE);
    document.getElementById('pagination-info').textContent =
        `Showing ${start + 1}–${end} of ${filteredTransactions.length.toLocaleString()} transactions`;

    const pagBtns = document.getElementById('pagination-buttons');
    let btnsHtml = `<button class="page-btn" onclick="goPage(${currentPage - 1})" ${currentPage <= 1 ? 'disabled' : ''}>← Prev</button>`;

    const maxBtns = 5;
    let pageStart = Math.max(1, currentPage - 2);
    let pageEnd = Math.min(totalPages, pageStart + maxBtns - 1);
    if (pageEnd - pageStart < maxBtns - 1) pageStart = Math.max(1, pageEnd - maxBtns + 1);

    for (let i = pageStart; i <= pageEnd; i++) {
        btnsHtml += `<button class="page-btn ${i === currentPage ? 'active' : ''}" onclick="goPage(${i})">${i}</button>`;
    }

    btnsHtml += `<button class="page-btn" onclick="goPage(${currentPage + 1})" ${currentPage >= totalPages ? 'disabled' : ''}>Next →</button>`;
    pagBtns.innerHTML = btnsHtml;
}

function goPage(page) {
    const totalPages = Math.ceil(filteredTransactions.length / PAGE_SIZE);
    if (page < 1 || page > totalPages) return;
    currentPage = page;
    renderTablePage();
}

function highlightTransaction(txnId) {
    // Visual feedback
    const rows = document.querySelectorAll('.txn-table tbody tr');
    rows.forEach(r => r.style.outline = 'none');
    const target = Array.from(rows).find(r => r.cells[0]?.textContent === txnId);
    if (target) {
        target.style.outline = '2px solid rgba(99, 102, 241, 0.6)';
        target.style.outlineOffset = '-2px';
    }
}

function traceAccount(accountHash) {
    // Highlight the account in the network graph
    const acctShort = accountHash.substring(0, 8);

    // Scroll to the network graph
    document.getElementById('network-graph').scrollIntoView({ behavior: 'smooth', block: 'center' });

    // Highlight matching nodes
    d3.selectAll('.node-account circle')
        .transition()
        .duration(400)
        .attr('r', d => d.id === acctShort ? 18 : 8)
        .style('stroke-width', d => d.id === acctShort ? '3px' : '1.5px')
        .style('stroke', d => d.id === acctShort ? '#fff' : 'rgba(239,68,68,0.6)');

    // Reset after 3 seconds
    setTimeout(() => {
        d3.selectAll('.node-account circle')
            .transition()
            .duration(600)
            .attr('r', d => 6 + (d.fraud_count || 1) * 1.5)
            .style('stroke-width', '1.5px')
            .style('stroke', 'rgba(239,68,68,0.6)');
    }, 3000);
}

// ─── Network Graph (D3.js) ─────────────────────────────────────────────────────
function renderNetworkGraph() {
    const container = document.getElementById('network-graph');
    const width = container.clientWidth;
    const height = 500;

    // Clear existing
    container.innerHTML = '';

    const svg = d3.select('#network-graph')
        .append('svg')
        .attr('width', width)
        .attr('height', height);

    // Add zoom behavior
    const g = svg.append('g');
    svg.call(d3.zoom().scaleExtent([0.3, 4]).on('zoom', (event) => {
        g.attr('transform', event.transform);
    }));

    const nodes = networkData.nodes.map(d => ({ ...d }));
    const links = networkData.links.map(d => ({ ...d }));

    // Amount scale for link width
    const maxAmount = Math.max(...links.map(l => l.amount), 1);

    const simulation = d3.forceSimulation(nodes)
        .force('link', d3.forceLink(links).id(d => d.id).distance(80))
        .force('charge', d3.forceManyBody().strength(-120))
        .force('center', d3.forceCenter(width / 2, height / 2))
        .force('collision', d3.forceCollide().radius(20));

    // Links
    const link = g.append('g')
        .selectAll('line')
        .data(links)
        .join('line')
        .attr('class', 'link-line')
        .attr('stroke', d => {
            if (d.risk_score >= 50) return 'rgba(239, 68, 68, 0.5)';
            if (d.risk_score >= 25) return 'rgba(245, 158, 11, 0.4)';
            return 'rgba(99, 102, 241, 0.3)';
        })
        .attr('stroke-width', d => Math.max(1, (d.amount / maxAmount) * 5));

    // Node groups
    const node = g.append('g')
        .selectAll('g')
        .data(nodes)
        .join('g')
        .attr('class', d => d.type === 'account' ? 'node-account' : 'node-merchant')
        .call(d3.drag()
            .on('start', dragStart)
            .on('drag', dragging)
            .on('end', dragEnd));

    // Node circles
    node.append('circle')
        .attr('r', d => d.type === 'account' ? 6 + (d.fraud_count || 1) * 1.5 : 5)
        .attr('fill', d => d.type === 'account' ? 'rgba(239, 68, 68, 0.8)' : 'rgba(6, 182, 212, 0.7)')
        .attr('stroke', d => d.type === 'account' ? 'rgba(239, 68, 68, 0.6)' : 'rgba(6, 182, 212, 0.5)')
        .attr('stroke-width', 1.5)
        .style('cursor', 'pointer');

    // Node labels
    node.append('text')
        .attr('class', 'node-label')
        .attr('dx', 12)
        .attr('dy', 4)
        .text(d => d.type === 'account' ? d.id : d.label)
        .style('font-size', d => d.type === 'account' ? '10px' : '9px');

    // Tooltip interaction
    const tooltip = document.getElementById('tooltip');

    node.on('mouseover', (event, d) => {
        let html = '';
        if (d.type === 'account') {
            html = `<strong>Account: ${d.id}</strong><br>
                    Fraud Txns: ${d.fraud_count}<br>
                    Total Txns: ${d.total_txns}<br>
                    Max Risk: ${d.risk}`;
        } else {
            html = `<strong>Merchant: ${d.id}</strong><br>
                    Category: ${d.category || d.label}`;
        }
        tooltip.innerHTML = html;
        tooltip.style.display = 'block';
        tooltip.style.left = (event.pageX + 12) + 'px';
        tooltip.style.top = (event.pageY - 10) + 'px';
    })
    .on('mousemove', (event) => {
        tooltip.style.left = (event.pageX + 12) + 'px';
        tooltip.style.top = (event.pageY - 10) + 'px';
    })
    .on('mouseout', () => {
        tooltip.style.display = 'none';
    });

    // Simulation tick
    simulation.on('tick', () => {
        link
            .attr('x1', d => d.source.x)
            .attr('y1', d => d.source.y)
            .attr('x2', d => d.target.x)
            .attr('y2', d => d.target.y);

        node.attr('transform', d => `translate(${d.x},${d.y})`);
    });

    // Drag functions
    function dragStart(event, d) {
        if (!event.active) simulation.alphaTarget(0.3).restart();
        d.fx = d.x;
        d.fy = d.y;
    }
    function dragging(event, d) {
        d.fx = event.x;
        d.fy = event.y;
    }
    function dragEnd(event, d) {
        if (!event.active) simulation.alphaTarget(0);
        d.fx = null;
        d.fy = null;
    }
}

// ─── Confusion Matrix ──────────────────────────────────────────────────────────
function renderConfusionMatrix() {
    const cm = modelMetrics.confusion_matrix;
    const container = document.getElementById('confusion-matrix');

    container.innerHTML = `
        <div></div>
        <div class="confusion-label">Negative</div>
        <div class="confusion-label">Positive</div>

        <div class="confusion-label rotated">Negative</div>
        <div class="confusion-cell tn">
            <div class="value">${cm.tn.toLocaleString()}</div>
            <div class="label">True Neg</div>
        </div>
        <div class="confusion-cell fp">
            <div class="value">${cm.fp.toLocaleString()}</div>
            <div class="label">False Pos</div>
        </div>

        <div class="confusion-label rotated">Positive</div>
        <div class="confusion-cell fn">
            <div class="value">${cm.fn.toLocaleString()}</div>
            <div class="label">False Neg</div>
        </div>
        <div class="confusion-cell tp">
            <div class="value">${cm.tp.toLocaleString()}</div>
            <div class="label">True Pos</div>
        </div>
    `;

    // Score grid
    const scores = [
        { label: 'Accuracy', value: (modelMetrics.accuracy * 100).toFixed(1) + '%', color: '#6366f1' },
        { label: 'Precision', value: (modelMetrics.precision * 100).toFixed(1) + '%', color: '#8b5cf6' },
        { label: 'Recall', value: (modelMetrics.recall * 100).toFixed(1) + '%', color: '#06b6d4' },
        { label: 'F1 Score', value: (modelMetrics.f1_score * 100).toFixed(1) + '%', color: '#10b981' },
        { label: 'FPR', value: (modelMetrics.false_positive_rate * 100).toFixed(1) + '%', color: '#f59e0b' },
    ];

    document.getElementById('score-grid').innerHTML = scores.map(s => `
        <div class="score-item">
            <div class="score-value" style="color: ${s.color};">${s.value}</div>
            <div class="score-label">${s.label}</div>
        </div>
    `).join('');
}

// ─── Precision-Recall Curve ────────────────────────────────────────────────────
function renderPRChart() {
    const ctx = document.getElementById('pr-chart').getContext('2d');
    if (chartInstances['pr']) chartInstances['pr'].destroy();

    const prData = modelMetrics.pr_curve;

    chartInstances['pr'] = new Chart(ctx, {
        type: 'line',
        data: {
            labels: prData.map(p => p.threshold.toFixed(1)),
            datasets: [
                {
                    label: 'Precision',
                    data: prData.map(p => p.precision),
                    borderColor: 'rgba(139, 92, 246, 1)',
                    backgroundColor: 'rgba(139, 92, 246, 0.1)',
                    fill: true,
                    tension: 0.3,
                    pointRadius: 4,
                    pointHoverRadius: 7,
                    borderWidth: 2,
                },
                {
                    label: 'Recall',
                    data: prData.map(p => p.recall),
                    borderColor: 'rgba(6, 182, 212, 1)',
                    backgroundColor: 'rgba(6, 182, 212, 0.1)',
                    fill: true,
                    tension: 0.3,
                    pointRadius: 4,
                    pointHoverRadius: 7,
                    borderWidth: 2,
                }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { labels: { color: '#94a3b8', font: { family: 'Inter', size: 11 } } },
                tooltip: {
                    backgroundColor: 'rgba(15, 23, 42, 0.95)',
                    borderColor: 'rgba(99, 102, 241, 0.3)',
                    borderWidth: 1,
                    bodyFont: { family: 'JetBrains Mono', size: 11 },
                    padding: 10,
                    cornerRadius: 8,
                }
            },
            scales: {
                x: {
                    title: { display: true, text: 'Decision Threshold', color: '#94a3b8', font: { family: 'Inter', size: 12 } },
                    grid: { color: 'rgba(255,255,255,0.04)' },
                    ticks: { color: '#64748b', font: { family: 'JetBrains Mono', size: 10 } },
                },
                y: {
                    title: { display: true, text: 'Score', color: '#94a3b8', font: { family: 'Inter', size: 12 } },
                    grid: { color: 'rgba(255,255,255,0.04)' },
                    ticks: { color: '#64748b', font: { family: 'JetBrains Mono', size: 10 } },
                    min: 0,
                    max: 1,
                }
            },
            animation: { duration: 1000, easing: 'easeOutQuart' },
        }
    });
}

// ─── ROC Curve ─────────────────────────────────────────────────────────────────
function renderROCChart() {
    const ctx = document.getElementById('roc-chart').getContext('2d');
    if (chartInstances['roc']) chartInstances['roc'].destroy();

    const rocData = modelMetrics.roc_curve;

    chartInstances['roc'] = new Chart(ctx, {
        type: 'line',
        data: {
            datasets: [
                {
                    label: 'ROC Curve',
                    data: rocData.map(p => ({ x: p.fpr, y: p.tpr })),
                    borderColor: 'rgba(99, 102, 241, 1)',
                    backgroundColor: 'rgba(99, 102, 241, 0.15)',
                    fill: true,
                    tension: 0.3,
                    pointRadius: 3,
                    pointHoverRadius: 6,
                    borderWidth: 2,
                },
                {
                    label: 'Random (baseline)',
                    data: [{ x: 0, y: 0 }, { x: 1, y: 1 }],
                    borderColor: 'rgba(100, 116, 139, 0.4)',
                    borderDash: [6, 4],
                    borderWidth: 1,
                    pointRadius: 0,
                    fill: false,
                }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { labels: { color: '#94a3b8', font: { family: 'Inter', size: 11 } } },
                tooltip: {
                    backgroundColor: 'rgba(15, 23, 42, 0.95)',
                    borderColor: 'rgba(99, 102, 241, 0.3)',
                    borderWidth: 1,
                    bodyFont: { family: 'JetBrains Mono', size: 11 },
                    padding: 10,
                    cornerRadius: 8,
                    callbacks: {
                        label: function(context) {
                            if (context.datasetIndex === 0) {
                                const pt = rocData[context.dataIndex];
                                return `FPR: ${pt.fpr.toFixed(3)}, TPR: ${pt.tpr.toFixed(3)} (t=${pt.threshold.toFixed(2)})`;
                            }
                            return 'Random baseline';
                        }
                    }
                }
            },
            scales: {
                x: {
                    type: 'linear',
                    title: { display: true, text: 'False Positive Rate', color: '#94a3b8', font: { family: 'Inter', size: 12 } },
                    grid: { color: 'rgba(255,255,255,0.04)' },
                    ticks: { color: '#64748b', font: { family: 'JetBrains Mono', size: 10 } },
                    min: 0, max: 1,
                },
                y: {
                    title: { display: true, text: 'True Positive Rate', color: '#94a3b8', font: { family: 'Inter', size: 12 } },
                    grid: { color: 'rgba(255,255,255,0.04)' },
                    ticks: { color: '#64748b', font: { family: 'JetBrains Mono', size: 10 } },
                    min: 0, max: 1,
                }
            },
            animation: { duration: 1000, easing: 'easeOutQuart' },
        }
    });
}

// ─── Feature Importance ────────────────────────────────────────────────────────
function renderFeatureImportance() {
    const fi = modelMetrics.feature_importance;
    const absWeights = fi.weights.map(Math.abs);
    const maxWeight = Math.max(...absWeights, 0.001);

    const container = document.getElementById('feature-importance');
    const sorted = fi.features.map((f, i) => ({ name: f, weight: fi.weights[i], abs: absWeights[i] }))
        .sort((a, b) => b.abs - a.abs);

    container.innerHTML = sorted.map(f => {
        const pct = (f.abs / maxWeight * 100).toFixed(0);
        const color = f.weight > 0
            ? `linear-gradient(90deg, rgba(239,68,68,0.7), rgba(239,68,68,0.4))`
            : `linear-gradient(90deg, rgba(6,182,212,0.7), rgba(6,182,212,0.4))`;
        return `
            <div class="feature-bar-row">
                <div class="feature-name">${f.name}</div>
                <div class="feature-bar-track">
                    <div class="feature-bar-fill" style="width:${pct}%; background:${color};">
                        <span class="feature-bar-value">${f.weight.toFixed(3)}</span>
                    </div>
                </div>
            </div>
        `;
    }).join('');
}

// ─── Utilities ─────────────────────────────────────────────────────────────────
function debounce(func, wait) {
    let timeout;
    return function(...args) {
        clearTimeout(timeout);
        timeout = setTimeout(() => func.apply(this, args), wait);
    };
}

// ─── Boot ──────────────────────────────────────────────────────────────────────
loadData();
