(function () {
  'use strict';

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

  const strand = document.createElement('div');
  strand.id = 'frameChristmasLights';
  strand.className = 'frame-christmas-lights';
  strand.setAttribute('aria-hidden', 'true');
  strand.hidden = true;
  strand.innerHTML = '<canvas class="frame-light-cord"></canvas><div class="frame-light-bulbs"></div>';

  // A modal and its backdrop paint above even fixed, high-z-index siblings.
  // Keep the same viewport-sized strand in the active picker's top layer.
  function placeStrand() {
    const dialogs = document.querySelectorAll('dialog[open]');
    const host = dialogs[dialogs.length - 1] || document.body;
    if (strand.parentElement !== host) host.appendChild(strand);
  }

  let calendarTimer;
  function updateSeason() {
    const now = new Date();
    strand.toggleAttribute('hidden', !isChristmasLightSeason(now));
    clearTimeout(calendarTimer);
    const untilNextMinute = (60 - now.getSeconds()) * 1000 - now.getMilliseconds();
    calendarTimer = setTimeout(updateSeason, untilNextMinute);
  }

  placeStrand();
  new MutationObserver(changes => {
    if (changes.some(change => change.target.tagName === 'DIALOG')) placeStrand();
  }).observe(document.body, { subtree:true, attributes:true, attributeFilter:['open'] });
  new ResizeObserver(drawChristmasLights).observe(strand);
  document.addEventListener('visibilitychange', () => { if (!document.hidden) updateSeason(); });
  window.addEventListener('pageshow', updateSeason);
  updateSeason();
})();
