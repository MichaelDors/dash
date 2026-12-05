(function () {
  'use strict';

  const $ = (id) => document.getElementById(id);
  const christmasLights = $('frameChristmasLights');
  const APPS = [
    ['photos', 'Photos', 'fa-regular fa-images'],
    ['spotify', 'Music', 'fa-brands fa-spotify'],
    ['weather', 'Weather', 'fa-solid fa-cloud-sun'],
    ['sports', 'Sports', 'fa-solid fa-baseball'],
    ['timer', 'Timer', 'fa-solid fa-stopwatch'],
    ['click_counter', 'Counter', 'fa-solid fa-plus-minus'],
    ['motion_status', 'System status', 'fa-solid fa-sliders']
  ];
  // The ambient surface works without a font or icon CDN. Existing app/settings
  // icons keep their own styling; only these frame controls use local SVGs.
  const ICON_PATHS = {
    'fa-baseball': '<circle cx="12" cy="12" r="9"/><path d="M5 6c7 2 7 10 0 12M19 6c-7 2-7 10 0 12M7 7l-1 2m3 2-2 1m1 3-2-1m11-7 1 2m-3 2 2 1m-1 3 2-1"/>',
    'fa-shapes': '<rect x="3" y="3" width="7" height="7" rx="2"/><circle cx="17" cy="6.5" r="3.5"/><path d="m6.5 14 4 7h-8z"/><rect x="14" y="14" width="7" height="7" rx="2"/>',
    'fa-gear': '<path d="m10 3-.7 2.3-2.1 1.2-2.4-.5-2 3.5 1.6 1.8v2.4l-1.6 1.8 2 3.5 2.4-.5 2.1 1.2.7 2.3h4l.7-2.3 2.1-1.2 2.4.5 2-3.5-1.6-1.8v-2.4l1.6-1.8-2-3.5-2.4.5-2.1-1.2L14 3z"/><circle cx="12" cy="12" r="3"/>',
    'fa-cloud-sun': '<path d="M7 9a4 4 0 1 1 7.7-2M7 1v2M1 7h2m.1-3.9 1.4 1.4M14.5 2.5l-1.4 1.4"/><path d="M7 20a4 4 0 0 1-.5-8A5.5 5.5 0 0 1 17 11a4.5 4.5 0 0 1 .5 9z"/>',
    'fa-sun': '<circle cx="12" cy="12" r="4"/><path d="M12 2v2m0 16v2M2 12h2m16 0h2M4.9 4.9l1.4 1.4m11.4 11.4 1.4 1.4M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/>',
    'fa-cloud-rain': '<path d="M5 15a4 4 0 0 1 .5-8 6 6 0 0 1 11.5-.5A4.5 4.5 0 0 1 19 15M7 17l-1 3m6-3-1 3m6-3-1 3"/>',
    'fa-cloud-bolt': '<path d="M6 16a4 4 0 0 1-.5-8A6 6 0 0 1 17 7a4.5 4.5 0 0 1 1 9M12 12l-3 6h5l-3 5"/>',
    'fa-snowflake': '<path d="M12 2v20M3.3 7l17.4 10M3.3 17 20.7 7M9 4l3 3 3-3M9 20l3-3 3 3M4 10l4-1-1-4m10 14-1-4 4-1M4 14l4 1-1 4M17 5l-1 4 4 1"/>',
    'fa-smog': '<path d="M5 11a3 3 0 0 1 .5-6A5 5 0 0 1 15 5a3 3 0 0 1 3 6M3 15h18M5 19h14"/>',
    'fa-hourglass-half': '<path d="M6 3h12M6 21h12M7 3v4c0 2 2 3 5 5-3 2-5 3-5 5v4M17 3v4c0 2-2 3-5 5 3 2 5 3 5 5v4M8 7h8M8 18h8"/>',
    'fa-pause': '<path d="M8 5v14M16 5v14" stroke-width="3.6"/>',
    'fa-play': '<path d="m8 4 12 8-12 8z" fill="currentColor" stroke="none"/>',
    'fa-xmark': '<path d="m6 6 12 12M6 18 18 6"/>',
    'fa-images': '<rect x="6" y="3" width="15" height="15" rx="3"/><path d="M3 7v11a3 3 0 0 0 3 3h11m-11-8 4-4 4 4 3-3 4 4"/><circle cx="16.5" cy="7.5" r="1"/>',
    'fa-spotify': '<path d="M9 17V5l12-2v12M9 8l12-2"/><ellipse cx="6" cy="17.5" rx="3" ry="2.5"/><ellipse cx="18" cy="15.5" rx="3" ry="2.5"/>',
    'fa-stopwatch': '<circle cx="12" cy="14" r="8"/><path d="M9 2h6m-3 0v4m0 4v5m6-8 2-2"/>',
    'fa-plus-minus': '<path d="M6 3v8M2 7h8m4 11h8M4 21 20 3"/>',
    'fa-sliders': '<path d="M4 3v6m0 4v8M12 3v11m0 4v3M20 3v3m0 4v11M1 9h6m2 9h6m2-12h6"/>',
    'fa-chevron-right': '<path d="m9 5 7 7-7 7"/>',
    'fa-bolt': '<path d="m13 2-9 12h7l-1 8 10-13h-8z"/>',
    'fa-arrow-up-right-from-square': '<path d="M14 3h7v7m0-7L10 14M10 4H5a2 2 0 0 0-2 2v13a2 2 0 0 0 2 2h13a2 2 0 0 0 2-2v-5"/>',
    'fa-arrows-rotate': '<path d="M3 10a9 9 0 0 1 15-6l3 3M21 2v5h-5M21 14A9 9 0 0 1 6 20l-3-3m0 5v-5h5"/>'
  };
  function paintIcon(element) {
    const name = [...element.classList].find(value => ICON_PATHS[value]);
    if (!name || element.dataset.frameIcon === name) return;
    element.dataset.frameIcon = name;
    element.setAttribute('aria-hidden', 'true');
    element.innerHTML = `<svg class="frame-local-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" focusable="false" aria-hidden="true">${ICON_PATHS[name]}</svg>`;
  }
  function hydrateIcons(root) { root.querySelectorAll('i').forEach(paintIcon); }
  const POSITIONS = ['top-left', 'top-center', 'top-right', 'middle-left', 'middle-right', 'bottom-left', 'bottom-center', 'bottom-right'];
  const CLOCK_REGIONS = [[.06,.12],[.35,.12],[.65,.12],[.06,.39],[.65,.39],[.06,.69],[.35,.69],[.65,.69]];
  let bridge;
  let workspace = { split: false, visibleApps: [] };
  let lastFrameSize = { width: window.innerWidth, height: window.innerHeight };
  let lastMeasuredSize = '';
  function frameSize() {
    const view = $('dashboardView');
    if (view?.clientWidth && view.clientHeight) lastFrameSize = { width: view.clientWidth, height: view.clientHeight };
    return lastFrameSize;
  }
  function resizeFrame() {
    const size = frameSize();
    const key = `${size.width}x${size.height}`;
    if (key === lastMeasuredSize) return;
    lastMeasuredSize = key;
    activeKey = '';
    scheduleActivityLayout();
    if (cropEdit) renderLiveCrop(cropEdit.draft);
    selectScheduledPhoto();
    if ($('framePreviewImage')) updatePreview();
  }
  let collection = { photos: [], photo_preferences: {}, status: {} };
  let frameConfig = {};
  let latestData = {};
  let activePhoto = null;
  let activeCrop = null;
  let cropEdit = null;
  let preferenceRevision = 0;
  let activeKey = '';
  let pendingKey = '';
  let pendingPhotoId = null;
  const ROTATION_STORAGE_KEY = 'dash.frame.rotation.v1';
  let manualRotation = null;
  try { manualRotation = JSON.parse(localStorage.getItem(ROTATION_STORAGE_KEY)); } catch (_) {}
  let loadVersion = 0;
  let activeLayer = 'B';
  let fetching = false;
  let controlsTimer;
  let lastMusicPlaying = 0;
  let completedTimerDismissed = false;
  let timerPhase = 'idle';
  let editorPhotoId = null;
  let editorDirty = false;
  let editorSaving = false;
  let editorDraft = {};
  let photosMount = null;
  let previousFocus = null;
  let photoConnectionError = '';
  let previewVersion = 0;
  const foregroundLoads = new Map();
  const failedForegrounds = new Map();
  const placementCache = new Map();
  const failedPhotos = new Map();
  const focalCropCache = new Map();
  const clockAppearanceCache = new Map();
  const html = (value) => String(value ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  const clamp = (v) => Number.isFinite(Number(v)) ? Math.min(100, Math.max(0, Number(v))) : 50;
  const zoomValue = (value) => Number.isFinite(Number(value)) ? Math.min(300, Math.max(25, Number(value))) : 100;
  const preferences = (photo) => ({ clock: 'auto', ...(collection.photo_preferences[photo?.id] || {}) });

  function showControls() {
    if (cropEdit) return;
    $('dashboardView').classList.add('controls-visible');
    clearTimeout(controlsTimer);
    controlsTimer = setTimeout(() => {
      if ($('frameChrome').contains(document.activeElement) || $('frameAppsDialog').open) {
        showControls();
      } else {
        $('dashboardView').classList.remove('controls-visible');
      }
    }, 3500);
  }

  function openApps() {
    previousFocus = document.activeElement;
    $('frameAppsDialog').showModal();
    showControls();
  }

  function closeApps() {
    $('frameAppsDialog').close();
    previousFocus?.focus?.({ preventScroll: true });
    showControls();
  }

  function isChristmasLightSeason(date) {
    const month = date.getMonth();
    if (month !== 10) return month === 11;
    // US Thanksgiving is the fourth Thursday of November.
    const novemberFirst = new Date(date.getFullYear(), 10, 1);
    const firstThursday = 1 + (4 - novemberFirst.getDay() + 7) % 7;
    return date.getDate() > firstThursday + 21;
  }

  function fillChristmasBulb(ctx) {
    ctx.beginPath();
    ctx.moveTo(-1.9, 3);
    ctx.bezierCurveTo(-4.2, 5.4, -3.4, 11.8, 0, 13.4);
    ctx.bezierCurveTo(3.4, 11.8, 4.2, 5.4, 1.9, 3);
    ctx.closePath();
    ctx.fill();
  }

  function makeChristmasGlow(hue, density) {
    const tile = document.createElement('canvas');
    tile.className = 'frame-bulb-twinkle';
    tile.width = tile.height = Math.ceil(32 * density);
    const ctx = tile.getContext('2d');
    if (!ctx) return tile;
    // The socket is the transform origin in both the artwork and its CSS box.
    ctx.setTransform(tile.width / 32, 0, 0, tile.height / 32, tile.width / 2, tile.height / 4);
    ctx.save();
    ctx.translate(0, 8);
    ctx.scale(1, .72);
    const halo = ctx.createRadialGradient(0, 0, 1, 0, 0, 15);
    halo.addColorStop(0, `hsla(${hue},100%,65%,.75)`);
    halo.addColorStop(.44, `hsla(${hue},100%,60%,.32)`);
    halo.addColorStop(1, `hsla(${hue},100%,60%,0)`);
    ctx.fillStyle = halo;
    ctx.fillRect(-15, -15, 30, 30);
    ctx.restore();

    const glass = ctx.createRadialGradient(-.8, 7, .3, 0, 8, 6);
    glass.addColorStop(0, '#fff9df');
    glass.addColorStop(.38, `hsl(${hue},100%,78%)`);
    glass.addColorStop(.77, `hsl(${hue},100%,55%)`);
    glass.addColorStop(1, `hsl(${hue},85%,38%)`);
    ctx.fillStyle = glass;
    fillChristmasBulb(ctx);
    return tile;
  }

  function drawChristmasLights(entries) {
    const { target, contentRect: { width, height } } = entries[0];
    if (!width || !height) return;
    const canvas = target.querySelector('.frame-light-cord');
    const bulbLayer = target.querySelector('.frame-light-bulbs');
    if (!canvas || !bulbLayer) return;
    const pixelRatio = Math.min(window.devicePixelRatio || 1, 2);
    canvas.width = Math.round(width * pixelRatio);
    canvas.height = Math.round(height * pixelRatio);
    const cord = canvas.getContext('2d');
    if (!cord) return;
    cord.scale(canvas.width / width, canvas.height / height);

    const spans = width < 600 ? 2 : 3;
    const edgeCrop = .25; // A quarter of each outer arc hangs beyond the bezel.
    const spanWidth = width / (spans - 2 * edgeCrop);
    const bulbsPerSpan = Math.max(3, Math.round(spanWidth / 56));
    const bulbScale = Math.min(1.65, height / 60);
    const sag = Math.min(height * .69, spanWidth * .3);
    const hues = [4, 43, 148, 198, 279, 347, 31, 168, 221];
    const glows = document.createDocumentFragment();
    cord.strokeStyle = '#1b2822';
    cord.lineWidth = Math.min(2.2, 1.6 * bulbScale);
    for (let span = 0; span < spans; span++) {
      const left = (span - edgeCrop) * spanWidth;
      cord.beginPath();
      cord.moveTo(left, 0);
      cord.quadraticCurveTo(left + spanWidth / 2, 2 * sag, left + spanWidth, 0);
      cord.stroke();

      for (let bulb = 0; bulb < bulbsPerSpan; bulb++) {
        const index = span * bulbsPerSpan + bulb;
        const t = (bulb + .5) / bulbsPerSpan;
        const x = left + t * spanWidth;
        if (x < -16 * bulbScale || x > width + 16 * bulbScale) continue;
        const y = 4 * sag * t * (1 - t);
        const tilt = (.5 - t) * .36 + Math.sin(index * 2) * .09;
        const hue = hues[index % hues.length];
        cord.save();
        cord.translate(x, y);
        cord.rotate(tilt);
        cord.scale(bulbScale, bulbScale);
        cord.fillStyle = `hsl(${hue},75%,34%)`;
        fillChristmasBulb(cord);
        cord.fillStyle = '#23332c';
        cord.fillRect(-1.6, -.6, 3.2, 4);
        cord.fillStyle = '#15221d';
        cord.fillRect(-2.2, 2.3, 4.4, 1.5);
        cord.restore();

        const glow = makeChristmasGlow(hue, bulbScale * pixelRatio);
        glow.style.left = `${x}px`;
        glow.style.top = `${y}px`;
        glow.style.transform = `rotate(${tilt}rad) scale(${bulbScale})`;
        glow.style.animationDuration = `${3.25 + ((index * 3) % 7) * .25}s`;
        glow.style.animationDelay = `${-index * 1.37}s`;
        glows.appendChild(glow);
      }
    }
    bulbLayer.replaceChildren(glows);
  }

  function updateClock() {
    const now = new Date();
    christmasLights?.toggleAttribute('hidden', !isChristmasLightSeason(now));
    window.DashValueMotion.setText($('frameTime'), now.toLocaleTimeString([], { hour: 'numeric', minute: '2-digit', hour12: true }).replace(/\s*[AP]M$/i, ''));
    $('frameTime').dateTime = now.toISOString();
    window.DashValueMotion.setText($('frameDate'), now.toLocaleDateString([], { weekday: 'long', month: 'long', day: 'numeric' }));
    if ($('framePreviewTime')) $('framePreviewTime').textContent = $('frameTime').textContent;
    if ($('framePreviewDate')) $('framePreviewDate').textContent = $('frameDate').textContent;
    if (latestData.widgets) updateActivities(latestData);
    selectScheduledPhoto();
  }

  function setConnection(connected) {
    $('frameConnectionStatus').textContent = connected ? photoConnectionError : 'Reconnecting · your photos stay here';
  }

  async function fetchWithTimeout(url, options = {}) {
    const controller = new AbortController();
    const timeout = setTimeout(() => controller.abort(), 12000);
    try { return await fetch(url, { ...options, signal: controller.signal }); }
    finally { clearTimeout(timeout); }
  }

  async function refreshPhotos() {
    if (fetching) return;
    fetching = true;
    const revision = preferenceRevision;
    try {
      const response = await fetchWithTimeout('/api/frame/photos', { cache: 'no-store' });
      if (!response.ok) throw new Error('Photo sync is unavailable');
      const data = await response.json();
      if (!Array.isArray(data.photos)) throw new Error('Photo collection is unavailable');
      // A manifest requested before a save can still contain the previous crop.
      if (revision !== preferenceRevision) return;
      collection = { ...data, photos: data.photos.filter(p => p && typeof p.id === 'string' && typeof p.url === 'string'), photo_preferences: data.photo_preferences || {}, status: data.status || {} };
      photoConnectionError = '';
      selectScheduledPhoto();
      if (photosMount?.isConnected) updatePhotosApp();
    } catch (error) {
      photoConnectionError = 'Photo sync unavailable · keeping current photos';
      if (photosMount?.isConnected) updatePhotosStatus();
    } finally {
      fetching = false;
    }
  }

  function imageKey(photo, prefs) {
    return `${photo.id}:${photo.foreground?.url || ""}:${prefs.depth === true}:${(failedForegrounds.get(photo.foreground?.url) || 0) > Date.now()}:${prefs.position_x}:${prefs.position_y}:${zoomValue(prefs.zoom)}:${prefs.clock}:${frameSize().width}x${frameSize().height}`;
  }

  function rotationBatchKey() {
    return `${collection.batch_id || collection.photos.map(photo => photo.id).join(',')}:${collection.activated_at || 0}`;
  }

  function scheduledPhotoIndex() {
    const interval = Math.max(60, Number(collection.rotation_seconds) || 900) * 1000;
    const manual = manualRotation?.batch === rotationBatchKey()
      && Number.isInteger(manualRotation.index) && manualRotation.index >= 0
      && Number.isFinite(manualRotation.startedAt) ? manualRotation : null;
    const start = manual ? manual.startedAt : Number(collection.activated_at) || 0;
    const now = Number.isFinite(manual?.pausedAt) ? manual.pausedAt : Date.now();
    return ((manual?.index || 0) + Math.max(0, Math.floor((now - start) / interval))) % collection.photos.length;
  }

  function syncRotationPause() {
    const phone = latestData.phone_state;
    const overlayOpen = bridge?.isOverlayOpen?.() === true;
    if (overlayOpen && cropEdit && !cropEdit.saving) closeCropEditor();
    if (!collection.photos.length) return;
    // An open overlay can pause immediately; wait for phone state before resuming.
    if (!phone && !overlayOpen) return;
    const suspended = Boolean(cropEdit) || overlayOpen || phone?.is_home === false || phone?.sleep_focus === true
      || String(phone?.focus_mode || '').trim().toLowerCase() === 'sleep';
    const valid = manualRotation?.batch === rotationBatchKey()
      && Number.isInteger(manualRotation.index) && manualRotation.index >= 0
      && Number.isFinite(manualRotation.startedAt);
    const paused = valid && Number.isFinite(manualRotation.pausedAt);
    if (suspended && !paused) {
      manualRotation = {
        batch: rotationBatchKey(),
        index: valid ? manualRotation.index : 0,
        startedAt: valid ? manualRotation.startedAt : Number(collection.activated_at) || 0,
        pausedAt: Date.now()
      };
    } else if (!suspended && paused) {
      manualRotation.startedAt += Math.max(0, Date.now() - manualRotation.pausedAt);
      delete manualRotation.pausedAt;
    } else return;
    try { localStorage.setItem(ROTATION_STORAGE_KEY, JSON.stringify(manualRotation)); } catch (_) {}
  }

  function advancePhoto() {
    if (cropEdit || collection.photos.length < 2) return;
    const current = collection.photos.findIndex(photo => photo.id === (pendingPhotoId || activePhoto?.id));
    manualRotation = {
      batch: rotationBatchKey(),
      index: ((current < 0 ? scheduledPhotoIndex() : current) + 1) % collection.photos.length,
      startedAt: Date.now()
    };
    try { localStorage.setItem(ROTATION_STORAGE_KEY, JSON.stringify(manualRotation)); } catch (_) {}
    selectScheduledPhoto();
  }

  function selectScheduledPhoto() {
    if (cropEdit || !collection.photos.length) return;
    syncRotationPause();
    const index = scheduledPhotoIndex();
    let photo = null;
    for (let n = 0; n < collection.photos.length; n++) {
      const candidate = collection.photos[(index + n) % collection.photos.length];
      if ((failedPhotos.get(candidate.id) || 0) <= Date.now()) { photo = candidate; break; }
    }
    if (!photo) return;
    const prefs = preferences(photo);
    const key = imageKey(photo, prefs);
    if (key === pendingKey) return;
    if (key === activeKey) {
      // Rapid taps can wrap back to the visible image before another finishes.
      // Cancel that pending selection so its eventual load cannot replace it.
      if (pendingKey) { loadVersion++; pendingKey = ''; pendingPhotoId = null; }
      return;
    }
    pendingKey = key;
    pendingPhotoId = photo.id;
    const version = ++loadVersion;
    const image = new Image();
    image.decoding = 'async';
    const imageTimeout = setTimeout(() => image.onerror?.(), 12000);
    image.onload = async () => {
      clearTimeout(imageTimeout);
      if (version !== loadVersion) return;
      const foreground = prefs.depth === true ? await loadForeground(photo, image) : null;
      if (version !== loadVersion) return;
      const resolved = resolvePhotoPreferences(image, prefs);
      const nextLayer = activeLayer === 'A' ? 'B' : 'A';
      const incoming = $(`framePhoto${nextLayer}`);
      const outgoing = $(`framePhoto${activeLayer}`);
      const incomingForeground = $(`frameForeground${nextLayer}`);
      const outgoingForeground = $(`frameForeground${activeLayer}`);
      // Reset the reused pair before swapping its content. Cutout arrivals and
      // crop/viewport edits of the same photo should not replay the entrance.
      const animate = activePhoto && activePhoto.id !== photo.id;
      for (const layer of [incoming, incomingForeground]) {
        layer.style.transition = 'none';
        layer.classList.remove('is-active', 'is-outgoing');
      }
      applyPhotoGeometry(incoming, image, resolved);
      const incomingBlur = $(`frameBlur${nextLayer}`);
      const outgoingBlur = $(`frameBlur${activeLayer}`);
      incomingBlur.src = photo.url;
      incomingBlur.classList.toggle('is-active', resolved.zoom < 100);
      outgoingBlur.classList.remove('is-active');
      incoming.src = photo.url;
      setForeground(incomingForeground, photo, resolved, foreground);
      incomingForeground.classList.remove('is-active');
      void incoming.offsetWidth;
      if (animate) {
        incoming.style.transition = '';
        incomingForeground.style.transition = '';
      } else {
        outgoing.style.transition = 'none';
        outgoingForeground.style.transition = 'none';
      }
      incoming.classList.add('is-active');
      incomingForeground.classList.toggle('is-active', Boolean(foreground));
      outgoing.classList.remove('is-active');
      outgoing.classList.add('is-outgoing');
      outgoingForeground.classList.remove('is-active');
      outgoingForeground.classList.add('is-outgoing');
      if (!animate) {
        void incoming.offsetWidth;
        for (const layer of [incoming, incomingForeground, outgoing, outgoingForeground]) layer.style.transition = '';
      }
      updateFrameClock(image, resolved);
      activeLayer = nextLayer;
      activePhoto = photo;
      activeCrop = resolved;
      activeKey = imageKey(photo, prefs);
      pendingKey = '';
      pendingPhotoId = null;
      const next = collection.photos[(collection.photos.findIndex(p => p.id === photo.id) + 1) % collection.photos.length];
      if (next && next.id !== photo.id && !(failedPhotos.get(next.id) > Date.now())) {
        const preload = new Image();
        preload.src = next.url;
        if (preferences(next).depth === true) loadForeground(next);
      }
    };
    image.onerror = () => {
      clearTimeout(imageTimeout);
      if (version !== loadVersion) return;
      failedPhotos.set(photo.id, Date.now() + 60000);
      pendingKey = '';
      pendingPhotoId = null;
      selectScheduledPhoto();
    };
    image.src = photo.url;
  }

  function loadForeground(photo, background) {
    const url = photo?.foreground?.url;
    if (!url || (failedForegrounds.get(url) || 0) > Date.now()) return Promise.resolve(null);
    let loading = foregroundLoads.get(url);
    if (!loading) {
      loading = new Promise(resolve => {
        const image = new Image();
        const timeout = setTimeout(() => finish(false), 12000);
        const finish = ok => {
          clearTimeout(timeout);
          image.onload = image.onerror = null;
          if (!ok) {
            if (failedForegrounds.size > 100) failedForegrounds.clear();
            failedForegrounds.set(url, Date.now() + 60000);
            foregroundLoads.delete(url);
          }
          resolve(ok ? image : null);
        };
        image.onload = () => finish(Boolean(image.naturalWidth && image.naturalHeight));
        image.onerror = () => finish(false);
        image.src = url;
      });
      foregroundLoads.set(url, loading);
      // Bound decoded cutout references on small always-on displays.
      if (foregroundLoads.size > 3) foregroundLoads.delete(foregroundLoads.keys().next().value);
    }
    return loading.then(image => {
      if (image && background && (image.naturalWidth !== background.naturalWidth || image.naturalHeight !== background.naturalHeight)) {
        failedForegrounds.set(url, Date.now() + 60000);
        foregroundLoads.delete(url);
        return null;
      }
      return image;
    });
  }

  function setForeground(layer, photo, prefs, foreground) {
    if (!foreground) {
      layer.classList.remove('is-active');
      return;
    }
    const mask = `url(${JSON.stringify(photo.foreground.url)})`;
    layer.style.maskImage = mask;
    layer.style.webkitMaskImage = mask;
    const pixels = layer.firstElementChild;
    pixels.src = photo.url;
    applyPhotoGeometry(pixels, foreground, prefs, layer);
    // The PNG supplies alpha only: original photo pixels + identical shading
    // avoid a brighter cutout or color seams from background removal.
    layer.classList.add('is-active');
  }

  function photoGeometry(image, prefs, viewportWidth, viewportHeight) {
    const scale = Math.max(viewportWidth / image.naturalWidth, viewportHeight / image.naturalHeight) * zoomValue(prefs.zoom) / 100;
    const width = image.naturalWidth * scale, height = image.naturalHeight * scale;
    return { width, height, x: (viewportWidth - width) * clamp(prefs.position_x) / 100, y: (viewportHeight - height) * clamp(prefs.position_y) / 100 };
  }

  function applyPhotoGeometry(element, image, prefs, maskLayer) {
    if (!image.naturalWidth || !image.naturalHeight) return;
    const { width, height } = frameSize();
    const g = photoGeometry(image, prefs, width, height);
    const imageWidth = `${g.width / width * 100}%`, imageHeight = `${g.height / height * 100}%`;
    Object.assign(element.style, { position: 'absolute', right: 'auto', bottom: 'auto',
      width: imageWidth, height: imageHeight, left: `${g.x / width * 100}%`, top: `${g.y / height * 100}%` });
    if (maskLayer) {
      const size = `${imageWidth} ${imageHeight}`, position = `${prefs.position_x}% ${prefs.position_y}%`;
      Object.assign(maskLayer.style, { maskSize:size, webkitMaskSize:size, maskPosition:position, webkitMaskPosition:position });
    }
  }

  // Analyze the same composition as the display, including the zoom-out backdrop.
  function drawPhotoComposition(ctx, canvas, image, prefs) {
    if (zoomValue(prefs.zoom) < 100) {
      const cover = photoGeometry(image, { position_x: 50, position_y: 50, zoom: 110 }, canvas.width, canvas.height);
      ctx.filter = 'blur(3px)';
      ctx.drawImage(image, cover.x, cover.y, cover.width, cover.height);
      ctx.filter = 'none';
    }
    const g = photoGeometry(image, prefs, canvas.width, canvas.height);
    ctx.drawImage(image, g.x, g.y, g.width, g.height);
  }

  // Estimate the focal point from detail and color in a small source image. This
  // stays local and inexpensive; manual crop coordinates always take precedence.
  function resolvePhotoPreferences(image, prefs = {}) {
    const key = `${image.src}:${frameSize().width}x${frameSize().height}`;
    let automatic = focalCropCache.get(key);
    if (!automatic) {
      automatic = { position_x: 50, position_y: 50 };
      try {
        const canvas = document.createElement('canvas');
        const ratio = 96 / Math.max(image.naturalWidth, image.naturalHeight);
        canvas.width = Math.max(3, Math.round(image.naturalWidth * ratio));
        canvas.height = Math.max(3, Math.round(image.naturalHeight * ratio));
        const ctx = canvas.getContext('2d', { willReadFrequently: true });
        ctx.drawImage(image, 0, 0, canvas.width, canvas.height);
        const pixels = ctx.getImageData(0, 0, canvas.width, canvas.height).data;
        const gray = (x, y) => { const i = (y * canvas.width + x) * 4; return (pixels[i] * .2126 + pixels[i + 1] * .7152 + pixels[i + 2] * .0722) / 255; };
        let total = 0, weightedX = 0, weightedY = 0;
        for (let y = 1; y < canvas.height - 1; y++) {
          for (let x = 1; x < canvas.width - 1; x++) {
            const i = (y * canvas.width + x) * 4;
            const r = pixels[i] / 255, g = pixels[i + 1] / 255, b = pixels[i + 2] / 255;
            const light = gray(x, y);
            const detail = Math.abs(gray(x + 1, y) - gray(x - 1, y)) + Math.abs(gray(x, y + 1) - gray(x, y - 1));
            const color = Math.max(r, g, b) - Math.min(r, g, b);
            const skyWeight = b > r * 1.08 && b > g * .97 && light > .42 ? .28 : 1;
            const weight = Math.pow(detail, 1.35) * skyWeight + color * .015 * skyWeight;
            total += weight; weightedX += (x + .5) / canvas.width * weight; weightedY += (y + .5) / canvas.height * weight;
          }
        }
        if (total > .05) {
          const centerX = weightedX / total * image.naturalWidth;
          const centerY = weightedY / total * image.naturalHeight;
          const coverScale = Math.max(frameSize().width / image.naturalWidth, frameSize().height / image.naturalHeight);
          const cropWidth = frameSize().width / coverScale;
          const cropHeight = frameSize().height / coverScale;
          // CSS object-position is the fraction of the overflow, not of the image.
          const overflowX = image.naturalWidth - cropWidth;
          const overflowY = image.naturalHeight - cropHeight;
          automatic.position_x = overflowX > .01 ? clamp((centerX - cropWidth / 2) / overflowX * 100) : 50;
          automatic.position_y = overflowY > .01 ? clamp((centerY - cropHeight / 2) / overflowY * 100) : 50;
        }
      } catch (_) { /* Blank or unreadable images retain the centered crop. */ }
      if (focalCropCache.size > 100) focalCropCache.clear();
      focalCropCache.set(key, automatic);
    }
    return {
      position_x: typeof prefs.position_x === 'number' && Number.isFinite(prefs.position_x) ? clamp(prefs.position_x) : automatic.position_x,
      position_y: typeof prefs.position_y === 'number' && Number.isFinite(prefs.position_y) ? clamp(prefs.position_y) : automatic.position_y,
      zoom: zoomValue(prefs.zoom),
      clock: prefs.clock || 'auto'
    };
  }

  function clockAppearance(image, prefs, position) {
    const key = `${image.src}:${prefs.position_x}:${prefs.position_y}:${zoomValue(prefs.zoom)}:${position}:${frameSize().width}x${frameSize().height}`;
    if (clockAppearanceCache.has(key)) return clockAppearanceCache.get(key);
    let strength = .15;
    let dark = false;
    try {
      const canvas = document.createElement('canvas');
      canvas.width = 96;
      canvas.height = Math.max(36, Math.round(96 * frameSize().height / frameSize().width));
      const ctx = canvas.getContext('2d', { willReadFrequently: true });
      drawPhotoComposition(ctx, canvas, image, prefs);
      const pixels = ctx.getImageData(0, 0, canvas.width, canvas.height).data;
      const gray = (x,y) => { const i = (y * canvas.width + x) * 4; return (pixels[i] * .2126 + pixels[i + 1] * .7152 + pixels[i + 2] * .0722) / 255; };
      const [left,top] = CLOCK_REGIONS[Math.max(0,POSITIONS.indexOf(position))];
      let total = 0, light = 0, edges = 0, lightPixels = 0;
      for (let y = Math.floor(top * canvas.height); y < Math.min(canvas.height - 1, (top + .25) * canvas.height); y++) {
        for (let x = Math.floor(left * canvas.width); x < Math.min(canvas.width - 1, (left + .29) * canvas.width); x++) {
          const value = gray(x,y);
          light += value;
          if (value > .45) lightPixels++;
          edges += Math.abs(value - gray(x + 1,y)) + Math.abs(value - gray(x,y + 1));
          total++;
        }
      }
      if (total) {
        // Use ink on predominantly light areas; mixed areas retain white type
        // and a local scrim so a bright patch cannot hide the rest of the clock.
        dark = light / total >= .62 && lightPixels / total >= .8;
        strength = dark ? 0 : Math.min(.62, .08 + light / total * .37 + edges / total * 1.2);
      }
    } catch (_) { /* A moderate local scrim also covers images that cannot be read. */ }
    if (clockAppearanceCache.size > 100) clockAppearanceCache.clear();
    const appearance = { dark, scrim: strength.toFixed(3) };
    clockAppearanceCache.set(key, appearance);
    return appearance;
  }

  function applyClockAppearance(clock, appearance) {
    clock.dataset.ink = appearance.dark ? 'dark' : 'light';
    clock.style.setProperty('--frame-clock-scrim', appearance.scrim);
  }

  function updateFrameClock(image, prefs) {
    const clock = $('frameClock');
    const placement = chooseClockPosition(image, prefs);
    clock.dataset.position = placement;
    applyClockAppearance(clock, clockAppearance(image, prefs, placement));
    scheduleActivityLayout();
  }

  // Score a tiny, already-cropped canvas. Quiet/darker areas give white clock type room.
  function chooseClockPosition(image, prefs) {
    if (POSITIONS.includes(prefs.clock)) return prefs.clock;
    const cacheKey = `${image.src}:${prefs.position_x}:${prefs.position_y}:${zoomValue(prefs.zoom)}:${frameSize().width}x${frameSize().height}`;
    if (placementCache.has(cacheKey)) return placementCache.get(cacheKey);
    let choice = 'top-left';
    try {
      const canvas = document.createElement('canvas');
      canvas.width = 120;
      canvas.height = Math.max(45, Math.round(120 * frameSize().height / frameSize().width));
      const ctx = canvas.getContext('2d', { willReadFrequently: true });
      drawPhotoComposition(ctx, canvas, image, prefs);
      const pixels = ctx.getImageData(0, 0, canvas.width, canvas.height).data;
      const gray = (x, y) => { const i = (y * canvas.width + x) * 4; return (pixels[i] * .2126 + pixels[i + 1] * .7152 + pixels[i + 2] * .0722) / 255; };
      const regions = CLOCK_REGIONS;
      let best = Infinity;
      regions.forEach(([x,y], index) => {
        let sum = 0, squares = 0, edges = 0, count = 0;
        const endX = Math.min(canvas.width - 1, Math.floor((x + .29) * canvas.width));
        const endY = Math.min(canvas.height - 1, Math.floor((y + .25) * canvas.height));
        for (let row = Math.floor(y * canvas.height); row < endY; row++) {
          for (let col = Math.floor(x * canvas.width); col < endX; col++) {
            const light = gray(col,row);
            sum += light; squares += light * light;
            edges += Math.abs(light - gray(col + 1,row)) + Math.abs(light - gray(col,row + 1));
            count++;
          }
        }
        if (!count) return;
        const mean = sum / count;
        const score = edges / count * 2.5 + (squares / count - mean * mean) + mean * .15 + (index > 2 ? .045 : index * .004);
        if (score < best) { best = score; choice = POSITIONS[index]; }
      });
    } catch (_) { /* Image analysis is optional; the scrim keeps the fallback readable. */ }
    if (placementCache.size > 100) placementCache.clear();
    placementCache.set(cacheKey, choice);
    return choice;
  }

  // Keep the clock anchored to the photo; activities use the space around it.
  let activityLayoutPending = false;
  function scheduleActivityLayout() {
    if (activityLayoutPending) return;
    activityLayoutPending = true;
    requestAnimationFrame(() => {
      activityLayoutPending = false;
      const rail = document.querySelector('.frame-bottom');
      const clock = $('frameClock');
      const surface = $('dashboardView').getBoundingClientRect();
      if (!surface.width || !surface.height) return;
      const position = clock.dataset.position || '';
      if (workspace.split) {
        const box = clock.getBoundingClientRect();
        const below = surface.bottom - box.bottom - 32;
        const above = box.top - surface.top - 32;
        const useBelow = below >= 72 || below >= above;
        rail.dataset.layout = 'pane';
        rail.style.cssText = `left:16px;right:16px;bottom:${useBelow ? 16 : surface.bottom - box.top + 16}px;max-height:${Math.max(52, useBelow ? below : above)}px`;
        return;
      }
      if (!position.startsWith('bottom-')) {
        rail.removeAttribute('data-layout');
        rail.style.cssText = '';
        return;
      }
      const box = clock.getBoundingClientRect();
      const gap = 24;
      const margin = surface.width * .05;
      const leftSpace = box.left - surface.left - gap - margin;
      const rightSpace = surface.right - box.right - gap - margin;
      let layout = 'above';
      let left = margin, right = margin, bottom = surface.height * .06;
      if (position === 'bottom-left' && rightSpace >= 250) {
        layout = 'right'; left = box.right - surface.left + gap;
      } else if (position === 'bottom-right' && leftSpace >= 250) {
        layout = 'left'; right = surface.right - box.left + gap;
      } else if (position === 'bottom-center' && Math.min(leftSpace, rightSpace) >= 250) {
        layout = 'split';
      } else {
        bottom = surface.bottom - box.top + gap;
      }
      rail.dataset.layout = layout;
      rail.style.cssText = `left:${left}px;right:${right}px;bottom:${bottom}px;--frame-side-left:${leftSpace}px;--frame-side-right:${rightSpace}px`;
    });
  }

  function updateActivities(data) {
    const weather = data.widgets?.weather || {};
    window.DashValueMotion.setText($('frameTemperature'), weather.temperature_f != null ? `${Math.round(weather.temperature_f)}°` : '—°');
    window.DashValueMotion.setText($('frameCondition'), weather.temperature_f != null ? (weather.condition || 'Weather') : 'Weather unavailable');
    const condition = (weather.condition || '').toLowerCase();
    $('frameWeatherIcon').className = `fa-solid ${/snow/.test(condition) ? 'fa-snowflake' : /rain|drizzle/.test(condition) ? 'fa-cloud-rain' : /thunder/.test(condition) ? 'fa-cloud-bolt' : /cloud|overcast/.test(condition) ? 'fa-cloud-sun' : /fog|mist/.test(condition) ? 'fa-smog' : 'fa-sun'}`;
    paintIcon($('frameWeatherIcon'));
    const music = data.apps?.spotify || data.widgets?.spotify || {};
    if (music.is_playing && music.track_name) lastMusicPlaying = Date.now();
    const showMusic = Boolean(music.track_name && (music.is_playing || (lastMusicPlaying && Date.now() - lastMusicPlaying < 30000)));
    $('frameMusic').hidden = !showMusic || (workspace.split && workspace.visibleApps.includes('spotify'));
    $('frameWeather').hidden = workspace.split && workspace.visibleApps.includes('weather');
    if (showMusic) {
      window.DashValueMotion.setText($('frameMusicTitle'), music.track_name);
      window.DashValueMotion.setText($('frameMusicArtist'), music.artist_name || '');
      window.DashValueMotion.setText($('frameMusicLabel'), music.is_playing ? 'NOW PLAYING' : 'PAUSED');
      const art = $('frameMusicArt');
      if (music.album_art_url && art.getAttribute('src') !== music.album_art_url) art.src = music.album_art_url;
      else if (!music.album_art_url) art.removeAttribute('src');
      $('frameMusicToggle').setAttribute('aria-label', music.is_playing ? 'Pause music' : 'Play music');
      $('frameMusicToggle').firstElementChild.className = `fa-solid ${music.is_playing ? 'fa-pause' : 'fa-play'}`;
      paintIcon($('frameMusicToggle').firstElementChild);
      $('frameMusicProgress').style.width = `${music.duration_ms ? Math.min(100,Math.max(0,(music.progress_ms || 0) / music.duration_ms * 100)) : 0}%`;
    }
    const timer = data.widgets?.timer || {};
    const hasTimer = Number.isFinite(timer.minutes) && Number.isFinite(timer.seconds);
    const remaining = hasTimer ? timer.minutes * 60 + timer.seconds : null;
    const phase = timer.running ? 'running' : remaining === 0 ? 'completed' : remaining > 0 && remaining < Number(timer.set_minutes) * 60 ? 'paused' : 'idle';
    if (phase !== 'completed') completedTimerDismissed = false;
    timerPhase = phase;
    $('frameTimer').hidden = phase === 'idle' || (phase === 'completed' && completedTimerDismissed) || (workspace.split && workspace.visibleApps.includes('timer'));
    $('frameTimer').classList.toggle('is-complete', phase === 'completed');
    window.DashValueMotion.setText($('frameTimerLabel'), phase === 'completed' ? 'TIME’S UP' : phase === 'paused' ? 'PAUSED' : 'TIMER');
    window.DashValueMotion.setText($('frameTimerTime'), timer.time_text || '00:00');
    $('frameTimerAction').setAttribute('aria-label', phase === 'completed' ? 'Dismiss finished timer' : phase === 'running' ? 'Pause timer' : 'Resume timer');
    $('frameTimerAction').firstElementChild.className = `fa-solid ${phase === 'completed' ? 'fa-xmark' : phase === 'running' ? 'fa-pause' : 'fa-play'}`;
    paintIcon($('frameTimerAction').firstElementChild);
    const sports = data.apps?.sports || {};
    const followed = new Set(sports.config?.favorite_team_ids || []);
    const game = (sports.games || []).find(game => ['live', 'delayed'].includes(game.status) && (followed.has(game.away?.id) || followed.has(game.home?.id))) || sports.live_followed_games?.[0] || window.DashWorkspace?.getState().session('sports')?.data;
    $('frameSports').hidden = !game || (workspace.split && workspace.visibleApps.includes('sports'));
    if (game) {
      window.DashValueMotion.setText($('frameSportsScore'), `${game.away?.abbreviation || 'MLB'} ${game.away?.score ?? '–'} · ${game.home?.abbreviation || ''} ${game.home?.score ?? '–'}`);
      window.DashValueMotion.setText($('frameSportsPhase'), game.status === 'live' ? game.league === 'nba' ? game.status_text : `${game.inning_half || 'Inning'} ${game.inning || ''}` : game.status_text || 'Delayed');
      window.DashValueMotion.setText($('frameSportsStatus'), sports.stale || sports.error ? 'LAST SCORE' : game.status === 'live' ? 'LIVE GAME' : 'GAME DELAYED');
    }
    scheduleActivityLayout();
  }

  function renderPhotos(container) {
    if (photosMount === container && $('framePhotosApp')) { updatePhotosApp(); return; }
    photosMount = container;
    editorPhotoId = activePhoto?.id || collection.photos[0]?.id || null;
    editorDirty = false;
    container.innerHTML = `<div class="frame-photos-app" id="framePhotosApp">
      <div class="frame-photos-intro"><div><h2>A new view, every day.</h2><p id="frameCollectionSummary">Your photos change every 15 minutes.</p></div><a class="frame-secondary" href="/frame-setup" target="_blank" rel="noopener"><i class="fa-solid fa-bolt" aria-hidden="true"></i> Set up daily photos <i class="fa-solid fa-arrow-up-right-from-square" aria-hidden="true"></i></a></div>
      <div class="frame-photo-layout"><div><div class="frame-photo-preview"><img id="framePreviewBlur" class="frame-photo-blur" alt="" aria-hidden="true" /><img id="framePreviewImage" alt="Selected photo crop preview" /><div id="framePreviewClock" class="frame-preview-clock" data-position="top-left"><small id="framePreviewDate"></small><span id="framePreviewTime"></span></div><div id="framePreviewForeground" class="frame-foreground" aria-hidden="true"><img alt="" /></div></div><div id="framePhotoThumbs" class="frame-photo-thumbs" aria-label="Choose a photo"></div><p id="framePhotosEmpty" class="frame-empty">Your frame is ready. Connect daily photos below, then send your first collection from Shortcuts.</p></div>
      <div class="frame-editor"><h3>Make room for the moment</h3><label class="frame-field"><span>Clock position</span><select id="frameClockChoice"><option value="auto">Automatic · find a quiet area</option><option value="top-left">Top left</option><option value="top-center">Top center</option><option value="top-right">Top right</option><option value="middle-left">Middle left</option><option value="middle-right">Middle right</option><option value="bottom-left">Bottom left</option><option value="bottom-center">Bottom center</option><option value="bottom-right">Bottom right</option></select></label><label class="frame-depth-choice" for="frameDepthChoice"><span>Depth effect</span><input id="frameDepthChoice" type="checkbox" aria-describedby="frameDepthStatus" /></label><p id="frameDepthStatus" class="frame-editor-note"></p><label class="frame-field"><span>Zoom <output id="frameZoomValue">100% · Fill</output></span><input id="frameZoom" type="range" min="25" max="300" step="1" value="100" aria-describedby="frameZoomHint" /></label><p id="frameZoomHint" class="frame-editor-note">100% fills the screen. Zoom in for a tighter crop, or out to reveal a blurred backdrop.</p><label class="frame-field"><span>Horizontal crop <output id="frameCropXValue">50%</output></span><input id="frameCropX" type="range" min="0" max="100" value="50" /></label><label class="frame-field"><span>Vertical crop <output id="frameCropYValue">50%</output></span><input id="frameCropY" type="range" min="0" max="100" value="50" /></label><p class="frame-editor-note">The frame finds a focal crop automatically. Adjust the sliders to choose your own; Reset restores the automatic crop and clock. Bottom clock positions move the widgets to make room.</p><div class="frame-editor-actions"><button id="frameSavePhoto" class="frame-primary">Save photo</button><button id="frameResetPhoto" class="frame-secondary">Reset</button></div><p id="framePhotoSaveStatus" class="frame-save-message" role="status"></p></div></div>
      <section class="frame-cloud"><div class="frame-cloud-heading"><div><h3>Daily photo connection</h3><p id="framePhotoSyncStatus">Checking your connection…</p></div><button id="frameSyncNow" class="frame-secondary"><i class="fa-solid fa-arrows-rotate" aria-hidden="true"></i> Sync now</button></div><form id="frameCloudForm" class="frame-cloud-fields"><label class="frame-field">Photo cloud URL<input id="frameCloudUrl" type="url" placeholder="https://your-deployment.convex.site" autocomplete="off" /></label><label class="frame-field">Photo token<input id="frameCloudToken" type="password" placeholder="Enter photo token" autocomplete="new-password" /></label><button class="frame-primary" type="submit">Save connection</button></form><p id="frameCloudSaveStatus" class="frame-save-message" role="status"></p></section>
    </div>`;
    hydrateIcons(container);
    $('frameClockChoice').addEventListener('change', () => updateEditorDraft(true));
    $('frameDepthChoice').addEventListener('change', () => updateEditorDraft(true));
    $('frameZoom').addEventListener('input', () => updateEditorDraft(false));
    $('frameCropX').addEventListener('input', () => updateEditorDraft(false));
    $('frameCropY').addEventListener('input', () => updateEditorDraft(false));
    $('frameSavePhoto').addEventListener('click', savePhotoPreferences);
    $('frameResetPhoto').addEventListener('click', () => {
      editorDraft = {};
      editorDirty = true;
      populateEditorControls();
      updatePreview();
      savePhotoPreferences();
    });
    $('frameCloudForm').addEventListener('submit', saveCloudConfig);
    $('frameSyncNow').addEventListener('click', syncNow);
    $('framePreviewImage').addEventListener('load', () => {
      $('framePreviewImage').dataset.loadedUrl = $('framePreviewImage').getAttribute('src');
      updatePreview();
    });
    updatePhotosApp(true);
    fetchConfig();
    refreshPhotos();
  }

  async function fetchConfig() {
    try {
      const response = await fetchWithTimeout('/api/frame/config', { cache: 'no-store' });
      if (!response.ok) throw new Error('Could not load photo settings');
      frameConfig = await response.json();
      if (!$('frameCloudUrl')) return;
      if (document.activeElement !== $('frameCloudUrl')) $('frameCloudUrl').value = frameConfig.cloud_url || '';
      $('frameCloudToken').placeholder = frameConfig.token_configured ? 'Token saved · leave blank to keep' : 'Enter photo token';
    } catch (error) {
      if ($('frameCloudSaveStatus')) setMessage('frameCloudSaveStatus', error.message, true);
    }
  }

  function updatePhotosStatus() {
    if (!$('framePhotoSyncStatus')) return;
    const status = collection.status || {};
    const count = collection.photos.length;
    $('frameCollectionSummary').textContent = count ? `${count} photo${count === 1 ? '' : 's'} in this collection · a fresh view every 15 minutes` : 'Your photos change every 15 minutes.';
    $('framePhotoSyncStatus').textContent = status.syncing ? 'Fetching your latest collection…' : photoConnectionError || status.last_error || (status.configured ? `${count ? `${count} photo${count === 1 ? '' : 's'} ready` : 'Connected · waiting for your first collection'}${status.last_sync ? ' · last synced ' + formatSyncTime(status.last_sync) : ''}` : 'Connect your photo collection to get started.');
    $('framePhotoSyncStatus').classList.toggle('frame-error', Boolean(photoConnectionError || status.last_error));
  }

  function formatSyncTime(value) {
    const date = typeof value === 'number' ? new Date(value < 1e12 ? value * 1000 : value) : new Date(value);
    return Number.isNaN(date.getTime()) ? 'recently' : date.toLocaleTimeString([], { hour:'numeric', minute:'2-digit' });
  }

  function updatePhotosApp(force = false) {
    if (!$('framePhotosApp')) return;
    updatePhotosStatus();
    const signature = collection.photos.map(p => p.id).join(',');
    const thumbs = $('framePhotoThumbs');
    if (thumbs.dataset.signature !== signature) {
      thumbs.dataset.signature = signature;
      thumbs.innerHTML = collection.photos.map((photo, index) => `<button class="frame-photo-thumb" data-photo-id="${html(photo.id)}" aria-label="Edit photo ${index + 1}" aria-pressed="${photo.id === editorPhotoId}"><img src="${html(photo.url)}" alt="" loading="lazy" /></button>`).join('');
      thumbs.querySelectorAll('button').forEach(button => button.addEventListener('click', () => {
        if (editorSaving) return;
        editorPhotoId = button.dataset.photoId;
        editorDirty = false;
        setMessage('framePhotoSaveStatus', '');
        updatePhotosApp(true);
      }));
      if (!collection.photos.some(p => p.id === editorPhotoId)) {
        editorPhotoId = collection.photos[0]?.id || null;
        editorDirty = false;
        force = true;
      }
    }
    $('framePhotosEmpty').hidden = Boolean(collection.photos.length);
    ['frameClockChoice','frameZoom','frameCropX','frameCropY','frameSavePhoto','frameResetPhoto'].forEach(id => { $(id).disabled = !editorPhotoId || editorSaving; });
    $('frameDepthChoice').disabled = editorSaving || !collection.photos.find(p => p.id === editorPhotoId)?.foreground?.url;
    if (force || !editorDirty) {
      const photo = collection.photos.find(p => p.id === editorPhotoId);
      editorDraft = preferences(photo);
      populateEditorControls();
      updatePreview();
    }
    thumbs.querySelectorAll('button').forEach(button => button.setAttribute('aria-pressed', String(button.dataset.photoId === editorPhotoId)));
  }

  function populateEditorControls(values = editorDraft) {
    $('frameClockChoice').value = values.clock || 'auto';
    $('frameDepthChoice').checked = editorDraft.depth === true;
    $('frameDepthChoice').disabled = editorSaving || !collection.photos.find(p => p.id === editorPhotoId)?.foreground?.url;
    $('frameZoom').value = zoomValue(values.zoom);
    $('frameZoomValue').textContent = `${Math.round(zoomValue(values.zoom))}%${zoomValue(values.zoom) === 100 ? ' · Fill' : ''}`;
    $('frameCropX').value = clamp(values.position_x);
    $('frameCropY').value = clamp(values.position_y);
    $('frameCropXValue').textContent = `${Math.round(clamp(values.position_x))}%`;
    $('frameCropYValue').textContent = `${Math.round(clamp(values.position_y))}%`;
  }

  function updateEditorDraft(clockOnly = false) {
    editorDraft = clockOnly ? { ...editorDraft, depth: $('frameDepthChoice').checked, clock: $('frameClockChoice').value } : { ...editorDraft, depth: $('frameDepthChoice').checked, zoom: zoomValue($('frameZoom').value), position_x: clamp($('frameCropX').value), position_y: clamp($('frameCropY').value), clock: $('frameClockChoice').value };
    editorDirty = true;
    populateEditorControls();
    updatePreview();
    setMessage('framePhotoSaveStatus', 'Unsaved changes');
  }

  function updatePreview() {
    const photo = collection.photos.find(p => p.id === editorPhotoId);
    const preview = $('framePreviewImage');
    preview.parentElement.style.aspectRatio = `${frameSize().width} / ${frameSize().height}`;
    if (photo && preview.getAttribute('src') !== photo.url) preview.src = photo.url;
    if (!photo) preview.removeAttribute('src');
    const resolved = preview.naturalWidth && preview.dataset.loadedUrl === photo?.url ? resolvePhotoPreferences(preview, editorDraft) : { zoom: zoomValue(editorDraft.zoom), position_x: clamp(editorDraft.position_x), position_y: clamp(editorDraft.position_y), clock: editorDraft.clock || 'auto' };
    applyPhotoGeometry(preview, preview, resolved);
    const blur = $('framePreviewBlur');
    if (photo) blur.src = photo.url;
    else blur.removeAttribute('src');
    blur.classList.toggle('is-active', Boolean(photo) && resolved.zoom < 100);
    populateEditorControls(resolved);
    updatePreviewClock();
    updatePreviewForeground(photo, preview, resolved);
    updateClock();
  }

  async function updatePreviewForeground(photo, preview, resolved) {
    const version = ++previewVersion;
    const layer = $('framePreviewForeground');
    const note = $('frameDepthStatus');
    if (!photo?.foreground?.url) {
      layer.classList.remove('is-active');
      note.textContent = 'Send a foreground cutout from Shortcuts to enable depth for this photo.';
      return;
    }
    if (editorDraft.depth !== true) {
      layer.classList.remove('is-active');
      note.textContent = 'Place the clock behind the subject. Adjust its position to choose the overlap.';
      return;
    }
    if (!preview.naturalWidth || preview.dataset.loadedUrl !== photo.url) {
      layer.classList.remove('is-active');
      note.textContent = 'Loading preview…';
      return;
    }
    // Clear a previous photo's mask immediately; crop edits keep their current one.
    if (layer.querySelector('img').getAttribute('src') !== photo.url) layer.classList.remove('is-active');
    note.textContent = 'Loading depth preview…';
    const foreground = await loadForeground(photo, preview);
    if (version !== previewVersion || !layer.isConnected) return;
    setForeground(layer, photo, resolved, foreground);
    note.textContent = foreground ? 'Clock behind subject. Adjust its position to choose the overlap.' : 'The cutout could not be loaded or aligned. Showing the original photo.';
  }

  function updatePreviewClock() {
    const preview = $('framePreviewImage');
    if (!preview) return;
    const loaded = preview.complete && preview.naturalWidth && preview.dataset.loadedUrl === preview.getAttribute('src');
    const resolved = loaded ? resolvePhotoPreferences(preview, editorDraft) : editorDraft;
    const position = loaded ? chooseClockPosition(preview, resolved) : (POSITIONS.includes(editorDraft.clock) ? editorDraft.clock : 'top-left');
    $('framePreviewClock').dataset.position = position;
    applyClockAppearance($('framePreviewClock'), loaded ? clockAppearance(preview, resolved, position) : { dark: false, scrim: '.15' });
    const scale = preview.parentElement.clientWidth / frameSize().width;
    const clock = $('framePreviewClock');
    const timeStyle = getComputedStyle($('frameTime'));
    const dateStyle = getComputedStyle($('frameDate'));
    // Scale a full-size clock as a unit. Re-sizing font glyphs independently can
    // change kerning/optical metrics and misrepresent where the subject overlaps.
    const horizontal = position.endsWith('center') ? 'center' : position.endsWith('right') ? 'right' : 'left';
    clock.style.transformOrigin = `${horizontal} ${position.startsWith('bottom') ? 'bottom' : 'top'}`;
    clock.style.transform = `${horizontal === 'center' ? 'translateX(-50%) ' : ''}scale(${scale})`;
    clock.style.width = `${$('frameClock').getBoundingClientRect().width}px`;
    clock.style.setProperty('--preview-clock-scale', 1);
    $('framePreviewTime').style.fontSize = timeStyle.fontSize;
    $('framePreviewTime').style.lineHeight = timeStyle.lineHeight;
    $('framePreviewDate').style.fontSize = dateStyle.fontSize;
    $('framePreviewDate').style.lineHeight = dateStyle.lineHeight;
    $('framePreviewDate').style.marginLeft = '5px';
  }

  function setMessage(id, message, error = false) {
    if (!$(id)) return;
    $(id).textContent = message;
    $(id).classList.toggle('frame-error', error);
  }

  async function postConfig(body) {
    const response = await fetchWithTimeout('/api/frame/config', { method:'POST', headers:{ 'Content-Type':'application/json' }, body:JSON.stringify(body) });
    const result = await response.json();
    if (!response.ok || result.ok === false || result.error) throw new Error(result.error || 'Could not save photo settings');
    return result;
  }

  async function writePhotoPreferences(id, values, merge = false) {
    const body = { photo_preferences: { [id]: values } };
    if (merge) body.merge_photo_preferences = true;
    const result = await postConfig(body);
    collection.photo_preferences[id] = result.photo_preferences[id];
    preferenceRevision++;
  }

  async function savePhotoPreferences() {
    if (!editorPhotoId || editorSaving) return;
    const id = editorPhotoId;
    const draft = { ...editorDraft };
    editorSaving = true;
    updatePhotosApp();
    setMessage('framePhotoSaveStatus','Saving…');
    try {
      await writePhotoPreferences(id, draft);
      editorDirty = false;
      activeKey = '';
      selectScheduledPhoto();
      setMessage('framePhotoSaveStatus','Saved for this photo');
    } catch (error) { setMessage('framePhotoSaveStatus',error.message,true); }
    finally { editorSaving = false; updatePhotosApp(); }
  }

  async function saveCloudConfig(event) {
    event.preventDefault();
    const submit = event.currentTarget.querySelector('button[type="submit"]');
    submit.disabled = true;
    const body = { cloud_url:$('frameCloudUrl').value.trim(), sync_now:true };
    if ($('frameCloudToken').value.trim()) body.token = $('frameCloudToken').value.trim();
    setMessage('frameCloudSaveStatus','Saving connection…');
    try {
      await postConfig(body);
      $('frameCloudToken').value = '';
      setMessage('frameCloudSaveStatus','Connection saved. Your collection will appear after it syncs.');
      await fetchConfig();
      await refreshPhotos();
    } catch (error) { setMessage('frameCloudSaveStatus',error.message,true); }
    finally { if (submit.isConnected) submit.disabled = false; }
  }

  async function syncNow() {
    const button = $('frameSyncNow');
    button.disabled = true;
    setMessage('frameCloudSaveStatus','Checking for new photos…');
    try {
      await postConfig({ sync_now:true });
      await refreshPhotos();
      setMessage('frameCloudSaveStatus','Sync requested. This collection stays visible while new photos load.');
    } catch (error) { setMessage('frameCloudSaveStatus',error.message,true); }
    finally { if (button.isConnected) button.disabled = false; }
  }

  function renderLiveCrop(prefs) {
    const { image, foreground, blur } = cropEdit;
    applyPhotoGeometry(image, image, prefs);
    if (foreground.classList.contains('is-active')) {
      applyPhotoGeometry(foreground.firstElementChild, image, prefs, foreground);
    }
    blur.classList.toggle('is-active', prefs.zoom < 100);
  }

  function openCropEditor() {
    const view = $('dashboardView');
    const image = $(`framePhoto${activeLayer}`);
    if (!image.naturalWidth || document.hidden || bridge.isOverlayOpen()
        || view.closest('[inert],[hidden]') || document.querySelector('dialog[open]')) return;
    // Keep this exact layer, even if a rotation or newly arrived cutout is loading.
    loadVersion++;
    pendingKey = '';
    pendingPhotoId = null;
    cropEdit = {
      id: activePhoto.id, image,
      foreground: $(`frameForeground${activeLayer}`), blur: $(`frameBlur${activeLayer}`),
      initial: activeCrop, draft: { ...activeCrop }, saving: false
    };
    syncRotationPause();
    view.classList.remove('controls-visible');
    view.classList.add('is-adjusting');
    setMessage('frameCropStatus', 'Drag to move · Pinch to zoom');
    $('frameCropBar').hidden = false;
    $('frameCropSave').focus({ preventScroll:true });
  }

  function closeCropEditor({ saved = false } = {}) {
    if (!saved) {
      renderLiveCrop(cropEdit.initial);
      updateFrameClock(cropEdit.image, cropEdit.initial);
    }
    cropEdit = null;
    $('frameCropBar').hidden = true;
    const view = $('dashboardView');
    view.classList.remove('is-adjusting');
    if (!bridge.isOverlayOpen() && !view.closest('[inert],[hidden]')) view.focus({ preventScroll:true });
    selectScheduledPhoto();
  }

  async function saveLiveCrop() {
    if (!cropEdit || cropEdit.saving) return;
    const { id, draft, initial } = cropEdit;
    const changes = {};
    for (const key of ['position_x', 'position_y', 'zoom']) {
      if (Math.abs(draft[key] - initial[key]) > .005) changes[key] = Math.round(draft[key] * 100) / 100;
    }
    if (!Object.keys(changes).length) { closeCropEditor(); return; }
    cropEdit.saving = true;
    $('frameCropSave').disabled = $('frameCropCancel').disabled = true;
    setMessage('frameCropStatus', 'Saving…');
    try {
      await writePhotoPreferences(id, changes, true);
      closeCropEditor({ saved:true });
    } catch {
      cropEdit.saving = false;
      setMessage('frameCropStatus', 'Couldn’t save. Tap Save to retry.', true);
    } finally {
      $('frameCropSave').disabled = $('frameCropCancel').disabled = false;
    }
  }

  function contactCenter(points) {
    const [first, second] = points.values();
    if (!second) return { ...first, distance:0 };
    return { x:(first.x + second.x) / 2, y:(first.y + second.y) / 2,
      distance:Math.hypot(second.x - first.x, second.y - first.y) };
  }

  function moveLiveCrop(before, after, bounds) {
    const { image, draft } = cropEdit;
    const photo = photoGeometry(image, draft, bounds.width, bounds.height);
    const zoom = before.distance > 0 ? zoomValue(draft.zoom * after.distance / before.distance) : draft.zoom;
    const scale = zoom / draft.zoom;
    // Keep the same image pixel under the finger or pinch midpoint as it moves.
    const left = after.x - bounds.left - (before.x - bounds.left - photo.x) * scale;
    const top = after.y - bounds.top - (before.y - bounds.top - photo.y) * scale;
    const roomX = bounds.width - photo.width * scale, roomY = bounds.height - photo.height * scale;
    if (Math.abs(roomX) > .01) draft.position_x = clamp(100 * left / roomX);
    if (Math.abs(roomY) > .01) draft.position_y = clamp(100 * top / roomY);
    draft.zoom = zoom;
    renderLiveCrop(draft);
  }

  function bindPhotoGestures() {
    const view = $('dashboardView');
    const controls = 'button,a,input,select,textarea,[role="button"],#frameChrome,.frame-glass,#frameCropBar';
    const points = new Map();
    let holdTimer, start, suppressClick = false;
    function cancelHold() { clearTimeout(holdTimer); start = null; }

    view.addEventListener('pointerdown', event => {
      if (event.button !== 0 || event.target.closest(controls) || !activePhoto) return;
      if (!points.size) suppressClick = Boolean(cropEdit);
      if (cropEdit?.saving) return;
      const point = { x:event.clientX, y:event.clientY };
      points.set(event.pointerId, point);
      view.setPointerCapture(event.pointerId);
      if (cropEdit) return;
      cancelHold();
      if (points.size > 1) { suppressClick = true; return; }
      start = point;
      const id = activePhoto.id;
      holdTimer = setTimeout(() => {
        suppressClick = true;
        if (activePhoto?.id === id) openCropEditor();
        start = null;
      }, 500);
    });
    view.addEventListener('pointermove', event => {
      if (!points.has(event.pointerId)) return;
      const before = contactCenter(points);
      const point = { x:event.clientX, y:event.clientY };
      points.set(event.pointerId, point);
      if (cropEdit && !cropEdit.saving) moveLiveCrop(before, contactCenter(points), view.getBoundingClientRect());
      else if (start && Math.hypot(point.x - start.x, point.y - start.y) > 10) {
        cancelHold();
        suppressClick = true;
      }
    });
    function endPointer(event) {
      if (event.type === 'lostpointercapture' && event.target !== view) return;
      if (!points.delete(event.pointerId)) return;
      cancelHold();
      if (event.type !== 'pointerup') suppressClick = true;
      if (!points.size && cropEdit && !cropEdit.saving) updateFrameClock(cropEdit.image, cropEdit.draft);
    }
    for (const type of ['pointerup','pointercancel','lostpointercapture']) view.addEventListener(type, endPointer);
    window.addEventListener('blur', () => { cancelHold(); points.clear(); });
    view.addEventListener('contextmenu', event => {
      if (activePhoto && !event.target.closest(controls)) event.preventDefault();
    });
    view.addEventListener('click', event => {
      if (cropEdit || event.target.closest('#frameCropBar')) return;
      showControls();
      if (event.button === 0 && !event.target.closest(controls) && !(suppressClick && event.detail)) advancePhoto();
    });
    $('frameCropCancel').addEventListener('click', () => closeCropEditor());
    $('frameCropSave').addEventListener('click', saveLiveCrop);
  }

  function init(api) {
    bridge = api;
    $('frameAppsGrid').innerHTML = APPS.map(([id,label,icon]) => `<button class="frame-app-tile" data-app="${id}"><i class="${icon}" aria-hidden="true"></i><span>${label}</span></button>`).join('');
    hydrateIcons($('dashboardView'));
    hydrateIcons($('frameAppsDialog'));
    document.querySelectorAll('.frame-settings-entry').forEach(hydrateIcons);
    $('frameAppsGrid').querySelectorAll('button').forEach(button => button.addEventListener('click', () => { closeApps(); bridge.openApp(button.dataset.app); }));
    $('btnOpenApps').addEventListener('click', openApps);
    $('frameCloseApps').addEventListener('click', closeApps);
    $('frameAppsDialog').addEventListener('click', event => {
      const rect = $('frameAppsDialog').getBoundingClientRect();
      if (event.target === $('frameAppsDialog') && (event.clientX < rect.left || event.clientX > rect.right || event.clientY < rect.top || event.clientY > rect.bottom)) closeApps();
    });
    $('frameAppsDialog').addEventListener('close', showControls);
    bindPhotoGestures();
    $('dashboardView').addEventListener('focusin', showControls);
    $('dashboardView').addEventListener('keydown', event => {
      if (cropEdit) {
        if (event.key === 'Escape') {
          event.preventDefault();
          event.stopPropagation();
          if (!cropEdit.saving) closeCropEditor();
        }
        return;
      }
      showControls();
      if (event.target === $('dashboardView') && (event.key === 'Enter' || event.key === ' ')) { event.preventDefault(); $('btnOpenApps').focus(); }
      if (event.target === $('dashboardView') && event.key === 'ArrowRight') { event.preventDefault(); advancePhoto(); }
    });
    $('frameWeather').addEventListener('click', () => bridge.openApp('weather'));
    $('frameSportsOpen').addEventListener('click', () => bridge.openApp('sports'));
    $('frameMusicOpen').addEventListener('click', () => bridge.openApp('spotify'));
    $('frameMusicToggle').addEventListener('click', () => bridge.sendAction('spotify_toggle'));
    $('frameMusicArt').addEventListener('error', () => $('frameMusicArt').removeAttribute('src'));
    $('frameTimerOpen').addEventListener('click', () => bridge.openApp('timer'));
    $('frameTimerAction').addEventListener('click', () => {
      if (timerPhase === 'completed') { completedTimerDismissed = true; updateActivities(latestData); }
      else bridge.sendAction('timer_toggle');
    });
    const layoutObserver = new ResizeObserver(scheduleActivityLayout);
    ['dashboardView', 'frameClock', 'frameWeather', 'frameMusic', 'frameTimer', 'frameSports'].forEach(id => layoutObserver.observe($(id)));
    new ResizeObserver(resizeFrame).observe($('dashboardView'));
    if (christmasLights) new ResizeObserver(drawChristmasLights).observe(christmasLights);
    window.addEventListener('resize', resizeFrame);
    document.addEventListener('visibilitychange', () => { if (!document.hidden) { updateClock(); refreshPhotos(); } });
    updateClock();
    refreshPhotos();
    setInterval(updateClock,1000);
    setInterval(refreshPhotos,30000);
  }

  window.DashFrame = { init, update(data) { latestData = data; syncRotationPause(); updateActivities(data); }, setConnection, renderPhotos, showControls, closeApps, syncRotationPause, isAdjustingPhoto: () => Boolean(cropEdit), resize: resizeFrame, setWorkspace(next) {
    if (JSON.stringify(next) === JSON.stringify(workspace)) return;
    workspace = next; updateActivities(latestData); resizeFrame();
  } };
})();
