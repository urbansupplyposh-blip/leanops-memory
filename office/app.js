// LeanOps Virtual Office - Live Office System
// ============================================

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
    description: 'The CEO and final authority. Human operator who receives approved deliverables and makes ultimate decisions.',
    responsibilities: [
      'Final approval on large changes',
      'Strategic direction',
      'Resource allocation',
      'Receives completed work from VP'
    ],
    personality: 'Decisive, values efficiency, expects results',
    workStyle: 'Reviews proposals, approves/rejects, sets priorities',
    meetings: ['Delivery', 'Emergency'],
    canApprove: ['executive'],
    isHuman: true,
    hireDate: '2024-01-01',
    reportsTo: null
  },
  john: {
    name: 'John',
    emoji: '🫡',
    role: 'VP',
    tier: 'Executive (Claude 4.6)',
    department: 'Operations',
    description: 'Vice President and gatekeeper. Reviews all proposals from team, approves small changes, escalates large ones to CEO.',
    responsibilities: [
      'Review team proposals',
      'Approve small changes autonomously',
      'Escalate large changes to CEO',
      'Quality control on all deliverables',
      'Manage sub-agents'
    ],
    personality: 'Sharp, efficient, no-nonsense but fair',
    workStyle: 'Reviews thoroughly, decides quickly, holds team accountable',
    meetings: ['Final Review', 'Escalation'],
    canApprove: ['small', 'medium'],
    defaultProvider: 'openclaw_default',
    defaultModel: 'anthropic/claude-opus-4-6',
    defaultTokenCap: 550,
    isHuman: false,
    hireDate: '2024-01-15',
    reportsTo: 'don'
  },
  bobby: {
    name: 'Bobby',
    emoji: '📊',
    role: 'Analyst',
    tier: 'Tier A (Cheap - Ollama)',
    department: 'Analysis',
    description: 'Heavy-lifting analyst who produces Decision Packets. Researches, analyzes data, and prepares comprehensive reports for review.',
    responsibilities: [
      'Data analysis and research',
      'Create Decision Packets',
      'Market research',
      'Competitive analysis',
      'Proposal drafting'
    ],
    personality: 'Thorough, detail-oriented, methodical',
    workStyle: 'Deep dives into problems, produces structured reports',
    meetings: ['Team Standup', 'Feature Planning', 'Pre-final Review'],
    canApprove: [],
    defaultProvider: 'ollama',
    defaultModel: 'llama3.2:latest',
    defaultTokenCap: 650,
    isHuman: false,
    hireDate: '2024-02-01',
    reportsTo: 'john'
  },
  maria: {
    name: 'Maria',
    emoji: '📝',
    role: 'Bookkeeper',
    tier: 'Tier A (Cheap - Ollama)',
    department: 'Documentation',
    description: 'The ONLY agent authorized to write durable memory. Maintains Obsidian notes, documentation, and institutional knowledge.',
    responsibilities: [
      'Write and maintain Obsidian notes',
      'Document decisions and rationale',
      'Maintain meeting minutes',
      'Track project history',
      'Knowledge management'
    ],
    personality: 'Organized, meticulous, reliable',
    workStyle: 'Documents everything, maintains clean records',
    meetings: ['Team Standup', 'Feature Planning', 'Pre-final Review'],
    canApprove: [],
    defaultProvider: 'ollama',
    defaultModel: 'llama3.2:latest',
    defaultTokenCap: 350,
    isHuman: false,
    hireDate: '2024-02-01',
    reportsTo: 'john'
  },
  tim: {
    name: 'Tim',
    emoji: '⚙️',
    role: 'Tech Lead',
    tier: 'Implementation (Codex)',
    department: 'Engineering',
    description: 'Technical implementer who builds from Decision Packets. Writes code, creates PRs, and handles technical execution.',
    responsibilities: [
      'Code implementation',
      'Technical architecture',
      'Code review',
      'Bug fixes',
      'Technical documentation'
    ],
    personality: 'Pragmatic, code-focused, efficient',
    workStyle: 'Implements solutions based on specs, prefers clear requirements',
    meetings: ['Team Standup', 'Feature Planning', 'Pre-final Review'],
    canApprove: [],
    defaultProvider: 'openrouter',
    defaultModel: 'openai/codex-5.2',
    defaultTokenCap: 450,
    isHuman: false,
    hireDate: '2024-02-15',
    reportsTo: 'john'
  }
};

// Bottom-tier agents (participate in regular feature meetings)
const BOTTOM_TIER_AGENTS = ['bobby', 'maria', 'tim'];

// Meeting schedule (every 4 hours starting at 8am)
const MEETING_HOURS = [8, 12, 16, 20];
const MEETING_DURATION_MS = 15 * 60 * 1000; // 15 minutes

// Change size thresholds
const CHANGE_SIZES = {
  small: { label: 'Small', description: 'Minor tweaks, typo fixes, small UI changes', autoApprove: true },
  medium: { label: 'Medium', description: 'Feature additions, moderate refactors', requiresJohn: true },
  large: { label: 'Large', description: 'Major features, architecture changes, breaking changes', requiresCEO: true }
};

// ===================
// STATE MANAGEMENT
// ===================
const STATE = {
  configs: {},
  agentLocations: {},
  currentMeeting: null,
  pendingApprovals: [],
  approvalHistory: [],
  activityLog: [],
  meetingsToday: 0,
  changesToday: 0,
  meetingMinutes: []
};

