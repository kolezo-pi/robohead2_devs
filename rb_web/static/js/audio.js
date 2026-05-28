export class AudioStreamer {
  constructor() {
    this.audioWs = null;
    this.audioCtx = null;
    this.nextAudioTime = 0;
    this.sampleRate = 16000;
    this.active = false;
  }

  async toggle() {
    if (this.audioWs) {
      this.audioWs.close();
      this.audioWs = null;
      this.active = false;
      return false;
    }
    this.audioCtx = this.audioCtx || new (window.AudioContext || window.webkitAudioContext)();
    await this.audioCtx.resume();
    this.nextAudioTime = this.audioCtx.currentTime + 0.05;
    const proto = location.protocol === 'https:' ? 'wss' : 'ws';
    this.audioWs = new WebSocket(`${proto}://${location.host}/audio_ws`);
    this.audioWs.binaryType = 'arraybuffer';
    this.active = true;
    this.audioWs.onclose = () => { this.audioWs = null; this.active = false; };
    this.audioWs.onmessage = (ev) => {
      if (typeof ev.data === 'string') {
        const cfg = JSON.parse(ev.data);
        if (cfg.sampleRate) this.sampleRate = cfg.sampleRate;
      } else {
        this.playPcm(ev.data);
      }
    };
    return true;
  }

  playPcm(buffer) {
    if (!this.audioCtx) return;
    const input = new Int16Array(buffer);
    if (!input.length) return;
    const ratio = this.audioCtx.sampleRate / this.sampleRate;
    const outLen = Math.max(1, Math.round(input.length * ratio));
    const audioBuffer = this.audioCtx.createBuffer(1, outLen, this.audioCtx.sampleRate);
    const out = audioBuffer.getChannelData(0);
    for (let i = 0; i < outLen; i++) {
      const src = i / ratio;
      const i0 = Math.floor(src);
      const i1 = Math.min(input.length - 1, i0 + 1);
      const frac = src - i0;
      out[i] = ((input[i0] * (1 - frac) + input[i1] * frac) / 32768) * 1.5;
    }
    const source = this.audioCtx.createBufferSource();
    source.buffer = audioBuffer;
    source.connect(this.audioCtx.destination);
    if (this.nextAudioTime < this.audioCtx.currentTime || this.nextAudioTime - this.audioCtx.currentTime > 0.3) {
      this.nextAudioTime = this.audioCtx.currentTime + 0.04;
    }
    source.start(this.nextAudioTime);
    this.nextAudioTime += audioBuffer.duration;
  }
}