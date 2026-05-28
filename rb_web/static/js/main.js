import { ControlsManager } from './controls.js';
import { AudioStreamer } from './audio.js';
import { WebSocketManager } from './ws.js';
import { CanvasManager } from './canvas.js';

export function initApp() {
  const wsManager = new WebSocketManager();
  const canvasManager = new CanvasManager(wsManager);
  const audioStreamer = new AudioStreamer();
  const controlsManager = new ControlsManager(wsManager, canvasManager, audioStreamer);
  
  wsManager.connect();
}

// Initialize app when DOM is ready
if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', initApp);
} else {
  initApp();
}