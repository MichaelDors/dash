// Browser lifecycle checks with simulated media APIs; no screen permission needed.
const assert = require('node:assert/strict');
const vm = require('node:vm');
const fs = require('node:fs');
const source = fs.readFileSync('web/cast.js', 'utf8');
const flush = async () => { for (let i=0; i<25; i++) await Promise.resolve(); };
function fixture(sender, secure=true) {
  const ids = sender ? ['castStart','castStop','castStatus'] : ['castOverlay','castVideo','castPlay','castDismiss'];
  const elements = Object.fromEntries(ids.map(id => [id, {
    hidden: true, disabled: false, events: {}, textContent: '',
    addEventListener(type, fn) { this.events[type] = fn; },
    play() { return Promise.resolve(); }
  }]));
  const timers = new Map(), beacons = [], calls = [], peers = [];
  let nextTimer = 0, state = null, cancelCapture = false;
  const track = { readyState: 'live', stopped: false, events: {},
    stop() { this.stopped = true; this.readyState = 'ended'; },
    addEventListener(type, fn) { this.events[type] = fn; }
  };
  const stream = {getTracks: () => [track], getVideoTracks: () => [track]};
  class Peer {
    constructor() { this.iceGatheringState = 'complete'; this.connectionState = 'new'; peers.push(this); }
    addTrack(t,s) { assert.equal(t, track); assert.equal(s, stream); }
    async createOffer() { return {type:'offer',sdp:'offer'}; }
    async createAnswer() { return {type:'answer',sdp:'answer'}; }
    async setLocalDescription(d) { this.localDescription = d; }
    async setRemoteDescription(d) {
      this.currentRemoteDescription = d;
      if (d.type === 'offer') this.ontrack({streams:[stream]});
      this.connectionState = 'connected'; this.onconnectionstatechange();
    }
    close() { this.closed = true; }
  }
  const window = { isSecureContext: secure, RTCPeerConnection: Peer, addEventListener() {} };
  const context = {
    window, RTCPeerConnection: Peer, document: {getElementById: id => elements[id]},
    navigator: {
      mediaDevices: {getDisplayMedia: async () => {
        if (cancelCapture) { const error = new Error('canceled'); error.name='NotAllowedError'; throw error; }
        return stream;
      }},
      sendBeacon: (url, body) => { beacons.push(body); return true; }
    },
    AbortController, Blob,
    setTimeout(fn, ms) { const id=++nextTimer; timers.set(id,{fn,ms}); return id; },
    clearTimeout(id) { timers.delete(id); },
    fetch: async (url, options) => {
      const body = options.body && JSON.parse(options.body); calls.push(body);
      let data;
      if (!body) data = {session: state ? 'session' : null};
      else if (body.action === 'start') { state = {receiver:null, answer:null}; data={session:'session',token:'sender'}; }
      else if (body.action === 'join') data={token:'receiver'};
      else if (body.action === 'poll') data=state;
      else data={ok:true};
      return {ok:true,json:async()=>data};
    }
  };
  vm.runInNewContext(source, context);
  return {elements, beacons, calls, peers, track,
    setState(value) { state=value; }, cancel() { cancelCapture=true; },
    async click(id) { await elements[id].events.click(); await flush(); },
    async tick() { await flush(); const entry=[...timers].find(([,t])=>t.ms===1000); assert.ok(entry); timers.delete(entry[0]); await entry[1].fn(); await flush(); }
  };
}
(async () => {
  const sender = fixture(true);
  await sender.click('castStart');
  assert.equal(sender.elements.castStop.hidden,false);
  sender.setState({receiver:'display',answer:null});
  await sender.tick();
  assert.ok(sender.calls.some(c=>c?.action==='offer'));
  sender.setState({receiver:'display',answer:{type:'answer',sdp:'answer'}});
  await sender.tick();
  assert.match(sender.elements.castStatus.textContent,/Sharing your screen/);
  sender.track.events.ended();
  assert.equal(sender.track.stopped,true);
  assert.equal(sender.peers[0].closed,true);
  assert.equal(sender.beacons.length,1);
  assert.equal(sender.elements.castStop.hidden,true);

  const receiver=fixture(false);
  await flush();
  receiver.setState({offer:{type:'offer',sdp:'offer'}});
  await receiver.tick();
  assert.equal(receiver.elements.castOverlay.hidden,false);
  assert.ok(receiver.calls.some(c=>c?.action==='answer'));
  receiver.setState(null);
  await receiver.tick();
  assert.equal(receiver.elements.castOverlay.hidden,true);
  assert.equal(receiver.elements.castVideo.srcObject,null);

  const dismissed=fixture(false);
  await flush(); dismissed.setState({offer:{type:'offer',sdp:'offer'}});
  await dismissed.tick(); await dismissed.click('castDismiss');
  const joins=dismissed.calls.filter(c=>c?.action==='join').length;
  await dismissed.tick();
  assert.equal(dismissed.calls.filter(c=>c?.action==='join').length,joins);
  assert.equal(dismissed.elements.castOverlay.hidden,true);

  const canceled=fixture(true); canceled.cancel(); await canceled.click('castStart');
  assert.equal(canceled.calls.length,0);
  assert.equal(canceled.elements.castStart.disabled,false);
  assert.match(canceled.elements.castStatus.textContent,/canceled/);
  const insecure=fixture(true,false);
  assert.equal(insecure.elements.castStart.disabled,true);
  assert.match(insecure.elements.castStatus.textContent,/localhost/);
  console.log('Passed: sender negotiation/stop, receiver restoration, dismiss, cancellation, insecure context.');
})().catch(error=>{console.error(error);process.exitCode=1;});