// Storage keys
const STORAGE_KEYS = {
  configs: 'leanops_agent_configs',
  approvals: 'leanops_approvals',
  activity: 'leanops_activity',
  meetings: 'leanops_meetings'
};

// ===================
// INITIALIZATION
// ===================
document.addEventListener('DOMContentLoaded', () => {
  loadState();
  initializeTabs();
  initializeDesks();
  initializeEmployeesTab();
  initializeMeetingsTab();
  initializeApprovalsTab();
  setupEventListeners();
  updateAllStatuses();
  startOfficeSimulation();
  startClock();
});

function loadState() {
  try {
    STATE.configs = JSON.parse(localStorage.getItem(STORAGE_KEYS.configs) || '{}');
    STATE.pendingApprovals = JSON.parse(localStorage.getItem(STORAGE_KEYS.approvals) || '[]');
    STATE.activityLog = JSON.parse(localStorage.getItem(STORAGE_KEYS.activity) || '[]');
    STATE.meetingMinutes = JSON.parse(localStorage.getItem(STORAGE_KEYS.meetings) || '[]');
    
    // Filter today's items
    const today = new Date().toDateString();
    STATE.approvalHistory = STATE.pendingApprovals.filter(a => a.resolved);
    STATE.pendingApprovals = STATE.pendingApprovals.filter(a => !a.resolved);
    
  } catch (e) {
    console.error('Failed to load state:', e);
  }
  
  // Initialize locations
  Object.keys(AGENTS).forEach(id => {
    STATE.agentLocations[id] = 'desk';
  });
}

function saveState() {
  try {
    localStorage.setItem(STORAGE_KEYS.configs, JSON.stringify(STATE.configs));
    localStorage.setItem(STORAGE_KEYS.approvals, JSON.stringify([...STATE.pendingApprovals, ...STATE.approvalHistory]));
    localStorage.setItem(STORAGE_KEYS.activity, JSON.stringify(STATE.activityLog.slice(-100)));
    localStorage.setItem(STORAGE_KEYS.meetings, JSON.stringify(STATE.meetingMinutes.slice(-50)));
  } catch (e) {
    console.error('Failed to save state:', e);
  }
}

// ===================
// TABS
// ===================
function initializeTabs() {
  document.querySelectorAll('.tab-btn').forEach(btn => {
    btn.addEventListener('click', () => {
      const tabId = btn.dataset.tab;
      
      // Update buttons
      document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
      btn.classList.add('active');
      
      // Update content
      document.querySelectorAll('.tab-content').forEach(c => c.classList.remove('active'));
      document.getElementById(`tab-${tabId}`).classList.add('active');
      
      // Refresh tab content
      if (tabId === 'employees') refreshEmployeesTab();
      if (tabId === 'meetings') refreshMeetingsTab();
      if (tabId === 'approvals') refreshApprovalsTab();
      if (tabId === 'activity') refreshActivityTab();
    });
  });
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
  
  // Update next meeting time
  const nextMeeting = getNextMeetingTime();
  document.getElementById('nextMeeting').textContent = `Next meeting: ${nextMeeting}`;
}

function getNextMeetingTime() {
  const now = new Date();
  const currentHour = now.getHours();
  
  for (const hour of MEETING_HOURS) {
    if (hour > currentHour) {
      return `${hour}:00`;
    }
  }
  return `${MEETING_HOURS[0]}:00 tomorrow`;
}

function startOfficeSimulation() {
  // Check for meetings every minute
  setInterval(checkForMeetings, 60000);
  
  // Random agent movements every 2-5 minutes
  setInterval(simulateAgentMovement, 120000 + Math.random() * 180000);
  
  // Generate random small proposals from bottom-tier agents
  setInterval(maybeGenerateProposal, 300000); // Every 5 minutes
  
  // Initial check
  checkForMeetings();
  updateQuickStats();
}

function checkForMeetings() {
  const now = new Date();
  const currentHour = now.getHours();
  const currentMinute = now.getMinutes();
  
  // Check if it's meeting time (within first 15 minutes of meeting hour)
  if (MEETING_HOURS.includes(currentHour) && currentMinute < 15 && !STATE.currentMeeting) {
    startTeamMeeting();
  } else if (STATE.currentMeeting && Date.now() - STATE.currentMeeting.startTime > MEETING_DURATION_MS) {
    endTeamMeeting();
  }
}

function startTeamMeeting() {
  const topics = [
    'Feature improvements for the office dashboard',
    'UI/UX enhancements proposal',
    'Performance optimization ideas',
    'New widget implementations',
    'Documentation updates',
    'Code refactoring priorities',
    'Bug fixes backlog review',
    'Animation and visual improvements'
  ];
  
  STATE.currentMeeting = {
    id: Date.now(),
    startTime: Date.now(),
    topic: topics[Math.floor(Math.random() * topics.length)],
    attendees: [...BOTTOM_TIER_AGENTS],
    proposals: []
  };
  
  // Move agents to meeting room
  BOTTOM_TIER_AGENTS.forEach(id => {
    moveAgentTo(id, 'meeting');
  });
  
  updateMeetingDisplay();
  logActivity('meeting', `Team meeting started: "${STATE.currentMeeting.topic}"`, BOTTOM_TIER_AGENTS);
  STATE.meetingsToday++;
  updateQuickStats();
  showToast('📅 Team meeting started!', 'info');
}

