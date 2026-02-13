// LeanOps Pixel Office - Main Application
// =======================================

// ===================
// AGENT DEFINITIONS
// ===================
const AGENTS = {
  don: {
    name: 'Don',
    emoji: '👔',
    role: 'CEO',
    tier: 'Human (Executive)',
    department: 'Executive',
    color: '#f39c12',
    isHuman: true,
    responsibilities: ['Final approval on large changes', 'Strategic direction', 'Resource allocation']
  },
  john: {
    name: 'John',
    emoji: '🫡',
    role: 'VP',
    tier: 'Executive (Claude 4.6)',
    department: 'Operations',
    color: '#3498db',
    isHuman: false,
    defaultProvider: 'openclaw_default',
    defaultModel: 'anthropic/claude-opus-4-6',
    defaultTokenCap: 550,
    responsibilities: ['Review team proposals', 'Approve small/medium changes', 'Escalate large changes to CEO']
  },
  bobby: {
    name: 'Bobby',
    emoji: '📊',
    role: 'Analyst',
    tier: 'Tier A (Ollama)',
    department: 'Analysis',
    color: '#e74c3c',
    isHuman: false,
    defaultProvider: 'ollama',
    defaultModel: 'llama3.2:latest',
    defaultTokenCap: 650,
    responsibilities: ['Data analysis', 'Create Decision Packets', 'Research and proposals']
  },
  maria: {
    name: 'Maria',
    emoji: '📝',
    role: 'Bookkeeper',
    tier: 'Tier A (Ollama)',
    department: 'Documentation',
    color: '#2ecc71',
    isHuman: false,
    defaultProvider: 'ollama',
    defaultModel: 'llama3.2:latest',
    defaultTokenCap: 350,
    responsibilities: ['Write Obsidian notes', 'Document decisions', 'Knowledge management']
  },
  tim: {
    name: 'Tim',
    emoji: '⚙️',
    role: 'Tech Lead',
    tier: 'Implementation (Codex)',
    department: 'Engineering',
    color: '#9b59b6',
    isHuman: false,
    defaultProvider: 'openrouter',
    defaultModel: 'openai/codex-5.2',
    defaultTokenCap: 450,
    responsibilities: ['Code implementation', 'Technical architecture', 'Bug fixes']
  }
};

const BOTTOM_TIER_AGENTS = ['bobby', 'maria', 'tim'];
const MEETING_HOURS = [8, 12, 16, 20];
const MEETING_DURATION_MS = 15 * 60 * 1000;

// ===================
// STATE
// ===================
const STATE = {
  configs: {},
  pendingApprovals: [],
  approvalHistory: [],
  activityLog: [],
  meetingMinutes: [],
  currentMeeting: null,
  meetingsToday: 0,
  changesToday: 0
};

const STORAGE_KEYS = {
  configs: 'leanops_pixel_configs',
  approvals: 'leanops_pixel_approvals',
  activity: 'leanops_pixel_activity',
  meetings: 'leanops_pixel_meetings'
};

// ===================
// PIXEL OFFICE INSTANCE
// ===================
let pixelOffice;

// ===================
// INITIALIZATION
// ===================
document.addEventListener('DOMContentLoaded', () => {
  loadState();
  initPixelOffice();
  initTabs();
  initEventListeners();
  refreshUI();
  startClock();
  startSimulation();
});

function loadState() {
  try {
    STATE.configs = JSON.parse(localStorage.getItem(STORAGE_KEYS.configs) || '{}');
    const allApprovals = JSON.parse(localStorage.getItem(STORAGE_KEYS.approvals) || '[]');
    STATE.approvalHistory = allApprovals.filter(a => a.resolved);
    STATE.pendingApprovals = allApprovals.filter(a => !a.resolved);
    STATE.activityLog = JSON.parse(localStorage.getItem(STORAGE_KEYS.activity) || '[]');
    STATE.meetingMinutes = JSON.parse(localStorage.getItem(STORAGE_KEYS.meetings) || '[]');
  } catch (e) {
    console.error('Failed to load state:', e);
  }
}

