const API_URL = 'http://localhost:8000';
let currentToken = localStorage.getItem('token');
let leadsData = [];
let analyticsStats = null;
let chartInstance = null;
let trendChartInstance = null;
const stages = ["New", "Contacted", "Qualified", "Proposal", "Negotiation", "Won", "Lost"];

// DOM Elements
const authContainer = document.getElementById('auth-container');
const appContainer = document.getElementById('app-container');
const loginForm = document.getElementById('login-form');
const logoutBtn = document.getElementById('logout-btn');
const navItems = document.querySelectorAll('.nav-item');
const viewSections = document.querySelectorAll('.view-section');
const pageTitle = document.getElementById('page-title');

let activeLeadId = null;

// Initialize
function init() {
    if (currentToken) {
        showApp();
        fetchData();
    } else {
        showAuth();
    }
}

function showAuth() {
    authContainer.style.display = 'flex';
    appContainer.style.display = 'none';
}

function showApp() {
    authContainer.style.display = 'none';
    appContainer.style.display = 'flex';
    document.getElementById('user-name').innerText = localStorage.getItem('user_name') || 'User';
    document.getElementById('user-role').innerText = localStorage.getItem('user_role') || 'Role';
    document.getElementById('user-initials').innerText = (localStorage.getItem('user_name') || 'U')[0].toUpperCase();
}

// Authentication
loginForm.addEventListener('submit', async (e) => {
    e.preventDefault();
    const formData = new URLSearchParams();
    formData.append('username', document.getElementById('login-email').value);
    formData.append('password', document.getElementById('login-password').value);
    
    try {
        const response = await fetch(`${API_URL}/token`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
            body: formData
        });
        if (!response.ok) throw new Error('Invalid credentials');
        const data = await response.json();
        currentToken = data.access_token;
        localStorage.setItem('token', currentToken);
        localStorage.setItem('user_role', data.role);
        localStorage.setItem('user_name', data.full_name);
        document.getElementById('login-error').style.display = 'none';
        showApp();
        fetchData();
    } catch (err) {
        document.getElementById('login-error').innerText = err.message;
        document.getElementById('login-error').style.display = 'block';
    }
});

logoutBtn.addEventListener('click', () => {
    localStorage.clear();
    currentToken = null;
    showAuth();
});

// Navigation
navItems.forEach(item => {
    item.addEventListener('click', () => {
        navItems.forEach(n => n.classList.remove('active'));
        item.classList.add('active');
        const targetId = item.getAttribute('data-target');
        viewSections.forEach(v => v.classList.remove('active'));
        document.getElementById(targetId).classList.add('active');
        pageTitle.innerText = item.innerText.trim();
        if(targetId === 'kanban-view') renderKanban();
        if(targetId === 'analytics-view') renderCharts();
    });
});

// Fetch Core Data
async function fetchData() {
    try {
        const resStats = await fetch(`${API_URL}/analytics/`, { headers: { 'Authorization': `Bearer ${currentToken}` } });
        const stats = await resStats.json();
        analyticsStats = stats;
        
        document.getElementById('stat-total-leads').innerText = stats.total_leads;
        document.getElementById('stat-active-deals').innerText = stats.total_leads - (stats.stages.Lost || 0) - (stats.stages.Won || 0);
        document.getElementById('stat-conv-rate').innerText = `${stats.conversion_rate}%`;

        const resLeads = await fetch(`${API_URL}/leads/`, { headers: { 'Authorization': `Bearer ${currentToken}` } });
        leadsData = await resLeads.json();
        
        applyFilters();
        renderKanban(); 
        
        // Populate dashboard activities
        const activityFeed = document.getElementById('activity-feed');
        activityFeed.innerHTML = leadsData.slice(-5).map(l => `<li style="margin-bottom:8px;">✅ Created lead <strong>${l.name}</strong></li>`).join('');
    } catch (err) {
        if(err.message.includes('401')) logoutBtn.click();
    }
}

// Helpers
function getStatusClass(status) {
    if(status === 'New') return 'status-new';
    if(status === 'Won') return 'status-won';
    if(status === 'Lost') return 'status-lost';
    return '';
}

function getHeatmapColor(score) {
    if(score >= 30) return '#10b981'; // Green / Hot
    if(score >= 15) return '#f59e0b'; // Yellow / Warm
    return '#64748b'; // Gray / Cold
}

// Leads Filters
['filter-search', 'filter-status', 'filter-industry'].forEach(id => {
    document.getElementById(id).addEventListener('input', applyFilters);
});

function applyFilters() {
    const s = document.getElementById('filter-search').value.toLowerCase();
    const st = document.getElementById('filter-status').value;
    const ind = document.getElementById('filter-industry').value;
    
    const filtered = leadsData.filter(l => {
        const matchS = l.name.toLowerCase().includes(s) || l.company.toLowerCase().includes(s);
        const matchSt = st ? l.status === st : true;
        const matchInd = ind ? l.industry === ind : true;
        return matchS && matchSt && matchInd;
    });
    renderLeadsTable(filtered);
}