function endTeamMeeting() {
  if (!STATE.currentMeeting) return;
  
  // Generate meeting proposals
  const numProposals = Math.floor(Math.random() * 3) + 1;
  const proposals = generateMeetingProposals(numProposals);
  
  // Save meeting minutes
  const minutes = {
    id: STATE.currentMeeting.id,
    date: new Date().toISOString(),
    topic: STATE.currentMeeting.topic,
    attendees: STATE.currentMeeting.attendees,
    duration: Math.round((Date.now() - STATE.currentMeeting.startTime) / 60000),
    proposals: proposals.map(p => ({ title: p.title, size: p.size }))
  };
  STATE.meetingMinutes.unshift(minutes);
  
  // Process proposals
  proposals.forEach(proposal => {
    if (proposal.size === 'small') {
      // Auto-approve small changes
      proposal.status = 'auto-approved';
      proposal.resolvedAt = new Date().toISOString();
      proposal.resolved = true;
      STATE.approvalHistory.unshift(proposal);
      logActivity('approval', `Auto-approved: "${proposal.title}" (small change)`, [proposal.author]);
      STATE.changesToday++;
    } else {
      // Queue for approval
      STATE.pendingApprovals.unshift(proposal);
      logActivity('proposal', `New proposal: "${proposal.title}" (${proposal.size})`, [proposal.author]);
    }
  });
  
  // Return agents to desks
  BOTTOM_TIER_AGENTS.forEach(id => {
    moveAgentTo(id, 'desk');
  });
  
  STATE.currentMeeting = null;
  updateMeetingDisplay();
  updateApprovalBadge();
  updateQuickStats();
  saveState();
  
  logActivity('meeting', `Meeting ended. ${proposals.length} proposal(s) generated.`, BOTTOM_TIER_AGENTS);
  showToast('📅 Meeting concluded!', 'success');
  
  refreshMeetingsTab();
  refreshApprovalsTab();
}

function generateMeetingProposals(count) {
  const proposalTemplates = [
    { title: 'Add subtle hover animations to desk elements', size: 'small' },
    { title: 'Fix alignment issue in meeting room display', size: 'small' },
    { title: 'Update color scheme for better contrast', size: 'small' },
    { title: 'Add tooltip descriptions on hover', size: 'small' },
    { title: 'Implement agent status indicators', size: 'medium' },
    { title: 'Add real-time activity notifications', size: 'medium' },
    { title: 'Create detailed analytics dashboard', size: 'medium' },
    { title: 'Implement dark/light theme toggle', size: 'medium' },
    { title: 'Major UI overhaul with new layout', size: 'large' },
    { title: 'Add multi-office support system', size: 'large' },
    { title: 'Implement real-time collaboration features', size: 'large' },
    { title: 'Database integration for persistent state', size: 'large' }
  ];
  
  const proposals = [];
  const shuffled = proposalTemplates.sort(() => Math.random() - 0.5);
  
  for (let i = 0; i < count && i < shuffled.length; i++) {
    const template = shuffled[i];
    const author = BOTTOM_TIER_AGENTS[Math.floor(Math.random() * BOTTOM_TIER_AGENTS.length)];
    
    proposals.push({
      id: Date.now() + i,
      title: template.title,
      size: template.size,
      author: author,
      authorName: AGENTS[author].name,
      createdAt: new Date().toISOString(),
      status: 'pending',
      resolved: false,
      description: generateProposalDescription(template.title, template.size),
      meetingId: STATE.currentMeeting?.id
    });
  }
  
  return proposals;
}

function generateProposalDescription(title, size) {
  const details = {
    small: 'Minor change that can be implemented quickly with minimal risk.',
    medium: 'Moderate change requiring careful implementation and testing.',
    large: 'Significant change that affects core functionality and requires thorough review.'
  };
  
  return `Proposal: ${title}\n\nScope: ${CHANGE_SIZES[size].description}\n\nRisk Level: ${details[size]}`;
}

function maybeGenerateProposal() {
  // 20% chance to generate a proposal outside of meetings
  if (Math.random() > 0.2) return;
  if (STATE.currentMeeting) return; // Don't generate during meetings
  
  const proposals = generateMeetingProposals(1);
  if (proposals.length === 0) return;
  
  const proposal = proposals[0];
  
  if (proposal.size === 'small') {
    proposal.status = 'auto-approved';
    proposal.resolvedAt = new Date().toISOString();
    proposal.resolved = true;
    STATE.approvalHistory.unshift(proposal);
    logActivity('approval', `Auto-approved: "${proposal.title}"`, [proposal.author]);
    STATE.changesToday++;
  } else {
    STATE.pendingApprovals.unshift(proposal);
    logActivity('proposal', `${AGENTS[proposal.author].name} submitted: "${proposal.title}"`, [proposal.author]);
  }
  
  updateApprovalBadge();
  updateQuickStats();
  saveState();
  refreshApprovalsTab();
}

// ===================
// AGENT MOVEMENT
// ===================
function moveAgentTo(agentId, location) {
  STATE.agentLocations[agentId] = location;
  updateAgentLocationDisplay(agentId);
}