function saveState() {
  try {
    localStorage.setItem(STORAGE_KEYS.configs, JSON.stringify(STATE.configs));
    localStorage.setItem(STORAGE_KEYS.approvals, JSON.stringify([...STATE.pendingApprovals, ...STATE.approvalHistory].slice(0, 100)));
    localStorage.setItem(STORAGE_KEYS.activity, JSON.stringify(STATE.activityLog.slice(0, 100)));
    localStorage.setItem(STORAGE_KEYS.meetings, JSON.stringify(STATE.meetingMinutes.slice(0, 50)));
  } catch (e) {
    console.error('Failed to save state:', e);
  }
}

// ===================
// PIXEL OFFICE INIT
// ===================
function initPixelOffice() {
  pixelOffice = new PixelOffice('officeCanvas');
  pixelOffice.initAgents(AGENTS);
  
  // Set initial statuses
  for (const [id, agent] of Object.entries(AGENTS)) {
    if (agent.isHuman) {
      pixelOffice.setAgentStatus(id, 'human');
    } else if (STATE.configs[id]?.configured) {
      pixelOffice.setAgentStatus(id, 'online');
    } else {
      pixelOffice.setAgentStatus(id, 'offline');
    }
  }
  
  // Event handlers
  pixelOffice.onAgentClick = (id, agent) => {
    if (!AGENTS[id].isHuman) {
      openConfigModal(id);
    }
  };
  
  pixelOffice.start();
}

// ===================
// TABS
// ===================
function initTabs() {
  document.querySelectorAll('.tab-btn').forEach(btn => {
    btn.addEventListener('click', () => {
      const tabId = btn.dataset.tab;
      document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
      btn.classList.add('active');
      document.querySelectorAll('.tab-content').forEach(c => c.classList.remove('active'));
      document.getElementById(`tab-${tabId}`).classList.add('active');
    });
  });
}

// ===================
// EVENT LISTENERS
// ===================
function initEventListeners() {
  // Config modal
  document.getElementById('closeModal').addEventListener('click', closeConfigModal);
  document.getElementById('configModal').addEventListener('click', (e) => {
    if (e.target.id === 'configModal') closeConfigModal();
  });
  document.getElementById('provider').addEventListener('change', handleProviderChange);
  document.getElementById('configForm').addEventListener('submit', handleConfigSubmit);
  document.getElementById('toggleKey').addEventListener('click', () => {
    const input = document.getElementById('apiKey');
    input.type = input.type === 'password' ? 'text' : 'password';
  });
  
  // Control buttons
  document.getElementById('triggerMeetingBtn').addEventListener('click', () => {
    if (!STATE.currentMeeting) {
      startMeeting();
    } else {
      endMeeting();
    }
  });
  
  document.getElementById('randomMoveBtn').addEventListener('click', () => {
    const nonHuman = Object.keys(AGENTS).filter(id => !AGENTS[id].isHuman);
    const randomAgent = nonHuman[Math.floor(Math.random() * nonHuman.length)];
    const locations = ['break_coffee', 'break_couch', 'meeting_seat_1', 'vp_visitor'];
    const randomLoc = locations[Math.floor(Math.random() * locations.length)];
    
    pixelOffice.moveAgent(randomAgent, randomLoc, () => {
      pixelOffice.showAgentBubble(randomAgent, getRandomBubble(), 3000);
      setTimeout(() => pixelOffice.moveAgent(randomAgent, 'desk'), 5000);
    });
    
    logActivity('movement', `${AGENTS[randomAgent].name} is moving around`, [randomAgent]);
  });
  
  // Export/Import
  document.getElementById('exportBtn').addEventListener('click', exportConfig);
  document.getElementById('importBtn').addEventListener('click', () => document.getElementById('importFile').click());
  document.getElementById('importFile').addEventListener('change', importConfig);
  
  // Keyboard
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') closeConfigModal();
  });
}

