// LeanOps Trading Floor - Interactive Pixel Office
// ================================================

const CONFIG = {
  apiBase: 'http://localhost:11434',
  openrouterBase: 'https://openrouter.ai/api/v1',
  tileSize: 32,
  moveSpeed: 2
};

// Agent definitions with desk positions
const AGENTS = {
  don: {
    name: 'Don', emoji: '👔', role: 'CEO', color: '#f39c12',
    desk: { x: 3, y: 2 }, isHuman: true, status: 'online'
  },
  john: {
    name: 'John', emoji: '🫡', role: 'VP', color: '#4a9eff',
    desk: { x: 10, y: 2 }, provider: 'openclaw', status: 'online'
  },
  bobby: {
    name: 'Bobby', emoji: '📊', role: 'Analyst', color: '#e74c3c',
    desk: { x: 3, y: 8 }, provider: 'ollama', model: 'llama3.2:latest', status: 'online'
  },
  maria: {
    name: 'Maria', emoji: '📝', role: 'Bookkeeper', color: '#2ecc71',
    desk: { x: 8, y: 8 }, provider: 'ollama', model: 'llama3.2:latest', status: 'online'
  },
  tim: {
    name: 'Tim', emoji: '⚙️', role: 'Tech Lead', color: '#9b59b6',
    desk: { x: 13, y: 8 }, provider: 'openrouter', model: 'openai/gpt-5.2-codex', status: 'online'
  }
};

// Locations
const LOCATIONS = {
  meetingRoom: { x: 17, y: 3 },
  breakRoom: { x: 17, y: 10 },
  vpOffice: { x: 10, y: 3 }
};

// State
const STATE = {
  agents: {},
  activities: [],
  pendingTasks: [],
  activeMeeting: null,
  chat: [],
  meetingHistory: [
    {
      id: 1,
      title: 'Office Revamp Planning',
      time: '15:05',
      date: '2026-02-13',
      status: 'approved',
      outcome: 'UI revamp approved - React + Tailwind stack',
      contributions: [
        { agent: 'bobby', action: 'Created Decision Packet' },
        { agent: 'maria', action: 'Documented decisions' },
        { agent: 'tim', action: 'Technical assessment' },
        { agent: 'john', action: 'Approved proposal' }
      ]
    },
    {
      id: 2,
      title: 'Meetings Tab + Autonomy Policy',
      time: '15:23',
      date: '2026-02-13',
      status: 'approved',
      outcome: 'New meetings tab + employee autonomy for low-effort features',
      contributions: [
        { agent: 'don', action: 'Approved directly' },
        { agent: 'maria', action: 'Documented to Ledger' },
        { agent: 'tim', action: 'Implementing UI changes' }
      ]
    }
  ],
  upcomingMeetings: [
    { title: 'Daily Standup', time: '09:00', participants: ['bobby', 'maria', 'tim'] },
    { title: 'Feature Review', time: '14:00', participants: ['bobby', 'maria', 'tim', 'john'] }
  ]
};

// Initialize agents with positions
Object.entries(AGENTS).forEach(([id, agent]) => {
  STATE.agents[id] = {
    ...agent,
    x: agent.desk.x * CONFIG.tileSize,
    y: agent.desk.y * CONFIG.tileSize,
    targetX: agent.desk.x * CONFIG.tileSize,
    targetY: agent.desk.y * CONFIG.tileSize,
    isMoving: false,
    frame: 0
  };
});

// Canvas setup
const canvas = document.getElementById('officeCanvas');
const ctx = canvas.getContext('2d');

// ==================
// RENDERING
// ==================

function render() {
  ctx.fillStyle = '#1a1a25';
  ctx.fillRect(0, 0, canvas.width, canvas.height);
  
  drawFloor();
  drawOffices();
  drawMeetingRoom();
  drawBreakRoom();
  drawAgents();
  
  requestAnimationFrame(render);
}

