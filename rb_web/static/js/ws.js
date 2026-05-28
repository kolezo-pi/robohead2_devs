import { $ } from './core.js';

export class WebSocketManager {
  constructor(onMessage) {
    this.ws = null;
    this.onMessage = onMessage;
    this.reconnectTimer = null;
  }

  connect() {
    if (this.ws) this.ws.close();
    const proto = location.protocol === 'https:' ? 'wss' : 'ws';
    this.ws = new WebSocket(`${proto}://${location.host}/ws`);
    this.ws.onopen = () => {
      const el = $('connection');
      el.textContent = 'Подключено';
      el.classList.replace('offline', 'online');
    };
    this.ws.onclose = () => {
      const el = $('connection');
      el.textContent = 'Отключено';
      el.classList.replace('online', 'offline');
      this.reconnectTimer = setTimeout(() => this.connect(), 1500);
    };
    this.ws.onerror = () => $('connection').textContent = 'Ошибка';
    this.ws.onmessage = (ev) => {
      try { this.onMessage(JSON.parse(ev.data)); }
      catch (e) { console.error('WS Parse Error:', e); }
    };
  }

  send(data) {
    if (this.ws?.readyState === WebSocket.OPEN) {
      this.ws.send(JSON.stringify(data));
    }
  }

  close() {
    clearTimeout(this.reconnectTimer);
    this.ws?.close();
  }
}