function getRandomBubble() {
  const bubbles = ['☕', '🤔', '💡', '📝', '👍', '🎯', '✨', '🔥'];
  return bubbles[Math.floor(Math.random() * bubbles.length)];
}

// ===================
// CLOCK & SIMULATION
// ===================
function startClock() {
  updateClock();
  setInterval(updateClock, 1000);
}

function updateClock() {
  const now = new Date();
  document.getElementById('officeClock').textContent = now.toLocaleTimeString();
  
  const nextHour = MEETING_HOURS.find(h => h > now.getHours()) || MEETING_HOURS[0];
  document.getElementById('nextMeeting').textContent = `Next meeting: ${nextHour}:00`;
}

function startSimulation() {
  // Check for meetings
  setInterval(checkForMeeting, 60000);
  
  // Random movements
  setInterval(() => {
    if (!STATE.currentMeeting && Math.random() < 0.3) {
      simulateRandomMovement();
    }
  }, 120000);
  
  // Random proposals
  setInterval(() => {
    if (!STATE.currentMeeting && Math.random() < 0.2) {
      generateRandomProposal();
    }
  }, 300000);
}

function checkForMeeting() {
  const now = new Date();
  const hour = now.getHours();
  const minute = now.getMinutes();
  
  if (MEETING_HOURS.includes(hour) && minute < 15 && !STATE.currentMeeting) {
    startMeeting();
  } else if (STATE.currentMeeting && Date.now() - STATE.currentMeeting.startTime > MEETING_DURATION_MS) {
    endMeeting();
  }
}

// ===================
// MEETINGS
// ===================
function startMeeting() {
  const topics = [
    'Feature improvements discussion',
    'UI/UX enhancements review',
    'Performance optimization',
    'Documentation updates',
    'Bug fixes prioritization'
  ];
  
  STATE.currentMeeting = {
    id: Date.now(),
    startTime: Date.now(),
    topic: topics[Math.floor(Math.random() * topics.length)],
    attendees: [...BOTTOM_TIER_AGENTS]
  };
  
  // Move agents to meeting room
  const seats = ['meeting_seat_1', 'meeting_seat_2', 'meeting_seat_3'];
  BOTTOM_TIER_AGENTS.forEach((id, i) => {
    pixelOffice.moveAgent(id, seats[i], () => {
      pixelOffice.showAgentBubble(id, '📋', 2000);
    });
  });
  
  logActivity('meeting', `Team meeting started: "${STATE.currentMeeting.topic}"`, BOTTOM_TIER_AGENTS);
  STATE.meetingsToday++;
  showToast('📅 Meeting started!', 'info');
  refreshUI();
}

function endMeeting() {
  if (!STATE.currentMeeting) return;
  
  // Generate proposals
  const numProposals = Math.floor(Math.random() * 2) + 1;
  const proposals = generateProposals(numProposals);
  
  // Save meeting minutes
  STATE.meetingMinutes.unshift({
    id: STATE.currentMeeting.id,
    date: new Date().toISOString(),
    topic: STATE.currentMeeting.topic,
    attendees: STATE.currentMeeting.attendees,
    proposals: proposals.map(p => ({ title: p.title, size: p.size }))
  });
  
  // Process proposals
  proposals.forEach(p => {
    if (p.size === 'small') {
      p.status = 'auto-approved';
      p.resolved = true;
      p.resolvedAt = new Date().toISOString();
      STATE.approvalHistory.unshift(p);
      logActivity('approval', `Auto-approved: "${p.title}"`, [p.author]);
      STATE.changesToday++;
    } else {
      STATE.pendingApprovals.unshift(p);
      logActivity('proposal', `New proposal: "${p.title}" (${p.size})`, [p.author]);
    }
  });
  
  // Return agents to desks
  BOTTOM_TIER_AGENTS.forEach(id => {
    pixelOffice.moveAgent(id, 'desk', () => {
      pixelOffice.showAgentBubble(id, '✅', 2000);
    });
  });
  
  STATE.currentMeeting = null;
  saveState();
  showToast('📅 Meeting ended!', 'success');
  refreshUI();
}

