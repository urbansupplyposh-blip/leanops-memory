// LeanOps Pixel Office - Animated Agent System
// =============================================

// ===================
// OFFICE LAYOUT CONFIG
// ===================
const OFFICE_CONFIG = {
  width: 640,
  height: 480,
  tileSize: 32,
  gridWidth: 20,
  gridHeight: 15,
  
  // Animation speeds
  moveSpeed: 2, // pixels per frame
  frameRate: 60,
  
  // Colors (pixel art palette)
  colors: {
    floor: '#3d3846',
    floorLight: '#4a4458',
    wall: '#1a1a2e',
    wallTop: '#2d2d44',
    desk: '#8b4513',
    deskTop: '#a0522d',
    chair: '#4a4458',
    plant: '#2d5a27',
    carpet: '#4a3728',
    meetingTable: '#654321',
    coffeeCounter: '#5d4037'
  }
};

// ===================
// ROOM DEFINITIONS
// ===================
const ROOMS = {
  ceoOffice: {
    name: 'CEO Office',
    x: 0, y: 0,
    width: 6, height: 5,
    type: 'office',
    restricted: true
  },
  vpOffice: {
    name: 'VP Office', 
    x: 7, y: 0,
    width: 5, height: 5,
    type: 'office',
    restricted: false
  },
  teamFloor: {
    name: 'Team Floor',
    x: 0, y: 6,
    width: 12, height: 9,
    type: 'open',
    restricted: false
  },
  meetingRoom: {
    name: 'Meeting Room',
    x: 13, y: 0,
    width: 7, height: 7,
    type: 'meeting',
    restricted: false
  },
  breakRoom: {
    name: 'Break Room',
    x: 13, y: 8,
    width: 7, height: 7,
    type: 'break',
    restricted: false
  }
};

// ===================
// DESK POSITIONS (grid coordinates)
// ===================
const DESK_POSITIONS = {
  don: { room: 'ceoOffice', x: 2, y: 2, facing: 'down' },
  john: { room: 'vpOffice', x: 9, y: 2, facing: 'down' },
  bobby: { room: 'teamFloor', x: 2, y: 8, facing: 'right' },
  maria: { room: 'teamFloor', x: 5, y: 8, facing: 'right' },
  tim: { room: 'teamFloor', x: 8, y: 8, facing: 'right' }
};

// ===================
// LOCATION WAYPOINTS
// ===================
const WAYPOINTS = {
  meeting_table: { x: 16, y: 3 },
  meeting_seat_1: { x: 14, y: 2 },
  meeting_seat_2: { x: 18, y: 2 },
  meeting_seat_3: { x: 14, y: 4 },
  meeting_seat_4: { x: 18, y: 4 },
  break_coffee: { x: 16, y: 11 },
  break_couch: { x: 15, y: 13 },
  hallway_main: { x: 6, y: 5 },
  vp_visitor: { x: 8, y: 3 },
  ceo_visitor: { x: 3, y: 3 }
};

// ===================
// AGENT SPRITE CLASS
// ===================
class AgentSprite {
  constructor(id, config) {
    this.id = id;
    this.name = config.name;
    this.emoji = config.emoji;
    this.role = config.role;
    this.color = config.color || this.generateColor();
    
    // Position (in pixels)
    const deskPos = DESK_POSITIONS[id];
    this.x = deskPos.x * OFFICE_CONFIG.tileSize;
    this.y = deskPos.y * OFFICE_CONFIG.tileSize;
    this.targetX = this.x;
    this.targetY = this.y;
    
    // State
    this.location = 'desk';
    this.isMoving = false;
    this.path = [];
    this.facing = deskPos.facing || 'down';
    this.animFrame = 0;
    this.animTimer = 0;
    
    // Status
    this.status = config.isHuman ? 'human' : 'offline';
    this.currentTask = null;
    this.bubble = null;
    this.bubbleTimer = 0;
  }
  
  generateColor() {
    const colors = ['#e74c3c', '#3498db', '#2ecc71', '#f39c12', '#9b59b6', '#1abc9c'];
    return colors[Math.floor(Math.random() * colors.length)];
  }
  