function updateAgentLocationDisplay(agentId) {
  const locationEl = document.getElementById(`location-${agentId}`);
  const avatarEl = document.getElementById(`avatar-${agentId}`);
  const deskEl = document.querySelector(`[data-agent="${agentId}"]`);
  
  if (!locationEl) return;
  
  const location = STATE.agentLocations[agentId];
  const locationLabels = {
    desk: 'At desk',
    meeting: '🚪 In meeting',
    break: '☕ On break',
    ceo: '👔 With CEO',
    vp: '🫡 With VP'
  };
  
  locationEl.textContent = locationLabels[location] || 'Unknown';
  
  // Update visual state
  if (deskEl) {
    deskEl.classList.toggle('agent-away', location !== 'desk');
  }
  
  // Update meeting seats
  if (location === 'meeting') {
    updateMeetingSeats();
  }
}

function updateMeetingSeats() {
  const seats = ['seat-1', 'seat-2', 'seat-3', 'seat-4'];
  seats.forEach(seatId => {
    document.getElementById(seatId).innerHTML = '';
  });
  
  const inMeeting = Object.entries(STATE.agentLocations)
    .filter(([id, loc]) => loc === 'meeting')
    .map(([id]) => id);
  
  inMeeting.forEach((agentId, index) => {
    if (index < seats.length) {
      const agent = AGENTS[agentId];
      document.getElementById(seats[index]).innerHTML = `
        <span class="seat-avatar" title="${agent.name}">${agent.emoji}</span>
      `;
    }
  });
}

function updateMeetingDisplay() {
  const statusEl = document.getElementById('meeting-status');
  const topicEl = document.getElementById('meeting-topic');
  
  if (STATE.currentMeeting) {
    statusEl.textContent = '🔴 Meeting in progress';
    topicEl.textContent = STATE.currentMeeting.topic;
  } else {
    statusEl.textContent = 'No meeting';
    topicEl.textContent = '';
  }
  
  updateMeetingSeats();
}

function simulateAgentMovement() {
  if (STATE.currentMeeting) return; // Don't move during meetings
  
  const nonHumanAgents = Object.keys(AGENTS).filter(id => !AGENTS[id].isHuman);
  const agentToMove = nonHumanAgents[Math.floor(Math.random() * nonHumanAgents.length)];
  const currentLoc = STATE.agentLocations[agentToMove];
  
  if (currentLoc === 'desk') {
    // Maybe go to break room
    if (Math.random() > 0.7) {
      moveAgentTo(agentToMove, 'break');
      logActivity('movement', `${AGENTS[agentToMove].name} went to the break room`, [agentToMove]);
      
      // Return after 1-3 minutes
      setTimeout(() => {
        if (STATE.agentLocations[agentToMove] === 'break') {
          moveAgentTo(agentToMove, 'desk');
          logActivity('movement', `${AGENTS[agentToMove].name} returned to desk`, [agentToMove]);
        }
      }, (60 + Math.random() * 120) * 1000);
    }
  }
  
  updateBreakRoom();
}

function updateBreakRoom() {
  const inBreak = Object.entries(STATE.agentLocations)
    .filter(([id, loc]) => loc === 'break')
    .map(([id]) => AGENTS[id].emoji);
  
  document.getElementById('breakOccupants').innerHTML = inBreak.join(' ') || '<span class="empty">Empty</span>';
}

// ===================
// EMPLOYEES TAB
// ===================
function initializeEmployeesTab() {
  refreshEmployeesTab();
}

function refreshEmployeesTab() {
  const grid = document.getElementById('employeesGrid');
  grid.innerHTML = Object.entries(AGENTS).map(([id, agent]) => `
    <div class="employee-card ${agent.isHuman ? 'human' : ''}" data-agent="${id}">
      <div class="employee-header">
        <div class="employee-avatar">${agent.emoji}</div>
        <div class="employee-title">
          <h3>${agent.name}</h3>
          <span class="employee-role">${agent.role}</span>
        </div>
        <span class="employee-status ${getAgentStatusClass(id)}">${getAgentStatusLabel(id)}</span>
      </div>
      <div class="employee-tier">${agent.tier}</div>
      <div class="employee-dept">📁 ${agent.department}</div>
      <div class="employee-desc">${agent.description}</div>
      <div class="employee-location">📍 ${getLocationLabel(STATE.agentLocations[id])}</div>
      <button class="btn btn-secondary btn-small view-profile" data-agent="${id}">View Full Profile</button>
    </div>
  `).join('');
  
  // Add click handlers
  grid.querySelectorAll('.view-profile').forEach(btn => {
    btn.addEventListener('click', (e) => {
      e.stopPropagation();
      openEmployeeModal(btn.dataset.agent);
    });
  });
  
  grid.querySelectorAll('.employee-card').forEach(card => {
    if (!AGENTS[card.dataset.agent].isHuman) {
      card.addEventListener('click', () => openConfigModal(card.dataset.agent));
    }
  });
}

function getAgentStatusClass(id) {
  if (AGENTS[id].isHuman) return 'status-human';
  if (STATE.configs[id]?.configured) return 'status-online';
  return 'status-offline';
}

function getAgentStatusLabel(id) {
  if (AGENTS[id].isHuman) return 'HUMAN';
  if (STATE.configs[id]?.configured) return 'Online';
  return 'Offline';
}

function getLocationLabel(location) {
  const labels = {
    desk: 'At desk',
    meeting: 'In meeting',
    break: 'Break room',
    ceo: 'CEO Office',
    vp: 'VP Office'
  };
  return labels[location] || 'Unknown';
}

