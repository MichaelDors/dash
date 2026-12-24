(() => {
  const messages = {
    checking: "Checking Spotify authorization…",
    connected: "Connected ✔",
    not_connected: "Enter your Spotify Client ID and Secret to connect.",
    reauthorize: "Spotify authorization expired or was revoked. Reconnect in Settings.",
    invalid_client: "Spotify rejected the app credentials. Check the Client ID and Secret.",
    unauthorized: "Spotify rejected the refreshed access token (401). Retrying shortly.",
    forbidden: "Spotify denied playback access (403). Check account access and permissions.",
    network: "Cannot reach Spotify. Check the network.",
    temporary: "Spotify is temporarily unavailable.",
    rate_limit: "Spotify rate limit reached (429).",
    quota: "Spotify app quota exceeded (429). Playback updates are suspended.",
    storage: "Could not save Spotify authorization. Check storage and file permissions.",
    success: "Spotify connected successfully.",
    cancelled: "Spotify authorization cancelled.",
    expired: "Spotify sign-in expired or was rejected. Verify the redirect URI and try again.",
    failed: "Spotify authorization failed. Check the redirect URI and try again."
  };
  window.spotifyMessage = key => Object.prototype.hasOwnProperty.call(messages, key) ? messages[key] : "";
  const wide = !!document.getElementById("cfgSpotifyForm");
  const field = name => document.getElementById((wide ? "cfgSpotify" : "spotify") + name);
  const form = field("Form");
  const status = field("Status");
  if (!form || !status) return;
  const uri = field("RedirectUri");
  const button = form.querySelector("button");
  form.style.display = "flex";
  status.setAttribute("role", "status");
  let busy = false;
  let initialized = false;
  let last = {};
  let error = "";
  function render(data) {
    last = data;
    if (!initialized && uri && !uri.value && document.activeElement !== uri && data.redirect_uri !== undefined) {
      uri.value = data.redirect_uri || "";
      initialized = true;
    }
    if (busy) return;
    const state = data.state || (data.authenticated ? "connected" : "not_connected");
    const delay = data.retry_after ? " Retrying in " + data.retry_after + "s." : "";
    status.textContent = error || window.spotifyMessage(state) + delay;
    status.style.color = !error && state === "connected" ? (wide ? "var(--accent-green)" : "var(--accent-color)") : "var(--text-muted)";
    if (button?.lastChild?.nodeType === Node.TEXT_NODE) {
      const label = data.configured ? " Reconnect Spotify" : " Connect Spotify";
      if (button.lastChild.data !== label) button.lastChild.data = label;
    }
    for (const name of ["ClientId", "ClientSecret"]) {
      const input = field(name);
      if (input && data.configured) input.placeholder = name === "ClientId" ? "Client ID (saved)" : "Client Secret (saved)";
    }
  }
  window.updateSpotifySettings = render;
  form.addEventListener("input", event => {
    if (event.target === uri) initialized = true;
    error = "";
  });
  form.addEventListener("submit", async event => {
    event.preventDefault();
    if (busy) return;
    busy = true;
    error = "";
    status.textContent = "Connecting to Spotify…";
    try {
      const value = name => field(name)?.value.trim() || "";
      const response = await fetch("/api/spotify/config", {
        method: "POST", headers: {"Content-Type": "application/json"},
        body: JSON.stringify({client_id: value("ClientId"), client_secret: value("ClientSecret"),
          redirect_uri: value("RedirectUri"), wide})
      });
      const data = await response.json();
      if (response.ok && data.auth_url?.startsWith("https://accounts.spotify.com/authorize?")) {
        window.location.assign(data.auth_url);
        return;
      }
      error = response.status === 403 ? "Check the Dash proxy host configuration." : "Enter both app credentials, or leave both blank to reuse saved credentials.";
    } catch {
      error = "Cannot reach Dash. Try connecting again.";
    }
    busy = false;
    render(last);
  });
  window.addEventListener("pageshow", () => { busy = false; });
  const url = new URL(location.href);
  const result = url.searchParams.get("spotify");
  if (result) {
    url.searchParams.delete("spotify");
    history.replaceState(history.state, "", url);
  }
  async function check(showResult) {
    try {
      const res = await fetch("/api/spotify/status", {cache: "no-store"});
      if (!res.ok) throw new Error();
      const data = await res.json();
      render(data);
      if (showResult && result) {
        const notice = document.createElement("div");
        notice.setAttribute("role", "alert");
        notice.style.cssText = "position:fixed;top:1rem;left:50%;transform:translateX(-50%);z-index:2147483647;background:#18241e;color:white;padding:1rem;border-radius:12px;max-width:90vw";
        notice.textContent = window.spotifyMessage(result === "success" && !data.authenticated ? data.state : result);
        if (result !== "success") notice.textContent = "Spotify sign-in unsuccessful. " + notice.textContent;
        document.body.append(notice);
        setTimeout(() => notice.remove(), 12000);
      }
    } catch {
      if (!busy) status.textContent = "Cannot check Spotify status. Try again.";
    }
  }
  check(true);
  if (!wide) setInterval(() => check(false), 5000);
})();