function generateProposals(count) {
  const templates = [
    { title: 'Add hover animations', size: 'small' },
    { title: 'Fix alignment bugs', size: 'small' },
    { title: 'Implement dark mode', size: 'medium' },
    { title: 'Add notification system', size: 'medium' },
    { title: 'Major architecture refactor', size: 'large' },
    { title: 'Add multi-office support', size: 'large' }
  ];
  
  const shuffled = templates.sort(() => Math.random() - 0.5);
  const proposals = [];
  
  for (let i = 0; i < count && i < shuffled.length; i++) {
    const t = shuffled[i];
    const author = BOTTOM_TIER_AGENTS[Math.floor(Math.random() * BOTTOM_TIER_AGENTS.length)];
    proposals.push({
      id: Date.now() + i,
      title: t.title,
      size: t.size,
      author,
      authorName: AGENTS[author].name,
      createdAt: new Date().toISOString(),
      status: 'pending',
      resolved: false
    });
  }
  
  return proposals;
}

function generateRandomProposal() {
  const proposals = generateProposals(1);
  if (proposals.length === 0) return;
  
  const p = proposals[0];
  const agent = pixelOffice.agents[p.author];
  
  // Move agent to VP office to submit
  pixelOffice.moveAgent(p.author, 'vp_visitor', () => {
    pixelOffice.showAgentBubble(p.author, '📋 Proposal!', 3000);
    
    setTimeout(() => {
      if (p.size === 'small') {
        p.status = 'auto-approved';
        p.resolved = true;
        p.resolvedAt = new Date().toISOString();
        STATE.approvalHistory.unshift(p);
        logActivity('approval', `Auto-approved: "${p.title}"`, [p.author]);
        STATE.changesToday++;
      } else {
        STATE.pendingApprovals.unshift(p);
        logActivity('proposal', `${AGENTS[p.author].name} proposed: "${p.title}"`, [p.author]);
      }
      
      pixelOffice.moveAgent(p.author, 'desk');
      saveState();
      refreshUI();
    }, 2000);
  });
}

function simulateRandomMovement() {
  const nonHuman = Object.keys(AGENTS).filter(id => !AGENTS[id].isHuman);
  const agent = nonHuman[Math.floor(Math.random() * nonHuman.length)];
  
  pixelOffice.moveAgent(agent, 'break_coffee', () => {
    pixelOffice.showAgentBubble(agent, '☕', 3000);
    logActivity('movement', `${AGENTS[agent].name} grabbed coffee`, [agent]);
    
    setTimeout(() => pixelOffice.moveAgent(agent, 'desk'), 5000);
  });
}

// ===================
// APPROVALS
// ===================
function handleApproval(id, approved) {
  const idx = STATE.pendingApprovals.findIndex(p => p.id === id);
  if (idx === -1) return;
  
  const proposal = STATE.pendingApprovals[idx];
  
  // Move VP to review
  pixelOffice.moveAgent('john', 'vp_visitor', () => {
    pixelOffice.showAgentBubble('john', approved ? '✅' : '❌', 2000);
    
    setTimeout(() => {
      if (proposal.size === 'large' && !proposal.johnApproved) {
        if (!approved) {
          proposal.status = 'rejected';
          proposal.resolved = true;
          proposal.resolvedAt = new Date().toISOString();
          proposal.approver = 'John (VP)';
          STATE.pendingApprovals.splice(idx, 1);
          STATE.approvalHistory.unshift(proposal);
          logActivity('rejection', `John rejected: "${proposal.title}"`, ['john']);
          showToast('❌ Rejected by VP', 'error');
        } else {
          proposal.johnApproved = true;
          proposal.status = 'pending-ceo';
          logActivity('escalation', `"${proposal.title}" escalated to CEO`, ['john', 'don']);
          showToast('📤 Escalated to CEO', 'info');
        }
      } else {
        proposal.status = approved ? 'approved' : 'rejected';
        proposal.resolved = true;
        proposal.resolvedAt = new Date().toISOString();
        proposal.approver = proposal.size === 'large' ? 'Don (CEO)' : 'John (VP)';
        STATE.pendingApprovals.splice(idx, 1);
        STATE.approvalHistory.unshift(proposal);
        
        if (approved) {
          STATE.changesToday++;
          logActivity('approval', `${proposal.approver} approved: "${proposal.title}"`, [proposal.size === 'large' ? 'don' : 'john']);
          showToast('✅ Approved!', 'success');
        } else {
          logActivity('rejection', `${proposal.approver} rejected: "${proposal.title}"`, [proposal.size === 'large' ? 'don' : 'john']);
          showToast('❌ Rejected', 'error');
        }
      }
      
      pixelOffice.moveAgent('john', 'desk');
      saveState();
      refreshUI();
    }, 1000);
  });
}