function openEmployeeModal(agentId) {
  const agent = AGENTS[agentId];
  const config = STATE.configs[agentId];
  
  document.getElementById('employeeModalTitle').textContent = `${agent.emoji} ${agent.name} - ${agent.role}`;
  
  const recentActivity = STATE.activityLog
    .filter(a => a.agents?.includes(agentId))
    .slice(0, 5);
  
  document.getElementById('employeeModalBody').innerHTML = `
    <div class="profile-grid">
      <div class="profile-section">
        <h4>📋 Overview</h4>
        <table class="profile-table">
          <tr><td>Name</td><td>${agent.name}</td></tr>
          <tr><td>Role</td><td>${agent.role}</td></tr>
          <tr><td>Tier</td><td>${agent.tier}</td></tr>
          <tr><td>Department</td><td>${agent.department}</td></tr>
          <tr><td>Reports To</td><td>${agent.reportsTo ? AGENTS[agent.reportsTo].name : 'N/A'}</td></tr>
          <tr><td>Hire Date</td><td>${agent.hireDate}</td></tr>
          <tr><td>Status</td><td>${getAgentStatusLabel(agentId)}</td></tr>
          <tr><td>Location</td><td>${getLocationLabel(STATE.agentLocations[agentId])}</td></tr>
        </table>
      </div>
      
      <div class="profile-section">
        <h4>💼 Responsibilities</h4>
        <ul class="profile-list">
          ${agent.responsibilities.map(r => `<li>${r}</li>`).join('')}
        </ul>
      </div>
      
      <div class="profile-section">
        <h4>🎭 Personality & Work Style</h4>
        <p><strong>Personality:</strong> ${agent.personality}</p>
        <p><strong>Work Style:</strong> ${agent.workStyle}</p>
      </div>
      
      <div class="profile-section">
        <h4>📅 Meetings</h4>
        <ul class="profile-list">
          ${agent.meetings.map(m => `<li>${m}</li>`).join('')}
        </ul>
      </div>
      
      ${!agent.isHuman ? `
      <div class="profile-section">
        <h4>⚙️ Configuration</h4>
        <table class="profile-table">
          <tr><td>Provider</td><td>${config?.provider || agent.defaultProvider || 'Not set'}</td></tr>
          <tr><td>Model</td><td>${config?.model || agent.defaultModel || 'Not set'}</td></tr>
          <tr><td>Token Cap</td><td>${config?.tokenCap || agent.defaultTokenCap || 'Not set'}</td></tr>
          <tr><td>Configured</td><td>${config?.configured ? '✅ Yes' : '❌ No'}</td></tr>
        </table>
      </div>
      ` : ''}
      
      <div class="profile-section full-width">
        <h4>📜 Recent Activity</h4>
        ${recentActivity.length > 0 ? `
          <ul class="activity-list-small">
            ${recentActivity.map(a => `
              <li>
                <span class="activity-time">${formatTime(a.timestamp)}</span>
                <span class="activity-text">${a.message}</span>
              </li>
            `).join('')}
          </ul>
        ` : '<p class="muted">No recent activity</p>'}
      </div>
    </div>
  `;
  
  document.getElementById('employeeModal').classList.add('active');
}

// ===================
// MEETINGS TAB
// ===================
function initializeMeetingsTab() {
  refreshMeetingsTab();
}

function refreshMeetingsTab() {
  // Schedule
  const scheduleList = document.getElementById('scheduleList');
  const now = new Date();
  const currentHour = now.getHours();
  
  scheduleList.innerHTML = MEETING_HOURS.map(hour => {
    const isPast = hour < currentHour;
    const isCurrent = hour === currentHour && STATE.currentMeeting;
    const status = isCurrent ? 'In Progress' : (isPast ? 'Completed' : 'Scheduled');
    const statusClass = isCurrent ? 'current' : (isPast ? 'past' : 'future');
    
    return `
      <div class="schedule-item ${statusClass}">
        <div class="schedule-time">${hour}:00</div>
        <div class="schedule-info">
          <div class="schedule-title">Team Feature Planning</div>
          <div class="schedule-attendees">${BOTTOM_TIER_AGENTS.map(id => AGENTS[id].emoji).join(' ')}</div>
        </div>
        <div class="schedule-status">${status}</div>
      </div>
    `;
  }).join('');
  
  // Minutes
  const minutesList = document.getElementById('minutesList');
  if (STATE.meetingMinutes.length === 0) {
    minutesList.innerHTML = '<p class="muted">No meeting minutes yet</p>';
  } else {
    minutesList.innerHTML = STATE.meetingMinutes.slice(0, 10).map(m => `
      <div class="minutes-item">
        <div class="minutes-header">
          <span class="minutes-date">${formatDate(m.date)}</span>
          <span class="minutes-duration">${m.duration} min</span>
        </div>
        <div class="minutes-topic">${m.topic}</div>
        <div class="minutes-attendees">${m.attendees.map(id => AGENTS[id]?.emoji || '?').join(' ')}</div>
        <div class="minutes-proposals">
          ${m.proposals.length} proposal(s): ${m.proposals.map(p => `<span class="tag tag-${p.size}">${p.size}</span>`).join(' ')}
        </div>
      </div>
    `).join('');
  }
}

// ===================
// APPROVALS TAB
// ===================
function initializeApprovalsTab() {
  refreshApprovalsTab();
}