  moveTo(targetLocation, callback) {
    let targetPos;
    
    if (targetLocation === 'desk') {
      const deskPos = DESK_POSITIONS[this.id];
      targetPos = { x: deskPos.x * OFFICE_CONFIG.tileSize, y: deskPos.y * OFFICE_CONFIG.tileSize };
    } else if (WAYPOINTS[targetLocation]) {
      const wp = WAYPOINTS[targetLocation];
      targetPos = { x: wp.x * OFFICE_CONFIG.tileSize, y: wp.y * OFFICE_CONFIG.tileSize };
    } else {
      return;
    }
    
    this.targetX = targetPos.x;
    this.targetY = targetPos.y;
    this.isMoving = true;
    this.location = targetLocation;
    this.moveCallback = callback;
    
    // Calculate path (simple direct movement for now)
    this.calculatePath();
  }
  
  calculatePath() {
    // Simple pathfinding - direct route with one waypoint through hallway
    this.path = [];
    
    const startRoom = this.getCurrentRoom();
    const endRoom = this.getTargetRoom();
    
    // If changing rooms, go through hallway
    if (startRoom !== endRoom) {
      this.path.push({
        x: WAYPOINTS.hallway_main.x * OFFICE_CONFIG.tileSize,
        y: WAYPOINTS.hallway_main.y * OFFICE_CONFIG.tileSize
      });
    }
    
    this.path.push({ x: this.targetX, y: this.targetY });
  }
  
  getCurrentRoom() {
    const tileX = Math.floor(this.x / OFFICE_CONFIG.tileSize);
    const tileY = Math.floor(this.y / OFFICE_CONFIG.tileSize);
    
    for (const [name, room] of Object.entries(ROOMS)) {
      if (tileX >= room.x && tileX < room.x + room.width &&
          tileY >= room.y && tileY < room.y + room.height) {
        return name;
      }
    }
    return 'hallway';
  }
  
  getTargetRoom() {
    const tileX = Math.floor(this.targetX / OFFICE_CONFIG.tileSize);
    const tileY = Math.floor(this.targetY / OFFICE_CONFIG.tileSize);
    
    for (const [name, room] of Object.entries(ROOMS)) {
      if (tileX >= room.x && tileX < room.x + room.width &&
          tileY >= room.y && tileY < room.y + room.height) {
        return name;
      }
    }
    return 'hallway';
  }
  
  update() {
    if (!this.isMoving || this.path.length === 0) {
      this.animTimer = 0;
      return;
    }
    
    const target = this.path[0];
    const dx = target.x - this.x;
    const dy = target.y - this.y;
    const dist = Math.sqrt(dx * dx + dy * dy);
    
    if (dist < OFFICE_CONFIG.moveSpeed) {
      this.x = target.x;
      this.y = target.y;
      this.path.shift();
      
      if (this.path.length === 0) {
        this.isMoving = false;
        if (this.moveCallback) {
          this.moveCallback();
          this.moveCallback = null;
        }
      }
    } else {
      const vx = (dx / dist) * OFFICE_CONFIG.moveSpeed;
      const vy = (dy / dist) * OFFICE_CONFIG.moveSpeed;
      this.x += vx;
      this.y += vy;
      
      // Update facing direction
      if (Math.abs(vx) > Math.abs(vy)) {
        this.facing = vx > 0 ? 'right' : 'left';
      } else {
        this.facing = vy > 0 ? 'down' : 'up';
      }
    }
    
    // Animation
    this.animTimer++;
    if (this.animTimer >= 10) {
      this.animFrame = (this.animFrame + 1) % 4;
      this.animTimer = 0;
    }
  }
  
  showBubble(text, duration = 3000) {
    this.bubble = text;
    this.bubbleTimer = duration;
  }
  
  updateBubble(deltaMs) {
    if (this.bubbleTimer > 0) {
      this.bubbleTimer -= deltaMs;
      if (this.bubbleTimer <= 0) {
        this.bubble = null;
      }
    }
  }
  
  render(ctx) {
    const size = OFFICE_CONFIG.tileSize;
    
    // Shadow
    ctx.fillStyle = 'rgba(0,0,0,0.3)';
    ctx.beginPath();
    ctx.ellipse(this.x + size/2, this.y + size - 4, size/3, size/6, 0, 0, Math.PI * 2);
    ctx.fill();
    
    // Body
    const bodyBob = this.isMoving ? Math.sin(this.animTimer * 0.5) * 2 : 0;
    
    // Draw pixel character
    this.drawPixelCharacter(ctx, this.x, this.y + bodyBob, size);
    
    // Name tag
    ctx.fillStyle = 'rgba(0,0,0,0.7)';
    ctx.fillRect(this.x - 10, this.y - 18, size + 20, 14);
    ctx.fillStyle = '#fff';
    ctx.font = '10px monospace';
    ctx.textAlign = 'center';
    ctx.fillText(this.name, this.x + size/2, this.y - 8);
    
    // Status indicator
    const statusColors = {
      online: '#2ecc71',
      offline: '#95a5a6',
      busy: '#e74c3c',
      human: '#f39c12'
    };
    ctx.fillStyle = statusColors[this.status] || '#95a5a6';
    ctx.beginPath();
    ctx.arc(this.x + size - 4, this.y - 12, 4, 0, Math.PI * 2);
    ctx.fill();
    
    // Speech bubble
    if (this.bubble) {
      this.renderBubble(ctx);
    }
  }
  