// ===================
// CONFIG MODAL
// ===================
let currentConfigAgent = null;

const MODEL_SUGGESTIONS = {
  ollama: ['llama3.2:latest', 'mistral:latest', 'qwen2.5:latest'],
  openrouter: ['openai/codex-5.2', 'openai/gpt-4o-mini', 'anthropic/claude-3-haiku'],
  openclaw_default: ['default', 'anthropic/claude-opus-4-6']
};

function openConfigModal(agentId) {
  currentConfigAgent = agentId;
  const agent = AGENTS[agentId];
  const config = STATE.configs[agentId] || {};
  
  document.getElementById('modalTitle').textContent = `${agent.emoji} Configure ${agent.name}`;
  document.getElementById('agentInfo').innerHTML = `
    <strong>${agent.role}</strong> - ${agent.tier}<br>
    <small>${agent.responsibilities.join(', ')}</small>
  `;
  
  document.getElementById('provider').value = config.provider || agent.defaultProvider;
  document.getElementById('model').value = config.model || agent.defaultModel;
  document.getElementById('apiKey').value = config.apiKey || '';
  document.getElementById('tokenCap').value = config.tokenCap || agent.defaultTokenCap;
  
  handleProviderChange();
  document.getElementById('configModal').classList.add('active');
}

function closeConfigModal() {
  document.getElementById('configModal').classList.remove('active');
  currentConfigAgent = null;
}

function handleProviderChange() {
  const provider = document.getElementById('provider').value;
  const suggestions = MODEL_SUGGESTIONS[provider] || [];
  
  document.getElementById('modelSuggestions').innerHTML = suggestions.map(m =>
    `<span class="model-suggestion" onclick="document.getElementById('model').value='${m}'">${m}</span>`
  ).join('');
  
  document.getElementById('apiKeyGroup').style.display = provider === 'openclaw_default' ? 'none' : 'block';
}

function handleConfigSubmit(e) {
  e.preventDefault();
  if (!currentConfigAgent) return;
  
  STATE.configs[currentConfigAgent] = {
    provider: document.getElementById('provider').value,
    model: document.getElementById('model').value,
    apiKey: document.getElementById('apiKey').value,
    tokenCap: parseInt(document.getElementById('tokenCap').value) || AGENTS[currentConfigAgent].defaultTokenCap,
    configured: true,
    lastUpdated: new Date().toISOString()
  };
  
  pixelOffice.setAgentStatus(currentConfigAgent, 'online');
  pixelOffice.showAgentBubble(currentConfigAgent, '🟢 Online!', 3000);
  
  saveState();
  logActivity('config', `${AGENTS[currentConfigAgent].name} is now online`, [currentConfigAgent]);
  showToast(`${AGENTS[currentConfigAgent].name} is online!`, 'success');
  closeConfigModal();
  refreshUI();
}

