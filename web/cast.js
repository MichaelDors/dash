/* Local-network screen sharing. Signaling is HTTP; video travels over WebRTC. */
(() => {
  'use strict';
  const start = document.getElementById('castStart');
  const overlay = document.getElementById('castOverlay');
  if (!start && !overlay) return;
  const sender = !!start;
  const stop = document.getElementById('castStop');
  const status = document.getElementById('castStatus');
  const video = document.getElementById('castVideo');
  const play = document.getElementById('castPlay');
  let current = null;
  let ignoredSession = null;
  let starting = false;

  async function request(body) {
    const abort = new AbortController();
    const timer = setTimeout(() => abort.abort(), 6000);
    try {
      const response = await fetch('/api/cast', body ? {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(body), signal: abort.signal, cache: 'no-store'
      } : { signal: abort.signal, cache: 'no-store' });
      const data = await response.json();
      if (!response.ok) throw new Error(data.error || 'Screen-sharing connection failed.');
      return data;
    } finally { clearTimeout(timer); }
  }
  const signal = (ctx, action, extra = {}) => request({ session: ctx.session, token: ctx.token, action, ...extra });
  const alive = ctx => current === ctx;
  function release(ctx) {
    navigator.sendBeacon('/api/cast', new Blob([JSON.stringify({
      session: ctx.session, token: ctx.token, action: 'stop'
    })], { type: 'application/json' }));
  }
  function finish(message = 'Sharing stopped.') {
    const ctx = current;
    current = null;
    if (ctx) {
      clearTimeout(ctx.disconnectTimer);
      clearTimeout(ctx.connectTimer);
      if (ctx.pc) ctx.pc.close();
      if (ctx.stream) ctx.stream.getTracks().forEach(track => track.stop());
      release(ctx);
    }
    if (sender) {
      start.disabled = false;
      stop.hidden = true;
      status.textContent = message;
    } else {
      overlay.hidden = true;
      video.srcObject = null;
      play.hidden = true;
    }
  }
  function makePeer(ctx) {
    const pc = new RTCPeerConnection({ iceServers: [] });
    ctx.pc = pc;
    clearTimeout(ctx.connectTimer);
    ctx.connectTimer = setTimeout(() => {
      if (alive(ctx) && ctx.pc === pc && pc.connectionState !== 'connected') {
        finish('Could not reach the display. Keep both devices on the same network and check WebRTC support.');
      }
    }, 25000);
    pc.onconnectionstatechange = () => {
      if (!alive(ctx) || ctx.pc !== pc) return;
      clearTimeout(ctx.disconnectTimer);
      if (pc.connectionState === 'connected') {
        clearTimeout(ctx.connectTimer);
        if (sender) status.textContent = 'Sharing your screen to the display.';
      } else if (pc.connectionState === 'failed') {
        finish('Display connection failed. Try sharing again.');
      } else if (pc.connectionState === 'disconnected') {
        ctx.disconnectTimer = setTimeout(() => {
          if (alive(ctx) && ctx.pc === pc) finish('Display disconnected.');
        }, 5000);
      }
    };
    return pc;
  }
  async function gather(pc, description) {
    await pc.setLocalDescription(description);
    if (pc.iceGatheringState !== 'complete') {
      await new Promise((resolve, reject) => {
        const timer = setTimeout(() => done(new Error('Network negotiation timed out. Try again.')), 10000);
        function done(error) {
          clearTimeout(timer);
          pc.removeEventListener('icegatheringstatechange', changed);
          error ? reject(error) : resolve();
        }
        function changed() { if (pc.iceGatheringState === 'complete') done(); }
        pc.addEventListener('icegatheringstatechange', changed);
        changed();
      });
    }
    return { type: pc.localDescription.type, sdp: pc.localDescription.sdp };
  }
  async function senderTick(ctx) {
    const data = await signal(ctx, 'poll');
    if (!alive(ctx)) return;
    if (data.receiver !== ctx.receiver) {
      if (ctx.pc) ctx.pc.close();
      ctx.pc = null;
      ctx.receiver = data.receiver;
      if (!data.receiver) {
        clearTimeout(ctx.connectTimer);
        status.textContent = 'Waiting for the touch display…';
        return;
      }
      const pc = makePeer(ctx);
      ctx.stream.getTracks().forEach(track => pc.addTrack(track, ctx.stream));
      status.textContent = 'Connecting to the display…';
      const description = await gather(pc, await pc.createOffer());
      if (alive(ctx)) await signal(ctx, 'offer', { receiver: data.receiver, description });
    } else if (data.answer && ctx.pc && !ctx.pc.currentRemoteDescription) {
      await ctx.pc.setRemoteDescription(data.answer);
    }
  }
  async function receiverTick() {
    const state = await request();
    if (current && current.session !== state.session) finish();
    if (!state.session || state.session === ignoredSession) return;
    if (!current) {
      const joined = await request({ action: 'join', session: state.session });
      current = { session: state.session, token: joined.token };
    }
    const ctx = current;
    const data = await signal(ctx, 'poll');
    if (!alive(ctx) || !data.offer || ctx.pc) return;
    const pc = makePeer(ctx);
    pc.ontrack = event => {
      if (!alive(ctx)) return;
      video.srcObject = event.streams[0] || new MediaStream([event.track]);
      overlay.hidden = false;
      video.play().catch(() => { if (alive(ctx)) play.hidden = false; });
    };
    await pc.setRemoteDescription(data.offer);
    const description = await gather(pc, await pc.createAnswer());
    if (alive(ctx)) await signal(ctx, 'answer', { description });
  }
  async function tick() {
    const before = current;
    try {
      if (sender) { if (current) await senderTick(current); }
      else await receiverTick();
    } catch (error) {
      // Idle displays can lose the claim to another wide.html instance.
      if (current && (!sender || current === before)) finish(error.message || 'Connection lost.');
    } finally { setTimeout(tick, 1000); }
  }
  if (sender) {
    const supported = window.isSecureContext && navigator.mediaDevices && navigator.mediaDevices.getDisplayMedia && window.RTCPeerConnection;
    if (!supported) {
      start.disabled = true;
      status.textContent = window.isSecureContext
        ? 'This browser does not support screen sharing. Open this page in a current desktop Chrome or Safari.'
        : 'Open this dashboard through HTTPS or a localhost SSH tunnel to share your screen. Keep the SSH tunnel open while sharing.';
    }
    start.addEventListener('click', async () => {
      if (starting || current) return;
      starting = true;
      start.disabled = true;
      let stream;
      try {
        // Must be called directly from the click, before any network request.
        stream = await navigator.mediaDevices.getDisplayMedia({
          video: { width: { ideal: 1920 }, height: { ideal: 1080 }, frameRate: { ideal: 20, max: 30 } }, audio: false
        });
        const session = await request({ action: 'start' });
        current = { ...session, stream, receiver: null };
        const ctx = current;
        stream.getVideoTracks()[0].addEventListener('ended', () => { if (alive(ctx)) finish(); });
        if (stream.getVideoTracks()[0].readyState === 'ended') { finish(); return; }
        status.textContent = 'Waiting for the touch display…';
        stop.hidden = false;
      } catch (error) {
        if (stream) stream.getTracks().forEach(track => track.stop());
        start.disabled = false;
        status.textContent = error.name === 'NotAllowedError'
          ? 'Screen sharing was canceled or blocked. Check your browser’s macOS Screen Recording permission.'
          : error.message || 'Could not start screen sharing.';
      } finally { starting = false; }
    });
    stop.addEventListener('click', () => finish());
  } else {
    if (!window.RTCPeerConnection) return;
    document.getElementById('castDismiss').addEventListener('click', () => {
      ignoredSession = current && current.session;
      finish();
    });
    play.addEventListener('click', () => video.play().then(() => { play.hidden = true; }).catch(() => {}));
  }
  window.addEventListener('pagehide', () => finish());
  tick();
})();