function drawFloor() {
  // Grid pattern
  ctx.strokeStyle = '#252535';
  ctx.lineWidth = 1;
  for (let x = 0; x < canvas.width; x += CONFIG.tileSize) {
    ctx.beginPath();
    ctx.moveTo(x, 0);
    ctx.lineTo(x, canvas.height);
    ctx.stroke();
  }
  for (let y = 0; y < canvas.height; y += CONFIG.tileSize) {
    ctx.beginPath();
    ctx.moveTo(0, y);
    ctx.lineTo(canvas.width, y);
    ctx.stroke();
  }
}

function drawOffices() {
  // CEO Office
  drawRoom(1, 1, 5, 4, '#2a1a10', 'CEO Office');
  drawDesk(3, 2);
  
  // VP Office
  drawRoom(8, 1, 5, 4, '#1a2030', 'VP Office');
  drawDesk(10, 2);
  
  // Team Floor
  drawRoom(1, 6, 15, 5, '#1a1a25', 'Team Floor');
  drawDesk(3, 8);
  drawDesk(8, 8);
  drawDesk(13, 8);
}

function drawRoom(x, y, w, h, color, label) {
  const px = x * CONFIG.tileSize;
  const py = y * CONFIG.tileSize;
  const pw = w * CONFIG.tileSize;
  const ph = h * CONFIG.tileSize;
  
  ctx.fillStyle = color;
  ctx.fillRect(px, py, pw, ph);
  
  ctx.strokeStyle = '#3a3a4a';
  ctx.lineWidth = 2;
  ctx.strokeRect(px, py, pw, ph);
  
  ctx.fillStyle = '#666';
  ctx.font = '10px monospace';
  ctx.fillText(label, px + 5, py + 12);
}

function drawMeetingRoom() {
  drawRoom(15, 1, 6, 6, '#2a2a1a', 'Meeting Room');
  
  // Meeting table
  ctx.fillStyle = '#4a3a2a';
  ctx.fillRect(16 * CONFIG.tileSize, 3 * CONFIG.tileSize, 4 * CONFIG.tileSize, 2 * CONFIG.tileSize);
}

function drawBreakRoom() {
  drawRoom(15, 8, 6, 5, '#1a2a1a', 'Break Room');
  
  // Coffee machine
  ctx.fillStyle = '#3a3a3a';
  ctx.fillRect(17 * CONFIG.tileSize, 10 * CONFIG.tileSize, CONFIG.tileSize, CONFIG.tileSize * 1.5);
  ctx.fillStyle = '#f39c12';
  ctx.fillRect(17 * CONFIG.tileSize + 8, 10 * CONFIG.tileSize + 5, 8, 8);
}

function drawDesk(x, y) {
  const px = x * CONFIG.tileSize;
  const py = y * CONFIG.tileSize;
  
  // Desk surface
  ctx.fillStyle = '#5a4a3a';
  ctx.fillRect(px - 10, py + 20, CONFIG.tileSize + 20, 12);
  
  // Monitor
  ctx.fillStyle = '#2a2a2a';
  ctx.fillRect(px + 4, py + 5, 24, 16);
  ctx.fillStyle = '#4a90d9';
  ctx.fillRect(px + 6, py + 7, 20, 12);
}

function drawAgents() {
  // Sort by Y for depth
  const sorted = Object.entries(STATE.agents).sort((a, b) => a[1].y - b[1].y);
  
  for (const [id, agent] of sorted) {
    drawAgent(id, agent);
  }
}