function renderLeadsTable(data) {
    const tbody = document.getElementById('leads-table-body');
    tbody.innerHTML = '';
    data.forEach(lead => {
        const tr = document.createElement('tr');
        tr.innerHTML = `
            <td><div style="font-weight: 500">${lead.name}</div></td>
            <td>${lead.company}</td>
            <td style="color: ${getHeatmapColor(lead.lead_score)}; font-weight: bold;">${lead.lead_score.toFixed(1)}</td>
            <td><span class="status-badge ${getStatusClass(lead.status)}">${lead.status}</span></td>
            <td>
                <div style="display:flex; gap: 8px;">
                    <a href="tel:${lead.phone || ''}" class="btn btn-secondary" style="padding:4px 8px;font-size:14px;"><ion-icon name="call-outline"></ion-icon></a>
                    <a href="mailto:${lead.email}" class="btn btn-secondary" style="padding:4px 8px;font-size:14px;"><ion-icon name="mail-outline"></ion-icon></a>
                    <button class="btn" style="padding:4px 8px; font-size:12px;" onclick="viewLead(${lead.id})">Details</button>
                </div>
            </td>
        `;
        tbody.appendChild(tr);
    });
}

function renderKanban() {
    const board = document.getElementById('kanban-board');
    board.innerHTML = '';
    stages.forEach(stage => {
        const col = document.createElement('div');
        col.className = 'kanban-column glass';
        const stageLeads = leadsData.filter(l => l.status === stage);
        col.innerHTML = `<div class="column-header"><span>${stage}</span> <span style="font-size:12px; color:var(--text-secondary)">${stageLeads.length}</span></div>`;
        const list = document.createElement('div');
        list.className = 'kanban-list';
        list.style.minHeight = '100px';
        list.dataset.stage = stage;
        stageLeads.forEach(lead => {
            const card = document.createElement('div');
            card.className = 'kanban-card glass';
            card.dataset.id = lead.id;
            card.innerHTML = `
                <div class="card-title">${lead.name} <span style="float:right; width:8px;height:8px;border-radius:50%;background:${getHeatmapColor(lead.lead_score)}"></span></div>
                <div class="card-subtitle">${lead.company}</div>
            `;
            card.onclick = () => viewLead(lead.id);
            list.appendChild(card);
        });
        col.appendChild(list);
        board.appendChild(col);
        new Sortable(list, {
            group: 'shared', animation: 150,
            onEnd: async function(evt) {
                const leadId = evt.item.dataset.id;
                const newStage = evt.to.dataset.stage;
                if(newStage) {
                    try {
                        await fetch(`${API_URL}/leads/${leadId}`, {
                            method: 'PUT',
                            headers: { 'Content-Type': 'application/json', 'Authorization': `Bearer ${currentToken}` },
                            body: JSON.stringify({ status: newStage })
                        });
                        fetchData();
                    } catch(e) {}
                }
            }
        });
    });
}