  drawPixelCharacter(ctx, x, y, size) {
    const s = size / 8; // pixel size
    
    // Head
    ctx.fillStyle = '#ffd5c8';
    ctx.fillRect(x + s*2, y + s*1, s*4, s*3);
    
    // Hair/hat based on character
    ctx.fillStyle = this.color;
    ctx.fillRect(x + s*2, y + s*0.5, s*4, s*1.5);
    
    // Eyes
    ctx.fillStyle = '#333';
    ctx.fillRect(x + s*3, y + s*2, s*1, s*1);
    ctx.fillRect(x + s*4.5, y + s*2, s*1, s*1);
    
    // Body
    ctx.fillStyle = this.color;
    ctx.fillRect(x + s*1.5, y + s*4, s*5, s*3);
    
    // Legs (animated)
    const legOffset = this.isMoving ? (this.animFrame % 2) * s : 0;
    ctx.fillStyle = '#333';
    ctx.fillRect(x + s*2, y + s*7, s*1.5, s*1);
    ctx.fillRect(x + s*4.5 - legOffset, y + s*7, s*1.5, s*1);
  }
  
  renderBubble(ctx) {
    const bubbleX = this.x + OFFICE_CONFIG.tileSize/2;
    const bubbleY = this.y - 35;
    
    ctx.fillStyle = 'white';
    ctx.strokeStyle = '#333';
    ctx.lineWidth = 2;
    
    // Bubble
    const textWidth = ctx.measureText(this.bubble).width;
    const padding = 8;
    const width = Math.max(textWidth + padding * 2, 40);
    
    ctx.beginPath();
    ctx.roundRect(bubbleX - width/2, bubbleY - 10, width, 20, 5);
    ctx.fill();
    ctx.stroke();
    
    // Pointer
    ctx.fillStyle = 'white';
    ctx.beginPath();
    ctx.moveTo(bubbleX - 5, bubbleY + 10);
    ctx.lineTo(bubbleX, bubbleY + 18);
    ctx.lineTo(bubbleX + 5, bubbleY + 10);
    ctx.fill();
    
    // Text
    ctx.fillStyle = '#333';
    ctx.font = '10px monospace';
    ctx.textAlign = 'center';
    ctx.fillText(this.bubble, bubbleX, bubbleY + 3);
  }
}

// ===================
// PIXEL OFFICE CLASS
// ===================
class PixelOffice {
  constructor(canvasId) {
    this.canvas = document.getElementById(canvasId);
    this.ctx = this.canvas.getContext('2d');
    this.canvas.width = OFFICE_CONFIG.width;
    this.canvas.height = OFFICE_CONFIG.height;
    
    this.agents = {};
    this.lastTime = 0;
    this.running = false;
    
    // Click handling
    this.canvas.addEventListener('click', (e) => this.handleClick(e));
    
    // Tooltip
    this.hoveredAgent = null;
    this.canvas.addEventListener('mousemove', (e) => this.handleMouseMove(e));
  }
  
  initAgents(agentConfigs) {
    for (const [id, config] of Object.entries(agentConfigs)) {
      if (DESK_POSITIONS[id]) {
        this.agents[id] = new AgentSprite(id, config);
      }
    }
  }
  
  start() {
    this.running = true;
    this.lastTime = performance.now();
    this.gameLoop();
  }
  
  stop() {
    this.running = false;
  }
  
  gameLoop() {
    if (!this.running) return;
    
    const now = performance.now();
    const delta = now - this.lastTime;
    this.lastTime = now;
    
    this.update(delta);
    this.render();
    
    requestAnimationFrame(() => this.gameLoop());
  }
  
  update(deltaMs) {
    for (const agent of Object.values(this.agents)) {
      agent.update();
      agent.updateBubble(deltaMs);
    }
  }
  