function drawAgent(id, agent) {
  const x = agent.x;
  const y = agent.y;
  const s = CONFIG.tileSize;
  
  // Shadow
  ctx.fillStyle = 'rgba(0,0,0,0.3)';
  ctx.beginPath();
  ctx.ellipse(x + s/2, y + s - 2, s/3, s/6, 0, 0, Math.PI * 2);
  ctx.fill();
  
  // Body bob animation
  const bob = agent.isMoving ? Math.sin(Date.now() / 100) * 2 : 0;
  
  // Pixel character
  const px = Math.floor(s / 8);
  
  // Head
  ctx.fillStyle = '#ffd5c8';
  ctx.fillRect(x + px*2, y + px*1 + bob, px*4, px*3);
  
  // Hair/hat (agent color)
  ctx.fillStyle = agent.color;
  ctx.fillRect(x + px*2, y + px*0.5 + bob, px*4, px*1.5);
  
  // Eyes
  ctx.fillStyle = '#333';
  ctx.fillRect(x + px*2.5, y + px*2 + bob, px, px);
  ctx.fillRect(x + px*4.5, y + px*2 + bob, px, px);
  
  // Body
  ctx.fillStyle = agent.color;
  ctx.fillRect(x + px*1.5, y + px*4 + bob, px*5, px*3);
  
  // Legs
  ctx.fillStyle = '#333';
  const legOffset = agent.isMoving ? (Math.floor(Date.now() / 150) % 2) * px : 0;
  ctx.fillRect(x + px*2, y + px*7 + bob, px*1.5, px);
  ctx.fillRect(x + px*4.5 - legOffset, y + px*7 + bob, px*1.5, px);
  
  // Name tag
  ctx.fillStyle = 'rgba(0,0,0,0.7)';
  ctx.fillRect(x - 5, y - 14, s + 10, 12);
  ctx.fillStyle = '#fff';
  ctx.font = '9px monospace';
  ctx.textAlign = 'center';
  ctx.fillText(agent.name, x + s/2, y - 5);
  
  // Status indicator
  const statusColor = agent.status === 'busy' ? '#f39c12' : (agent.status === 'online' ? '#2ecc71' : '#666');
  ctx.fillStyle = statusColor;
  ctx.beginPath();
  ctx.arc(x + s - 2, y - 8, 4, 0, Math.PI * 2);
  ctx.fill();
}

// ==================
// MOVEMENT
// ==================

function moveAgent(agentId, targetX, targetY, callback) {
  const agent = STATE.agents[agentId];
  agent.targetX = targetX * CONFIG.tileSize;
  agent.targetY = targetY * CONFIG.tileSize;
  agent.isMoving = true;
  agent.status = 'busy';
  agent.moveCallback = callback;
}

function updateAgents() {
  Object.entries(STATE.agents).forEach(([id, agent]) => {
    if (!agent.isMoving) return;
    
    const dx = agent.targetX - agent.x;
    const dy = agent.targetY - agent.y;
    const dist = Math.sqrt(dx*dx + dy*dy);
    
    if (dist < CONFIG.moveSpeed) {
      agent.x = agent.targetX;
      agent.y = agent.targetY;
      agent.isMoving = false;
      if (agent.moveCallback) {
        agent.moveCallback();
        agent.moveCallback = null;
      }
    } else {
      agent.x += (dx / dist) * CONFIG.moveSpeed;
      agent.y += (dy / dist) * CONFIG.moveSpeed;
    }
  });
}

function returnToDesk(agentId) {
  const agent = STATE.agents[agentId];
  const desk = AGENTS[agentId].desk;
  moveAgent(agentId, desk.x, desk.y, () => {
    agent.status = 'online';
  });
}

// ==================
// MEETINGS & WORKFLOW
// ==================

async function startMeeting(topic) {
  STATE.activeMeeting = { topic, phase: 'gathering' };
  addChat('john', `Starting meeting: "${topic}"`);
  
  // Move Bobby, Maria, Tim to meeting room
  const participants = ['bobby', 'maria', 'tim'];
  let arrived = 0;
  
  participants.forEach((id, i) => {
    setTimeout(() => {
      moveAgent(id, LOCATIONS.meetingRoom.x - 1 + i, LOCATIONS.meetingRoom.y + 1, () => {
        arrived++;
        if (arrived === participants.length) {
          conductMeeting(topic);
        }
      });
    }, i * 500);
  });
}