// ===================
// ACTIVITY LOG
// ===================
function logActivity(type, message, agents = []) {
  STATE.activityLog.unshift({
    id: Date.now(),
    type,
    message,
    agents,
    timestamp: new Date().toISOString()
  });
  STATE.activityLog = STATE.activityLog.slice(0, 100);
  saveState();
  
  if (document.getElementById('tab-activity').classList.contains('active')) {
    refreshActivityTab();
  }
}

// ===================
// UI REFRESH
// ===================
function refreshUI() {
  refreshTeamTab();
  refreshActivityTab();
  refreshApprovalsTab();
  refreshMeetingsTab();
  updateStats();
}

function refreshTeamTab() {
  const list = document.getElementById('employeeList');
  list.innerHTML = Object.entries(AGENTS).map(([id, agent]) => {
    const status = agent.isHuman ? 'human' : (STATE.configs[id]?.configured ? 'online' : 'offline');
    return `
      <div class="employee-item" onclick="${agent.isHuman ? '' : `openConfigModal('${id}')`}">
        <div class="employee-avatar">${agent.emoji}</div>
        <div class="employee-info">
          <div class="employee-name">${agent.name}</div>
          <div class="employee-role">${agent.role}</div>
        </div>
        <div class="employee-status ${status}"></div>
      </div>
    `;
  }).join('');
}

function refreshActivityTab() {
  const feed = document.getElementById('activityFeed');
  if (STATE.activityLog.length === 0) {
    feed.innerHTML = '<p class="muted">No activity yet</p>';
    return;
  }
  
  const icons = { meeting: '📅', proposal: '📋', approval: '✅', rejection: '❌', escalation: '📤', movement: '🚶', config: '⚙️' };
  
  feed.innerHTML = STATE.activityLog.slice(0, 30).map(a => `
    <div class="activity-item ${a.type}">
      <div class="activity-message">${icons[a.type] || '📌'} ${a.message}</div>
      <div class="activity-time">${formatTime(a.timestamp)}</div>
    </div>
  `).join('');
}

function refreshApprovalsTab() {
  const pending = document.getElementById('pendingApprovals');
  const history = document.getElementById('approvalHistory');
  
  if (STATE.pendingApprovals.length === 0) {
    pending.innerHTML = '<p class="muted">No pending approvals</p>';
  } else {
    pending.innerHTML = STATE.pendingApprovals.map(p => `
      <div class="approval-item">
        <div class="approval-header">
          <span class="tag tag-${p.size}">${p.size}</span>
          ${p.status === 'pending-ceo' ? '<span class="tag tag-medium">Needs CEO</span>' : ''}
        </div>
        <div class="approval-title">${p.title}</div>
        <div style="font-size:11px;color:var(--text-secondary)">${AGENTS[p.author]?.emoji} ${p.authorName}</div>
        <div class="approval-actions">
          <button class="btn btn-small btn-danger" onclick="handleApproval(${p.id}, false)">❌</button>
          <button class="btn btn-small btn-success" onclick="handleApproval(${p.id}, true)">✅</button>
        </div>
      </div>
    `).join('');
  }
  
  if (STATE.approvalHistory.length === 0) {
    history.innerHTML = '<p class="muted">No decisions yet</p>';
  } else {
    history.innerHTML = STATE.approvalHistory.slice(0, 10).map(p => `
      <div class="approval-item" style="opacity:0.7">
        <div class="approval-header">
          <span class="tag tag-${p.size}">${p.size}</span>
          <span>${p.status === 'approved' || p.status === 'auto-approved' ? '✅' : '❌'}</span>
        </div>
        <div class="approval-title">${p.title}</div>
        <div style="font-size:10px;color:var(--text-secondary)">${p.approver || 'Auto'} • ${formatTime(p.resolvedAt)}</div>
      </div>
    `).join('');
  }
  
  const badge = document.getElementById('approvalBadge');
  badge.textContent = STATE.pendingApprovals.length;
  badge.style.display = STATE.pendingApprovals.length > 0 ? 'inline' : 'none';
}

