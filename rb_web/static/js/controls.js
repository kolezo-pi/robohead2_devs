import { $, API } from './core.js';

export class ControlsManager {
  constructor(wsManager, canvasManager, audioStreamer) {
    this.ws = wsManager;
    this.canvas = canvasManager;
    this.audio = audioStreamer;
    this.joystickActive = false;
    this.lastNeckSentAt = 0;
    this.pendingNeck = null;
    this.neckTimer = null;
    this.setupUI();
  }

  setupUI() {
    // Joystick
    const joystick = $('joystick');
    const startJ = (ev) => { this.joystickActive = true; this.moveJ(ev); };
    const moveJ = (ev) => { if (!this.joystickActive) return; ev.preventDefault(); this.sendNeckFromEvent(ev); };
    const endJ = () => { if (!this.joystickActive) return; this.joystickActive = false; this.sendNeck(0, 0, true); };
    joystick.addEventListener('mousedown', startJ);
    window.addEventListener('mousemove', moveJ);
    window.addEventListener('mouseup', endJ);
    joystick.addEventListener('touchstart', startJ, { passive: false });
    window.addEventListener('touchmove', moveJ, { passive: false });
    window.addEventListener('touchend', endJ);

    // UI Bindings
    $('background').onchange = () => this.canvas.clear($('background').value, true);
    $('clearPaint').onclick = () => this.canvas.clear($('background').value, true);
    $('listenAudio').onclick = async () => {
      const isActive = await this.audio.toggle();
      $('listenAudio').classList.toggle('active', isActive);
      $('listenAudio').textContent = isActive ? 'Listening' : 'Listen';
    };
    $('speak').onclick = () => API.post('/api/tts', { text: $('ttsText').value, voice: $('voice').value, play: true });
    $('volume').onchange = () => API.post('/api/volume', { value: +$('volume').value });
    $('setLed').onclick = () => API.post('/api/led/color', { color: $('ledColor').value });
    $('brightness').onchange = () => API.post('/api/led/brightness', { value: +$('brightness').value });
    document.querySelectorAll('[data-mode]').forEach(b => b.onclick = () => API.post('/api/led/mode', { mode: +b.dataset.mode }));
    $('playMedia').onclick = () => API.post('/api/media', { video_path: $('videoPath').value, audio_path: $('audioPath').value, loop: $('mediaLoop').checked });
    $('stopMedia').onclick = () => API.post('/api/media', { video_path: '__STOP__', audio_path: '__STOP__', loop: false });
    
    $('toggleCameraDisplay').onclick = async () => {
      const enabled = $('toggleCameraDisplay').dataset.enabled === 'true';
      const newState = !enabled;
      $('toggleCameraDisplay').disabled = true;
      try {
        const res = await API.post('/api/display/camera', { enable: newState });
        if (res.ok) {
          $('toggleCameraDisplay').dataset.enabled = String(newState);
          $('toggleCameraDisplay').textContent = newState ? '🔴 Скрыть камеру' : '📷 Показать камеру';
          $('toggleCameraDisplay').classList.toggle('active', newState);
        }
      } finally { $('toggleCameraDisplay').disabled = false; }
    };

    // Ears
    $('earL').oninput = $('earR').oninput = () => this.sendEars();
    document.querySelectorAll('[data-ears]').forEach(b => b.onclick = () => {
      const [l, r] = b.dataset.ears.split(',').map(Number);
      $('earL').value = l; $('earR').value = r; this.sendEars();
    });

    // Upload
    $('uploadMedia').onclick = async () => {
      const file = $('mediaUpload').files[0];
      if (!file) return alert('Выберите файл');
      if (file.size > 100 * 1024 * 1024) return alert('Файл > 100 МБ');
      $('uploadMedia').disabled = true;
      $('uploadProgress').textContent = `Загрузка ${file.name}...`;
      try {
        const res = await API.uploadMedia(file, $('mediaLoop').checked);
        if (res.ok) {
          $('videoPath').value = res.path;
          $('audioPath').value = res.path;
          $('uploadProgress').textContent = `✅ ${file.name} загружен`;
        } else { $('uploadProgress').textContent = `❌ ${res.error || 'Ошибка сервера'}`; }
      } catch (e) { $('uploadProgress').textContent = `❌ ${e.message}`; }
      finally { $('uploadMedia').disabled = false; $('mediaUpload').value = ''; setTimeout(() => $('uploadProgress').textContent = '', 3000); }
    };
  }

  sendNeckFromEvent(ev) {
    const rect = $('joystick').getBoundingClientRect();
    const p = ev.touches ? ev.touches[0] : ev;
    let x = (p.clientX - rect.left - rect.width/2) / (rect.width/2);
    let y = (p.clientY - rect.top - rect.height/2) / (rect.height/2);
    const len = Math.hypot(x, y);
    if (len > 1) { x /= len; y /= len; }
    this.setStick(Math.round(x*30), Math.round(-y*30));
    this.sendNeck(Math.round(-y*30), Math.round(x*30));
  }

  setStick(h, v) {
    $('stick').style.left = `${50 + (h/30)*36}%`;
    $('stick').style.top = `${50 + (-v/30)*36}%`;
    $('neckReadout').textContent = `V ${v} | H ${h}`;
  }

  sendNeckNow(v, h) {
    this.ws.send({ type: 'neck', vertical: v, horizontal: h, duration: 0.0 });
    this.lastNeckSentAt = performance.now();
  }

  sendNeck(v, h, immediate = false) {
    this.pendingNeck = { v, h };
    const elapsed = performance.now() - this.lastNeckSentAt;
    if (immediate || elapsed > 10) { clearTimeout(this.neckTimer); this.sendNeckNow(v, h); return; }
    clearTimeout(this.neckTimer);
    this.neckTimer = setTimeout(() => { if (this.pendingNeck) this.sendNeckNow(this.pendingNeck.v, this.pendingNeck.h); }, 10 - elapsed);
  }

  sendEars() {
    API.post('/api/ears', { left: +$('earL').value, right: +$('earR').value, duration: 0.0 });
  }
}m