async function conductMeeting(topic) {
  STATE.activeMeeting.phase = 'discussing';
  addChat('john', 'Meeting in progress...');
  
  // Bobby's analysis
  addChat('bobby', 'Analyzing the requirements...');
  await delay(1000);
  
  const bobbyResponse = await callAgent('bobby', `Create a brief analysis (3 bullets max) for: ${topic}`);
  addChat('bobby', bobbyResponse || 'Analysis complete. Ready to proceed.');
  
  // Maria documents
  await delay(500);
  addChat('maria', 'Documenting to the Ledger...');
  await updateLedger(topic, bobbyResponse);
  addChat('maria', 'Ledger updated with meeting notes.');
  
  // Tim's technical view
  await delay(500);
  const timResponse = await callAgent('tim', `Brief technical assessment (2 bullets) for: ${topic}`);
  addChat('tim', timResponse || 'Technically feasible. Ready to implement.');
  
  // End meeting
  STATE.activeMeeting.phase = 'complete';
  addChat('john', '✅ Meeting complete. Returning to desks.');
  
  ['bobby', 'maria', 'tim'].forEach((id, i) => {
    setTimeout(() => returnToDesk(id), i * 300);
  });
  
  STATE.activeMeeting = null;
  
  // Add to history
  STATE.meetingHistory.unshift({
    id: Date.now(),
    title: topic,
    time: new Date().toLocaleTimeString([], {hour: '2-digit', minute:'2-digit'}),
    date: new Date().toISOString().split('T')[0],
    status: 'approved',
    outcome: 'Discussed and documented',
    contributions: [
      { agent: 'bobby', action: 'Analysis provided' },
      { agent: 'maria', action: 'Documented to Ledger' },
      { agent: 'tim', action: 'Technical review' },
      { agent: 'john', action: 'Approved' }
    ]
  });
  renderMeetings();
}

