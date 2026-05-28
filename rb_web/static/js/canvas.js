import { $ } from './core.js';

export class CanvasManager {
  constructor(wsManager) {
    this.wsManager = wsManager;
    const canvas = $('paint');
    this.ctx = canvas.getContext('2d');
    this.width = canvas.width;
    this.height = canvas.height;
    this.drawing = false;
    this.last = null;
    this.lastRemote = null;
    this.isSyncing = false;
    this.pendingSync = null;
    this.lastDrawSentAt = 0;
    
    // Register handler for incoming WS messages
    this.wsManager.onMessage((data) => this.handleWsMessage(data));
    
    this.setupEvents();
  }
  
  handleWsMessage(data) {
    if (data.type === 'canvas_history') {
      this.replayHistory(data.commands);
    } else if (data.type === 'draw' || data.type === 'clear') {
      // Remote draw/clear command - replay it
      if (!this.drawing) {
        this.replayHistory([data]);
      }
    }
  }

  clear(color = '#ffffff', send = true) {
    this.ctx.fillStyle = color;
    this.ctx.fillRect(0, 0, this.width, this.height);
    this.lastRemote = null;
    if (send) this.wsManager?.send({ type: 'clear', color });
  }

  drawLine(x0, y0, x1, y1, color, size) {
    this.ctx.strokeStyle = color;
    this.ctx.lineWidth = size * 2;
    this.ctx.lineCap = 'round';
    this.ctx.beginPath();
    this.ctx.moveTo(x0, y0);
    this.ctx.lineTo(x1, y1);
    this.ctx.stroke();
  }

  replayHistory(commands) {
    if (this.isSyncing) { this.pendingSync = commands; return; }
    this.isSyncing = true;
    try {
      const temp = (this.drawing && this.last) ? this.ctx.getImageData(0, 0, this.width, this.height) : null;
      this.ctx.clearRect(0, 0, this.width, this.height);
      for (const cmd of commands) {
        if (cmd.type === 'clear') {
          this.ctx.fillStyle = cmd.color;
          this.ctx.fillRect(0, 0, this.width, this.height);
          $('background').value = cmd.color;
        } else if (cmd.type === 'draw') {
          this.drawLine(cmd.x0, cmd.y0, cmd.x1, cmd.y1, cmd.color, cmd.size);
        }
      }
      if (temp) this.ctx.putImageData(temp, 0, 0);
      this.lastRemote = null;
    } finally {
      this.isSyncing = false;
      if (this.pendingSync && !this.drawing) {
        const sync = this.pendingSync; this.pendingSync = null;
        this.replayHistory(sync);
      }
    }
  }

  sendDraw(from, to, force = false) {
    const now = performance.now();
    if (!force && now - this.lastDrawSentAt < 45) return;
    this.wsManager?.send({
      type: 'draw', x0: from.x, y0: from.y, x1: to.x, y1: to.y,
      color: $('paintColor').value, size: +$('brush').value
    });
    this.lastDrawSentAt = now;
    this.lastRemote = { ...to };
  }

  getPoint(ev) {
    const rect = $('paint').getBoundingClientRect();
    const p = ev.touches ? ev.touches[0] : ev;
    return {
      x: Math.round((p.clientX - rect.left) * this.width / rect.width),
      y: Math.round((p.clientY - rect.top) * this.height / rect.height)
    };
  }

  setupEvents() {
    const canvas = $('paint');
    const start = (ev) => { ev.preventDefault(); this.drawing = true; this.last = this.getPoint(ev); this.lastRemote = { ...this.last }; };
    const move = (ev) => {
      if (!this.drawing) return;
      ev.preventDefault();
      const p = this.getPoint(ev);
      this.drawLine(this.last.x, this.last.y, p.x, p.y, $('paintColor').value, +$('brush').value);
      this.sendDraw(this.lastRemote || this.last, p, false);
      this.last = p;
    };
    const end = () => {
      if (this.drawing && this.lastRemote && this.last) this.sendDraw(this.lastRemote, this.last, true);
      this.drawing = false; this.last = null; this.lastRemote = null;
      if (this.pendingSync) { const s = this.pendingSync; this.pendingSync = null; this.replayHistory(s); }
    };
    canvas.addEventListener('mousedown', start);
    canvas.addEventListener('mousemove', move);
    window.addEventListener('mouseup', end);
    canvas.addEventListener('touchstart', start, { passive: false });
    canvas.addEventListener('touchmove', move, { passive: false });
    window.addEventListener('touchend', end);
  }
}