function refreshApprovalsTab() {
  const pendingList = document.getElementById('pendingApprovals');
  const historyList = document.getElementById('approvalHistory');
  
  if (STATE.pendingApprovals.length === 0) {
    pendingList.innerHTML = '<p class="muted">No pending approvals</p>';
  } else {
    pendingList.innerHTML = STATE.pendingApprovals.map(p => `
      <div class="approval-item" data-id="${p.id}">
        <div class="approval-header">
          <span class="tag tag-${p.size}">${p.size}</span>
          <span class="approval-author">${AGENTS[p.author]?.emoji} ${p.authorName}</span>
        </div>
        <div class="approval-title">${p.title}</div>
        <div class="approval-time">${formatTime(p.createdAt)}</div>
        <div class="approval-actions">
          <button class="btn btn-small btn-danger reject-btn" data-id="${p.id}">❌</button>
          <button class="btn btn-small btn-success approve-btn" data-id="${p.id}">✅</button>
          <button class="btn btn-small btn-secondary view-btn" data-id="${p.id}">👁️</button>
        </div>
      </div>
    `).join('');
    
    // Add handlers
    pendingList.querySelectorAll('.approve-btn').forEach(btn => {
      btn.addEventListener('click', () => handleApproval(parseInt(btn.dataset.id), true));
    });
    pendingList.querySelectorAll('.reject-btn').forEach(btn => {
      btn.addEventListener('click', () => handleApproval(parseInt(btn.dataset.id), false));
    });
    pendingList.querySelectorAll('.view-btn').forEach(btn => {
      btn.addEventListener('click', () => openApprovalModal(parseInt(btn.dataset.id)));
    });
  }
  
  // History
  const recentHistory = [...STATE.approvalHistory].slice(0, 20);
  if (recentHistory.length === 0) {
    historyList.innerHTML = '<p class="muted">No approval history</p>';
  } else {
    historyList.innerHTML = recentHistory.map(p => `
      <div class="approval-item resolved ${p.status}">
        <div class="approval-header">
          <span class="tag tag-${p.size}">${p.size}</span>
          <span class="approval-status-icon">${p.status === 'approved' || p.status === 'auto-approved' ? '✅' : '❌'}</span>
        </div>
        <div class="approval-title">${p.title}</div>
        <div class="approval-meta">
          ${p.status === 'auto-approved' ? 'Auto-approved' : `${p.status} by ${p.approver || 'Unknown'}`}
          • ${formatTime(p.resolvedAt)}
        </div>
      </div>
    `).join('');
  }
  
  updateApprovalBadge();
}

function handleApproval(id, approved) {
  const index = STATE.pendingApprovals.findIndex(p => p.id === id);
  if (index === -1) return;
  
  const proposal = STATE.pendingApprovals[index];
  
  // If large change, check if CEO approval needed
  if (proposal.size === 'large' && !proposal.johnApproved) {
    // John approves, escalate to CEO
    proposal.johnApproved = approved;
    proposal.johnApprovedAt = new Date().toISOString();
    
    if (!approved) {
      // John rejected
      proposal.status = 'rejected';
      proposal.resolved = true;
      proposal.resolvedAt = new Date().toISOString();
      proposal.approver = 'John (VP)';
      STATE.pendingApprovals.splice(index, 1);
      STATE.approvalHistory.unshift(proposal);
      logActivity('rejection', `John rejected: "${proposal.title}"`, ['john', proposal.author]);
      showToast('❌ Proposal rejected by VP', 'error');
    } else {
      // Escalate to CEO
      proposal.status = 'pending-ceo';
      logActivity('escalation', `"${proposal.title}" escalated to CEO for approval`, ['john', 'don']);
      showToast('📤 Escalated to CEO for final approval', 'info');
    }
  } else if (proposal.size === 'large' && proposal.johnApproved) {
    // CEO decision
    proposal.status = approved ? 'approved' : 'rejected';
    proposal.resolved = true;
    proposal.resolvedAt = new Date().toISOString();
    proposal.approver = 'Don (CEO)';
    STATE.pendingApprovals.splice(index, 1);
    STATE.approvalHistory.unshift(proposal);
    
    if (approved) {
      STATE.changesToday++;
      logActivity('approval', `CEO approved: "${proposal.title}"`, ['don', proposal.author]);
      showToast('✅ CEO approved!', 'success');
    } else {
      logActivity('rejection', `CEO rejected: "${proposal.title}"`, ['don', proposal.author]);
      showToast('❌ CEO rejected', 'error');
    }
  } else {
    // Medium change - John can approve
    proposal.status = approved ? 'approved' : 'rejected';
    proposal.resolved = true;
    proposal.resolvedAt = new Date().toISOString();
    proposal.approver = 'John (VP)';
    STATE.pendingApprovals.splice(index, 1);
    STATE.approvalHistory.unshift(proposal);
    
    if (approved) {
      STATE.changesToday++;
      logActivity('approval', `VP approved: "${proposal.title}"`, ['john', proposal.author]);
      showToast('✅ Approved!', 'success');
    } else {
      logActivity('rejection', `VP rejected: "${proposal.title}"`, ['john', proposal.author]);
      showToast('❌ Rejected', 'error');
    }
  }
  
  saveState();
  refreshApprovalsTab();
  updateQuickStats();
}