async function callAgent(agentId, prompt) {
  const agent = AGENTS[agentId];
  
  try {
    if (agent.provider === 'ollama') {
      const res = await fetch(`${CONFIG.apiBase}/api/generate`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          model: agent.model,
          prompt: `You are ${agent.name}, ${agent.role} at LeanOps. Be concise (under 50 words).\n\n${prompt}`,
          stream: false
        })
      });
      const data = await res.json();
      return data.response?.slice(0, 200);
    } else if (agent.provider === 'openrouter') {
      // Note: API key should be handled server-side in production
      const res = await fetch(`${CONFIG.openrouterBase}/chat/completions`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${localStorage.getItem('openrouter_key') || ''}`
        },
        body: JSON.stringify({
          model: agent.model,
          messages: [{ role: 'user', content: `You are ${agent.name}, ${agent.role}. Be concise (under 50 words).\n\n${prompt}` }],
          max_tokens: 100
        })
      });
      const data = await res.json();
      return data.choices?.[0]?.message?.content?.slice(0, 200);
    }
  } catch (e) {
    console.error(`Agent ${agentId} error:`, e);
    return null;
  }
}

async function updateLedger(topic, content) {
  // In a real implementation, this would write to the file system via an API
  const entry = {
    date: new Date().toISOString(),
    topic,
    content,
    author: 'Maria'
  };
  console.log('Ledger entry:', entry);
  // TODO: Connect to backend to write to ~/multi-agent-team/ledger/
}

// ==================
// UI FUNCTIONS
// ==================

function addChat(agentId, message) {
  const chatArea = document.getElementById('chatArea');
  const agent = AGENTS[agentId];
  
  const div = document.createElement('div');
  div.className = `chat-msg ${agentId}`;
  div.innerHTML = `<div class="chat-sender">${agent.emoji} ${agent.name}</div>${message}`;
  chatArea.appendChild(div);
  chatArea.scrollTop = chatArea.scrollHeight;
  
  STATE.chat.push({ agent: agentId, message, time: Date.now() });
}

function submitFeature() {
  const input = document.getElementById('featureInput');
  const feature = input.value.trim();
  if (!feature) return;
  
  const task = {
    id: Date.now(),
    title: feature,
    status: 'pending',
    createdAt: new Date().toISOString()
  };
  
  STATE.pendingTasks.push(task);
  input.value = '';
  
  addChat('john', `New task submitted: "${feature.slice(0, 50)}..."`);
  showToast('Task submitted for review');
  renderApprovals();
}

function approveTask(taskId) {
  const task = STATE.pendingTasks.find(t => t.id === taskId);
  if (!task) return;
  
  task.status = 'approved';
  addChat('john', `✅ APPROVED: "${task.title.slice(0, 40)}..."`);
  showToast('Task approved! Starting meeting...');
  
  // Remove from pending
  STATE.pendingTasks = STATE.pendingTasks.filter(t => t.id !== taskId);
  renderApprovals();
  
  // Start the workflow
  setTimeout(() => startMeeting(task.title), 500);
}

function rejectTask(taskId) {
  const task = STATE.pendingTasks.find(t => t.id === taskId);
  if (!task) return;
  
  task.status = 'rejected';
  addChat('john', `❌ REJECTED: "${task.title.slice(0, 40)}..."`);
  
  STATE.pendingTasks = STATE.pendingTasks.filter(t => t.id !== taskId);
  renderApprovals();
}

function renderApprovals() {
  const list = document.getElementById('approvalsList');
  if (STATE.pendingTasks.length === 0) {
    list.innerHTML = '<p style="color:#666;text-align:center;padding:20px;">No pending tasks</p>';
    return;
  }
  
  list.innerHTML = STATE.pendingTasks.map(task => `
    <div class="approval-card">
      <div class="approval-title">${task.title}</div>
      <div class="approval-meta">Submitted ${new Date(task.createdAt).toLocaleTimeString()}</div>
      <div class="approval-actions">
        <button class="btn btn-reject" onclick="rejectTask(${task.id})">❌ Reject</button>
        <button class="btn btn-approve" onclick="approveTask(${task.id})">✅ Approve</button>
      </div>
    </div>
  `).join('');
}

function renderMeetings() {
  // Upcoming
  const upcoming = document.getElementById('upcomingMeetings');
  if (STATE.upcomingMeetings.length === 0) {
    upcoming.innerHTML = '<p style="color:#666;font-size:12px;">No upcoming meetings</p>';
  } else {
    upcoming.innerHTML = STATE.upcomingMeetings.map(m => `
      <div class="meeting-card">
        <div class="meeting-title">${m.title}</div>
        <div class="meeting-time">⏰ ${m.time}</div>
        <div style="font-size:11px;">${m.participants.map(p => AGENTS[p]?.emoji || '👤').join(' ')}</div>
      </div>
    `).join('');
  }
  
  // Past meetings
  const past = document.getElementById('pastMeetings');
  if (STATE.meetingHistory.length === 0) {
    past.innerHTML = '<p style="color:#666;font-size:12px;">No past meetings</p>';
  } else {
    past.innerHTML = STATE.meetingHistory.map(m => `
      <div class="meeting-card past ${m.status}">
        <div class="meeting-title">${m.title}</div>
        <div class="meeting-time">📅 ${m.date} at ${m.time}</div>
        <div class="meeting-outcome">${m.status === 'approved' ? '✅' : '❌'} ${m.outcome}</div>
        <div class="meeting-contributions">
          <strong>Contributions:</strong>
          ${m.contributions.map(c => `
            <div class="contribution">
              <span>${AGENTS[c.agent]?.emoji || '👤'}</span>
              <span>${AGENTS[c.agent]?.name || c.agent}: ${c.action}</span>
            </div>
          `).join('')}
        </div>
      </div>
    `).join('');
  }
}

function renderTeam() {
  const list = document.getElementById('teamList');
  list.innerHTML = Object.entries(AGENTS).map(([id, agent]) => `
    <div class="agent-card" onclick="focusAgent('${id}')">
      <div class="agent-avatar">${agent.emoji}</div>
      <div class="agent-info">
        <div class="agent-name">${agent.name}</div>
        <div class="agent-role">${agent.role}</div>
        <div class="agent-status ${STATE.agents[id]?.status || 'online'}">${STATE.agents[id]?.status || 'online'}</div>
      </div>
    </div>
  `).join('');
}

function focusAgent(agentId) {
  const agent = STATE.agents[agentId];
  showToast(`${agent.name}: ${AGENTS[agentId].role}`);
}

function showToast(message) {
  const toast = document.getElementById('toast');
  toast.textContent = message;
  toast.classList.add('show');
  setTimeout(() => toast.classList.remove('show'), 3000);
}

function delay(ms) {
  return new Promise(resolve => setTimeout(resolve, ms));
}

// ==================
// TABS
// ==================

document.querySelectorAll('.tab-btn').forEach(btn => {
  btn.addEventListener('click', () => {
    document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
    document.querySelectorAll('.tab-pane').forEach(p => p.classList.remove('active'));
    btn.classList.add('active');
    document.getElementById(`tab-${btn.dataset.tab}`).classList.add('active');
  });
});

// ==================
// CLOCK
// ==================

function updateClock() {
  document.getElementById('clock').textContent = new Date().toLocaleTimeString();
}
setInterval(updateClock, 1000);
updateClock();

// ==================
// INIT
// ==================

function init() {
  renderTeam();
  renderMeetings();
  renderApprovals();
  setInterval(updateAgents, 16);
  render();
  
  // Random idle movements
  setInterval(() => {
    if (STATE.activeMeeting) return;
    if (Math.random() < 0.1) {
      const agents = ['bobby', 'maria', 'tim'];
      const agent = agents[Math.floor(Math.random() * agents.length)];
      if (!STATE.agents[agent].isMoving) {
        moveAgent(agent, LOCATIONS.breakRoom.x, LOCATIONS.breakRoom.y, () => {
          setTimeout(() => returnToDesk(agent), 3000);
        });
      }
    }
  }, 5000);
}

// Autonomous feature creation (low-effort, no approval needed)
async function autonomousFeature(agentId, idea) {
  const agent = STATE.agents[agentId];
  if (!agent || agentId === 'don' || agentId === 'john') return;
  
  addChat(agentId, `💡 Self-initiated: "${idea}"`);
  agent.status = 'busy';
  
  // Move to desk, work on it
  await delay(1000);
  addChat(agentId, 'Working on it...');
  
  await delay(2000);
  addChat(agentId, '✅ Done! (Low-effort, no approval needed)');
  addChat('maria', `📝 Logged to Ledger: ${idea}`);
  
  agent.status = 'online';
  
  // Log to meeting history as autonomous
  STATE.meetingHistory.unshift({
    id: Date.now(),
    title: `Autonomous: ${idea}`,
    time: new Date().toLocaleTimeString([], {hour: '2-digit', minute:'2-digit'}),
    date: new Date().toISOString().split('T')[0],
    status: 'approved',
    outcome: 'Self-approved (low-effort, additive only)',
    contributions: [
      { agent: agentId, action: 'Created feature' },
      { agent: 'maria', action: 'Documented' }
    ]
  });
  renderMeetings();
}

// Simulate employees being proactive
function simulateProactivity() {
  const ideas = [
    { agent: 'bobby', idea: 'Added tooltip hints to UI' },
    { agent: 'tim', idea: 'Optimized animation performance' },
    { agent: 'maria', idea: 'Created meeting template in Ledger' },
    { agent: 'bobby', idea: 'Added loading indicator' },
    { agent: 'tim', idea: 'Fixed minor CSS alignment' }
  ];
  
  setInterval(() => {
    if (STATE.activeMeeting) return;
    if (Math.random() < 0.05) { // 5% chance every interval
      const item = ideas[Math.floor(Math.random() * ideas.length)];
      if (!STATE.agents[item.agent].isMoving && STATE.agents[item.agent].status === 'online') {
        autonomousFeature(item.agent, item.idea);
      }
    }
  }, 30000); // Check every 30 seconds
}

simulateProactivity();
init();
