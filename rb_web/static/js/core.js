export const $ = (id) => document.getElementById(id);

export const API = {
  async post(url, data) {
    const res = await fetch(url, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data)
    });
    return res.json().catch(() => ({ ok: false }));
  },
  async uploadMedia(file, loop) {
    const fd = new FormData();
    fd.append('file', file);
    fd.append('loop', String(loop));
    const res = await fetch('/api/media/upload', { method: 'POST', body: fd });
    return res.json();
  }
};