  render() {
    const ctx = this.ctx;
    const ts = OFFICE_CONFIG.tileSize;
    
    // Clear
    ctx.fillStyle = OFFICE_CONFIG.colors.wall;
    ctx.fillRect(0, 0, OFFICE_CONFIG.width, OFFICE_CONFIG.height);
    
    // Draw rooms
    this.drawRooms(ctx);
    
    // Draw furniture
    this.drawFurniture(ctx);
    
    // Draw agents (sorted by Y for depth)
    const sortedAgents = Object.values(this.agents).sort((a, b) => a.y - b.y);
    for (const agent of sortedAgents) {
      agent.render(ctx);
    }
    
    // Draw room labels
    this.drawLabels(ctx);
  }
  
  drawRooms(ctx) {
    const ts = OFFICE_CONFIG.tileSize;
    
    for (const [name, room] of Object.entries(ROOMS)) {
      const x = room.x * ts;
      const y = room.y * ts;
      const w = room.width * ts;
      const h = room.height * ts;
      
      // Floor
      if (room.type === 'meeting') {
        ctx.fillStyle = '#4a4458';
      } else if (room.type === 'break') {
        ctx.fillStyle = '#3d5a3d';
      } else if (room.type === 'office' && room.restricted) {
        ctx.fillStyle = '#4a3d3d';
      } else {
        ctx.fillStyle = OFFICE_CONFIG.colors.floor;
      }
      ctx.fillRect(x, y, w, h);
      
      // Floor pattern (checkerboard)
      ctx.fillStyle = 'rgba(255,255,255,0.03)';
      for (let gx = 0; gx < room.width; gx++) {
        for (let gy = 0; gy < room.height; gy++) {
          if ((gx + gy) % 2 === 0) {
            ctx.fillRect(x + gx * ts, y + gy * ts, ts, ts);
          }
        }
      }
      
      // Walls
      ctx.strokeStyle = '#555';
      ctx.lineWidth = 3;
      ctx.strokeRect(x + 1, y + 1, w - 2, h - 2);
    }
  }
  
  drawFurniture(ctx) {
    const ts = OFFICE_CONFIG.tileSize;
    
    // Draw desks
    for (const [agentId, pos] of Object.entries(DESK_POSITIONS)) {
      this.drawDesk(ctx, pos.x * ts, pos.y * ts, pos.facing);
    }
    
    // Meeting room table
    this.drawMeetingTable(ctx, 14 * ts, 2 * ts, 5 * ts, 3 * ts);
    
    // Break room
    this.drawCoffeeMachine(ctx, 15 * ts, 10 * ts);
    this.drawCouch(ctx, 14 * ts, 13 * ts);
    
    // Plants
    this.drawPlant(ctx, 0 * ts, 5 * ts);
    this.drawPlant(ctx, 12 * ts, 0 * ts);
    this.drawPlant(ctx, 12 * ts, 7 * ts);
    this.drawPlant(ctx, 19 * ts, 7 * ts);
  }
  
  drawDesk(ctx, x, y, facing) {
    const ts = OFFICE_CONFIG.tileSize;
    
    // Desk surface
    ctx.fillStyle = OFFICE_CONFIG.colors.desk;
    ctx.fillRect(x - 8, y + ts - 12, ts + 16, 16);
    
    // Desk top
    ctx.fillStyle = OFFICE_CONFIG.colors.deskTop;
    ctx.fillRect(x - 8, y + ts - 16, ts + 16, 6);
    
    // Computer
    ctx.fillStyle = '#333';
    ctx.fillRect(x + 8, y + ts - 24, 16, 12);
    ctx.fillStyle = '#4a90d9';
    ctx.fillRect(x + 10, y + ts - 22, 12, 8);
    
    // Chair
    ctx.fillStyle = OFFICE_CONFIG.colors.chair;
    const chairOffset = facing === 'down' ? ts : -ts/2;
    ctx.fillRect(x + 8, y + chairOffset, ts - 16, 12);
  }
  
  drawMeetingTable(ctx, x, y, w, h) {
    ctx.fillStyle = OFFICE_CONFIG.colors.meetingTable;
    ctx.fillRect(x, y, w, h);
    ctx.fillStyle = '#7a5c3d';
    ctx.fillRect(x + 4, y + 4, w - 8, h - 8);
    
    // Chairs
    ctx.fillStyle = OFFICE_CONFIG.colors.chair;
    // Left side
    ctx.fillRect(x - 12, y + 8, 10, 16);
    ctx.fillRect(x - 12, y + h - 24, 10, 16);
    // Right side
    ctx.fillRect(x + w + 2, y + 8, 10, 16);
    ctx.fillRect(x + w + 2, y + h - 24, 10, 16);
  }
  