function openApprovalModal(id) {
  const proposal = STATE.pendingApprovals.find(p => p.id === id);
  if (!proposal) return;
  
  document.getElementById('approvalModalTitle').textContent = 'Review Proposal';
  document.getElementById('approvalModalBody').innerHTML = `
    <div class="proposal-detail">
      <div class="proposal-meta">
        <span class="tag tag-${proposal.size}">${proposal.size.toUpperCase()}</span>
        ${proposal.johnApproved ? '<span class="tag tag-escalated">Escalated to CEO</span>' : ''}
      </div>
      <h3>${proposal.title}</h3>
      <p class="proposal-author">Submitted by ${AGENTS[proposal.author]?.emoji} ${proposal.authorName}</p>
      <p class="proposal-time">${formatDate(proposal.createdAt)}</p>
      <div class="proposal-description">${proposal.description}</div>
      <div class="proposal-requirements">
        <h4>Approval Requirements:</h4>
        <p>${CHANGE_SIZES[proposal.size].description}</p>
        ${proposal.size === 'large' ? '<p class="warning">⚠️ Requires VP approval, then CEO approval</p>' : ''}
        ${proposal.size === 'medium' ? '<p>Requires VP approval</p>' : ''}
      </div>
    </div>
  `;
  
  // Configure buttons
  const approveBtn = document.getElementById('approveBtn');
  const rejectBtn = document.getElementById('rejectBtn');
  
  approveBtn.onclick = () => {
    handleApproval(id, true);
    closeApprovalModal();
  };
  rejectBtn.onclick = () => {
    handleApproval(id, false);
    closeApprovalModal();
  };
  
  document.getElementById('approvalModal').classList.add('active');
}

function closeApprovalModal() {
  document.getElementById('approvalModal').classList.remove('active');
}

function updateApprovalBadge() {
  const count = STATE.pendingApprovals.length;
  const badge = document.getElementById('approvalBadge');
  badge.textContent = count;
  badge.style.display = count > 0 ? 'inline' : 'none';
}

// ===================
// ACTIVITY TAB
// ===================
function refreshActivityTab() {
  const feed = document.getElementById('activityFeed');
  
  if (STATE.activityLog.length === 0) {
    feed.innerHTML = '<p class="muted">No activity yet</p>';
    return;
  }
  
  feed.innerHTML = STATE.activityLog.slice(0, 50).map(a => `
    <div class="activity-item activity-${a.type}">
      <div class="activity-icon">${getActivityIcon(a.type)}</div>
      <div class="activity-content">
        <div class="activity-message">${a.message}</div>
        <div class="activity-meta">
          ${a.agents?.map(id => AGENTS[id]?.emoji || '?').join(' ') || ''}
          • ${formatTime(a.timestamp)}
        </div>
      </div>
    </div>
  `).join('');
}

function logActivity(type, message, agents = []) {
  STATE.activityLog.unshift({
    id: Date.now(),
    type,
    message,
    agents,
    timestamp: new Date().toISOString()
  });
  
  // Keep only last 100
  STATE.activityLog = STATE.activityLog.slice(0, 100);
  saveState();
  
  if (document.getElementById('tab-activity').classList.contains('active')) {
    refreshActivityTab();
  }
}

function getActivityIcon(type) {
  const icons = {
    meeting: '📅',
    proposal: '📋',
    approval: '✅',
    rejection: '❌',
    escalation: '📤',
    movement: '🚶',
    config: '⚙️',
    system: '💻'
  };
  return icons[type] || '📌';
}

// ===================
// QUICK STATS
// ===================
function updateQuickStats() {
  const online = Object.keys(AGENTS).filter(id => 
    AGENTS[id].isHuman || STATE.configs[id]?.configured
  ).length;
  
  document.getElementById('statOnline').textContent = online;
  document.getElementById('statMeetings').textContent = STATE.meetingsToday;
  document.getElementById('statPending').textContent = STATE.pendingApprovals.length;
  document.getElementById('statChanges').textContent = STATE.changesToday;
}

// ===================
// CONFIG MODAL
// ===================
const MODEL_SUGGESTIONS = {
  ollama: ['llama3.2:latest', 'llama3.1:8b', 'mistral:latest', 'qwen2.5:latest'],
  openrouter: ['openai/codex-5.2', 'openai/gpt-4o-mini', 'anthropic/claude-3-haiku'],
  openclaw_default: ['default', 'anthropic/claude-opus-4-6']
};

let currentConfigAgent = null;

function initializeDesks() {
  document.querySelectorAll('.desk').forEach(desk => {
    desk.addEventListener('click', () => {
      const agentId = desk.dataset.agent;
      if (agentId && !AGENTS[agentId].isHuman) {
        openConfigModal(agentId);
      }
    });
  });
}

function openConfigModal(agentId) {
  currentConfigAgent = agentId;
  const agent = AGENTS[agentId];
  const config = STATE.configs[agentId] || {};

  document.getElementById('modalTitle').textContent = `${agent.emoji} Configure ${agent.name}`;
  document.getElementById('agentInfo').innerHTML = `
    <p><strong>Role:</strong> ${agent.role}</p>
    <p><strong>Tier:</strong> ${agent.tier}</p>
    <p>${agent.description}</p>
  `;

  document.getElementById('provider').value = config.provider || agent.defaultProvider;
  document.getElementById('model').value = config.model || agent.defaultModel;
  document.getElementById('apiKey').value = config.apiKey || '';
  document.getElementById('tokenCap').value = config.tokenCap || agent.defaultTokenCap;

  handleProviderChange();
  document.getElementById('testResult').style.display = 'none';
  document.getElementById('configModal').classList.add('active');
}

function closeConfigModal() {
  document.getElementById('configModal').classList.remove('active');
  currentConfigAgent = null;
}