// Charting
function renderCharts() {
    const funnel = document.getElementById('funnel-chart');
    funnel.innerHTML = '';
    let total = leadsData.length;
    stages.forEach(stage => {
        const count = leadsData.filter(l => l.status === stage).length;
        const div = document.createElement('div');
        div.style.marginBottom = '12px';
        div.innerHTML = `
            <div style="display:flex; justify-content:space-between; margin-bottom:4px">
                <span>${stage}</span><span>${count}</span>
            </div>
            <div style="height:8px; background:rgba(255,255,255,0.1); border-radius:4px; overflow:hidden">
                <div style="height:100%; width:${(count/(total||1))*100}%; background:var(--accent-color); border-radius:4px;"></div>
            </div>
        `;
        funnel.appendChild(div);
    });

    const wonCount = leadsData.filter(l=>l.status==='Won').length;
    const lostCount = leadsData.filter(l=>l.status==='Lost').length;
    
    if(chartInstance) chartInstance.destroy();
    
    const ctx = document.getElementById('winLossChart').getContext('2d');
    chartInstance = new Chart(ctx, {
        type: 'doughnut',
        data: {
            labels: ['Won', 'Lost'],
            datasets: [{
                data: [wonCount, lostCount],
                backgroundColor: ['#10b981', '#ef4444'],
                borderColor: 'transparent'
            }]
        },
        options: { cutout: '70%', plugins: { legend: { labels: { color: '#fff'} } } }
    });
    
    if (trendChartInstance) trendChartInstance.destroy();
    
    const trendCtx = document.getElementById('trendChart');
    if (trendCtx && analyticsStats && analyticsStats.trend) {
        const trendData = analyticsStats.trend;
        trendChartInstance = new Chart(trendCtx.getContext('2d'), {
            type: 'line',
            data: {
                labels: trendData.map(t => t.date),
                datasets: [{
                    label: 'New Leads',
                    data: trendData.map(t => t.count),
                    borderColor: '#3b82f6',
                    backgroundColor: 'rgba(59, 130, 246, 0.2)',
                    fill: true,
                    tension: 0.4
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                scales: {
                    x: { ticks: { color: '#bbb' }, grid: { color: 'rgba(255,255,255,0.1)' } },
                    y: { ticks: { color: '#bbb', stepSize: 1 }, grid: { color: 'rgba(255,255,255,0.1)' } }
                },
                plugins: { legend: { labels: { color: '#fff'} } }
            }
        });
    }
}

// Lead Details Actions
window.viewLead = async function(id) {
    activeLeadId = id;
    const lead = leadsData.find(l => l.id === id);
    if(!lead) return;
    
    document.getElementById('det-name').innerText = lead.name;
    document.getElementById('det-company').innerText = lead.company;
    document.getElementById('det-status').innerText = lead.status;
    document.getElementById('det-status').className = `status-badge ${getStatusClass(lead.status)}`;
    document.getElementById('det-email').innerText = lead.email;
    document.getElementById('det-phone').innerText = lead.phone || 'N/A';
    document.getElementById('det-industry').innerText = lead.industry;
    document.getElementById('det-source').innerText = lead.source;
    document.getElementById('det-score').innerText = lead.lead_score;
    
    document.getElementById('det-mail-btn').href = `mailto:${lead.email}`;
    document.getElementById('det-call-btn').href = `tel:${lead.phone || ''}`;
    
    const timeUl = document.getElementById('det-timeline');
    timeUl.innerHTML = '';
    
    // Add interactions
    lead.interactions.forEach(int => {
        timeUl.innerHTML += `<li style="padding:8px 0;">
            <div style="font-size:12px;color:var(--text-secondary)">${new Date(int.created_at).toLocaleString()}</div>
            <strong>${int.type}</strong>: ${int.notes || ''}
        </li>`;
    });
    
    // Add stage history
    lead.stage_histories.forEach(hist => {
        timeUl.innerHTML += `<li style="padding:8px 0; color:var(--text-secondary);">
            <div style="font-size:12px;">${new Date(hist.entered_at).toLocaleString()}</div>
            <em>Moved to <strong>${hist.status}</strong></em>
        </li>`;
    });
    
    document.getElementById('meeting-links').innerHTML = '';
    document.getElementById('lead-details-modal').classList.add('active');
};

document.getElementById('schedule-meeting-btn').addEventListener('click', () => {
    // Dummy calendar API simulation
    document.getElementById('meeting-links').innerHTML = `
        <a href="https://meet.google.com/new" target="_blank" style="color:var(--accent-color)">Google Meet Link</a> <br>
        <span style="color:var(--success)">Event scheduled internally! Reminder added.</span>
    `;
    
    // Log meeting interaction
    if(activeLeadId) {
        fetch(`${API_URL}/leads/${activeLeadId}/interactions/`, {
            method: 'POST',
            headers: {'Content-Type':'application/json', 'Authorization': `Bearer ${currentToken}`},
            body: JSON.stringify({ type: "Meeting", notes: "Scheduled a meeting." })
        }).then(fetchData);
    }
});

document.getElementById('add-interaction-form').addEventListener('submit', async(e)=>{
    e.preventDefault();
    const note = document.getElementById('int-note').value;
    if(!note) return;
    try {
        await fetch(`${API_URL}/leads/${activeLeadId}/interactions/`, {
            method: 'POST',
            headers: {'Content-Type':'application/json', 'Authorization': `Bearer ${currentToken}`},
            body: JSON.stringify({ type: "Note", notes: note })
        });
        document.getElementById('int-note').value = '';
        fetchData();
        // Timeout to allow fetch to complete and refresh local data before viewLead re-render
        setTimeout(() => viewLead(activeLeadId), 500);
    } catch(err){}
});

// Modals Toggle
['new-lead', 'import', 'details'].forEach(m => {
    const btn = document.getElementById(`${m}-btn`);
    const closeBtn = document.getElementById(`close-${m}-modal`);
    const modal = document.getElementById(`${m !== 'details' ? m+'-modal' : 'lead-details-modal'}`);
    
    if(btn) btn.addEventListener('click', () => modal.classList.add('active'));
    if(closeBtn) closeBtn.addEventListener('click', () => modal.classList.remove('active'));
});

// Create Lead Form
document.getElementById('new-lead-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    const data = {
        name: document.getElementById('nl-name').value, company: document.getElementById('nl-company').value,
        email: document.getElementById('nl-email').value, phone: document.getElementById('nl-phone').value,
        source: document.getElementById('nl-source').value, industry: document.getElementById('nl-industry').value || "Unknown",
        status: "New"
    };
    try {
        await fetch(`${API_URL}/leads/`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json', 'Authorization': `Bearer ${currentToken}` },
            body: JSON.stringify(data)
        });
        document.getElementById('close-lead-modal').click();
        e.target.reset();
        fetchData();
    } catch(err) {}
});

init();