function refreshMeetingsTab() {
  const panel = document.getElementById('meetingStatusPanel');
  const status = document.getElementById('meetingStatus');
  const topic = document.getElementById('meetingTopic');
  
  if (STATE.currentMeeting) {
    panel.classList.add('active');
    status.textContent = '🔴 Meeting in progress';
    topic.textContent = STATE.currentMeeting.topic;
  } else {
    panel.classList.remove('active');
    status.textContent = 'No meeting in progress';
    topic.textContent = '';
  }
  
  const now = new Date();
  const scheduleList = document.getElementById('scheduleList');
  scheduleList.innerHTML = MEETING_HOURS.map(h => {
    const isPast = h < now.getHours();
    const isCurrent = h === now.getHours() && STATE.currentMeeting;
    return `<div style="padding:6px;background:var(--bg-card);margin-bottom:4px;border-radius:4px;opacity:${isPast ? 0.5 : 1}">
      <strong>${h}:00</strong> - Team Planning ${isCurrent ? '🔴' : (isPast ? '✓' : '')}
    </div>`;
  }).join('');
  
  const historyEl = document.getElementById('meetingHistory');
  if (STATE.meetingMinutes.length === 0) {
    historyEl.innerHTML = '<p class="muted">No meetings yet</p>';
  } else {
    historyEl.innerHTML = STATE.meetingMinutes.slice(0, 5).map(m => `
      <div style="padding:8px;background:var(--bg-card);margin-bottom:6px;border-radius:4px">
        <div style="font-size:12px;margin-bottom:4px">${m.topic}</div>
        <div style="font-size:10px;color:var(--text-secondary)">${formatTime(m.date)} • ${m.proposals.length} proposal(s)</div>
      </div>
    `).join('');
  }
}

function updateStats() {
  const online = Object.keys(AGENTS).filter(id => AGENTS[id].isHuman || STATE.configs[id]?.configured).length;
  document.getElementById('statOnline').textContent = online;
  document.getElementById('statPending').textContent = STATE.pendingApprovals.length;
}

// ===================
// EXPORT/IMPORT
// ===================
function exportConfig() {
  const data = {
    version: '1.0.0',
    exportedAt: new Date().toISOString(),
    configs: STATE.configs,
    approvals: [...STATE.pendingApprovals, ...STATE.approvalHistory].slice(0, 50)
  };
  
  if (!confirm('Include API keys?')) {
    Object.values(data.configs).forEach(c => { if (c.apiKey) c.apiKey = '***'; });
  }
  
  const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = `leanops-${new Date().toISOString().split('T')[0]}.json`;
  a.click();
  URL.revokeObjectURL(url);
  showToast('Exported!', 'success');
}

function importConfig(e) {
  const file = e.target.files[0];
  if (!file) return;
  
  const reader = new FileReader();
  reader.onload = (event) => {
    try {
      const data = JSON.parse(event.target.result);
      if (data.configs) {
        Object.entries(data.configs).forEach(([id, config]) => {
          if (AGENTS[id] && !AGENTS[id].isHuman) {
            if (config.apiKey === '***' && STATE.configs[id]?.apiKey) {
              config.apiKey = STATE.configs[id].apiKey;
            }
            STATE.configs[id] = config;
            if (config.configured) {
              pixelOffice.setAgentStatus(id, 'online');
            }
          }
        });
      }
      saveState();
      refreshUI();
      showToast('Imported!', 'success');
    } catch (err) {
      showToast('Import failed', 'error');
    }
  };
  reader.readAsText(file);
  e.target.value = '';
}

// ===================
// UTILITIES
// ===================
function showToast(message, type = 'success') {
  const toast = document.getElementById('toast');
  toast.textContent = message;
  toast.className = `toast ${type} show`;
  setTimeout(() => toast.classList.remove('show'), 3000);
}

function formatTime(isoString) {
  if (!isoString) return '--';
  return new Date(isoString).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
}

// Make functions globally accessible
window.openConfigModal = openConfigModal;
window.handleApproval = handleApproval;