function handleProviderChange() {
  const provider = document.getElementById('provider').value;
  const suggestions = MODEL_SUGGESTIONS[provider] || [];
  
  const suggestionsEl = document.getElementById('modelSuggestions');
  suggestionsEl.innerHTML = suggestions.map(m => 
    `<span class="model-suggestion" data-model="${m}">${m}</span>`
  ).join('');
  
  suggestionsEl.querySelectorAll('.model-suggestion').forEach(el => {
    el.addEventListener('click', () => {
      document.getElementById('model').value = el.dataset.model;
    });
  });
  
  // Show/hide API key
  const apiKeyGroup = document.getElementById('apiKeyGroup');
  if (provider === 'openclaw_default') {
    apiKeyGroup.style.display = 'none';
  } else {
    apiKeyGroup.style.display = 'block';
  }
}

function handleConfigSubmit(e) {
  e.preventDefault();
  if (!currentConfigAgent) return;

  const config = {
    provider: document.getElementById('provider').value,
    model: document.getElementById('model').value,
    apiKey: document.getElementById('apiKey').value,
    tokenCap: parseInt(document.getElementById('tokenCap').value) || AGENTS[currentConfigAgent].defaultTokenCap,
    configured: true,
    lastUpdated: new Date().toISOString()
  };

  STATE.configs[currentConfigAgent] = config;
  saveState();
  updateAgentStatus(currentConfigAgent);
  updateQuickStats();
  logActivity('config', `${AGENTS[currentConfigAgent].name} configured`, [currentConfigAgent]);
  showToast(`${AGENTS[currentConfigAgent].name} configured!`, 'success');
  closeConfigModal();
  refreshEmployeesTab();
}

function updateAgentStatus(agentId) {
  const config = STATE.configs[agentId];
  const statusEl = document.getElementById(`status-${agentId}`);
  const modelEl = document.getElementById(`model-${agentId}`);

  if (statusEl) {
    if (config?.configured) {
      statusEl.className = 'status-badge status-configured';
      statusEl.textContent = '✓ Online';
    } else {
      statusEl.className = 'status-badge status-unconfigured';
      statusEl.textContent = '⚙️ Configure';
    }
  }

  if (modelEl && config?.model) {
    modelEl.textContent = config.model;
  }
}

function updateAllStatuses() {
  Object.keys(AGENTS).forEach(agentId => {
    if (!AGENTS[agentId].isHuman) {
      updateAgentStatus(agentId);
    }
    updateAgentLocationDisplay(agentId);
  });
  updateBreakRoom();
  updateMeetingDisplay();
}

// ===================
// EXPORT/IMPORT
// ===================
function exportConfig() {
  const exportData = {
    version: '2.0.0',
    exportedAt: new Date().toISOString(),
    configs: STATE.configs,
    approvals: STATE.pendingApprovals,
    history: STATE.approvalHistory,
    activity: STATE.activityLog.slice(0, 50)
  };

  const includeKeys = confirm('Include API keys?\n\nYES = Full backup\nNO = Safe to share');
  if (!includeKeys) {
    Object.values(exportData.configs).forEach(c => {
      if (c.apiKey) c.apiKey = '***REDACTED***';
    });
  }

  const blob = new Blob([JSON.stringify(exportData, null, 2)], { type: 'application/json' });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = `leanops-office-${new Date().toISOString().split('T')[0]}.json`;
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
            if (config.apiKey === '***REDACTED***' && STATE.configs[id]?.apiKey) {
              config.apiKey = STATE.configs[id].apiKey;
            }
            STATE.configs[id] = config;
          }
        });
      }
      saveState();
      updateAllStatuses();
      refreshEmployeesTab();
      showToast('Imported!', 'success');
    } catch (err) {
      showToast('Import failed: ' + err.message, 'error');
    }
  };
  reader.readAsText(file);
  e.target.value = '';
}

// ===================
// EVENT LISTENERS
// ===================
function setupEventListeners() {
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
  
  // Employee modal
  document.getElementById('closeEmployeeModal').addEventListener('click', () => {
    document.getElementById('employeeModal').classList.remove('active');
  });
  document.getElementById('employeeModal').addEventListener('click', (e) => {
    if (e.target.id === 'employeeModal') {
      document.getElementById('employeeModal').classList.remove('active');
    }
  });
  
  // Approval modal
  document.getElementById('closeApprovalModal').addEventListener('click', closeApprovalModal);
  document.getElementById('approvalModal').addEventListener('click', (e) => {
    if (e.target.id === 'approvalModal') closeApprovalModal();
  });
  
  // Export/Import
  document.getElementById('exportBtn').addEventListener('click', exportConfig);
  document.getElementById('importBtn').addEventListener('click', () => {
    document.getElementById('importFile').click();
  });
  document.getElementById('importFile').addEventListener('change', importConfig);
  
  // Keyboard
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') {
      closeConfigModal();
      document.getElementById('employeeModal').classList.remove('active');
      closeApprovalModal();
    }
  });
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
  const date = new Date(isoString);
  return date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
}

function formatDate(isoString) {
  if (!isoString) return '--';
  const date = new Date(isoString);
  return date.toLocaleDateString() + ' ' + date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
}

// Debug helpers
window.debugState = () => console.log(STATE);
window.triggerMeeting = () => startTeamMeeting();
window.endMeeting = () => endTeamMeeting();