  drawCoffeeMachine(ctx, x, y) {
    ctx.fillStyle = OFFICE_CONFIG.colors.coffeeCounter;
    ctx.fillRect(x, y, 64, 32);
    
    // Machine
    ctx.fillStyle = '#666';
    ctx.fillRect(x + 20, y - 16, 24, 20);
    ctx.fillStyle = '#f39c12';
    ctx.fillRect(x + 24, y - 12, 8, 8);
  }
  
  drawCouch(ctx, x, y) {
    ctx.fillStyle = '#6b5b4f';
    ctx.fillRect(x, y, 80, 32);
    ctx.fillStyle = '#8b7b6f';
    ctx.fillRect(x + 4, y + 4, 72, 20);
  }
  
  drawPlant(ctx, x, y) {
    ctx.fillStyle = '#5d4037';
    ctx.fillRect(x + 8, y + 16, 16, 12);
    ctx.fillStyle = OFFICE_CONFIG.colors.plant;
    ctx.beginPath();
    ctx.arc(x + 16, y + 12, 14, 0, Math.PI * 2);
    ctx.fill();
  }
  
  drawLabels(ctx) {
    ctx.font = 'bold 11px monospace';
    ctx.textAlign = 'left';
    
    for (const [name, room] of Object.entries(ROOMS)) {
      ctx.fillStyle = 'rgba(255,255,255,0.6)';
      ctx.fillText(room.name, room.x * OFFICE_CONFIG.tileSize + 6, room.y * OFFICE_CONFIG.tileSize + 14);
    }
  }
  
  handleClick(e) {
    const rect = this.canvas.getBoundingClientRect();
    const x = e.clientX - rect.left;
    const y = e.clientY - rect.top;
    
    // Check if clicked on agent
    for (const [id, agent] of Object.entries(this.agents)) {
      const dx = x - (agent.x + OFFICE_CONFIG.tileSize/2);
      const dy = y - (agent.y + OFFICE_CONFIG.tileSize/2);
      if (dx * dx + dy * dy < OFFICE_CONFIG.tileSize * OFFICE_CONFIG.tileSize) {
        this.onAgentClick(id, agent);
        return;
      }
    }
    
    // Check if clicked on room
    const tileX = Math.floor(x / OFFICE_CONFIG.tileSize);
    const tileY = Math.floor(y / OFFICE_CONFIG.tileSize);
    for (const [name, room] of Object.entries(ROOMS)) {
      if (tileX >= room.x && tileX < room.x + room.width &&
          tileY >= room.y && tileY < room.y + room.height) {
        this.onRoomClick(name, room);
        return;
      }
    }
  }
  
  handleMouseMove(e) {
    const rect = this.canvas.getBoundingClientRect();
    const x = e.clientX - rect.left;
    const y = e.clientY - rect.top;
    
    this.hoveredAgent = null;
    for (const [id, agent] of Object.entries(this.agents)) {
      const dx = x - (agent.x + OFFICE_CONFIG.tileSize/2);
      const dy = y - (agent.y + OFFICE_CONFIG.tileSize/2);
      if (dx * dx + dy * dy < OFFICE_CONFIG.tileSize * OFFICE_CONFIG.tileSize) {
        this.hoveredAgent = agent;
        this.canvas.style.cursor = 'pointer';
        return;
      }
    }
    this.canvas.style.cursor = 'default';
  }
  
  // Event hooks (override these)
  onAgentClick(id, agent) {
    console.log('Agent clicked:', id);
  }
  
  onRoomClick(name, room) {
    console.log('Room clicked:', name);
  }
  
  // Public API
  moveAgent(agentId, location, callback) {
    const agent = this.agents[agentId];
    if (agent) {
      agent.moveTo(location, callback);
    }
  }
  
  setAgentStatus(agentId, status) {
    const agent = this.agents[agentId];
    if (agent) {
      agent.status = status;
    }
  }
  
  showAgentBubble(agentId, text, duration) {
    const agent = this.agents[agentId];
    if (agent) {
      agent.showBubble(text, duration);
    }
  }
  
  getAgentLocation(agentId) {
    const agent = this.agents[agentId];
    return agent ? agent.location : null;
  }
}

// Export for module use
if (typeof module !== 'undefined' && module.exports) {
  module.exports = { PixelOffice, AgentSprite, OFFICE_CONFIG, ROOMS, DESK_POSITIONS, WAYPOINTS };
}
