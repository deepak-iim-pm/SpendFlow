"use strict";
/* Local boot + versioned SQLite snapshot synchronization.
   The approved enterprise UI remains in app.js and enterprise.js. */
(function () {
  const status = document.getElementById("storage-status");
  const retry = document.getElementById("storage-retry");
  const app = document.getElementById("app");
  let revision = 0, workspace = null, pending = null;
  let saving = false, failed = null, booted = false;
  const clone = value => JSON.parse(JSON.stringify(value));
  function show(message, state, detail = "") {
    status.textContent = message;
    status.dataset.state = state;
    status.title = detail || message;
    retry.hidden = state !== "error";
    retry.textContent = failed === "conflict" ? "Reload latest" : booted ? "Retry save" : "Retry connection";
  }
  function loadScript(src) {
    return new Promise((resolve, reject) => {
      const script = document.createElement("script");
      script.src = src;
      script.onload = resolve;
      script.onerror = () => reject(new Error("Unable to load " + src));
      document.body.appendChild(script);
    });
  }
  async function flush() {
    if (saving || failed || !pending) return;
    saving = true;
    show("Saving locally…", "saving");
    try {
      while (pending) {
        const snapshot = pending;
        pending = null;
        try {
          const res = await fetch("/api/workspace", {
            method: "PUT", headers: {"Content-Type":"application/json"},
            body: JSON.stringify({revision, workspace:snapshot})
          });
          if (res.status === 409) {
            failed = "conflict";
            throw new Error("Another tab changed these records. Reload to use the latest version.");
          }
          if (!res.ok) throw new Error("Database write failed (HTTP " + res.status + ").");
          const result = await res.json();
          if (!Number.isSafeInteger(result.revision)) throw new Error("Unexpected database response.");
          revision = result.revision;
        } catch (error) {
          // Keep the most recent unsaved state rather than overwrite it with an older snapshot.
          if (!pending) pending = snapshot;
          failed = failed || "network";
          show("Changes not saved", "error", error.message);
          return;
        }
      }
      show("Saved locally", "saved", "Business records are saved to the local SQLite database.");
    } finally {
      saving = false;
    }
  }
  window.SpendFlowLocal = {
    getWorkspace() { return workspace === null ? null : clone(workspace); },
    saveWorkspace(value) {
      workspace = clone(value);
      pending = workspace;
      if (!failed) void flush();
    }
  };
  async function start() {
    show("Connecting…", "saving");
    try {
      const res = await fetch("/api/workspace", {cache:"no-store"});
      if (!res.ok) throw new Error("Unable to access the local database (" + res.status + ").");
      const data = await res.json();
      if (!Number.isSafeInteger(data.revision) || data.revision < 0) {
        throw new Error("Unexpected database response.");
      }
      revision = data.revision;
      workspace = data.workspace;
      failed = null;
      show(workspace ? "Saved locally" : "Local database ready", "saved");
      await loadScript("app.js");
      await loadScript("enterprise.js");
      booted = true;
      if (failed) show("Changes not saved", "error");
    } catch (error) {
      failed = "network";
      show("Connection failed", "error", error.message);
      app.innerHTML = '<section class="panel ws-detail"><h1>Could not load the local workspace</h1><p>Keep the Python server running, then use Retry connection in the header.</p><p>Open the dashboard using the address printed in your terminal.</p></section>';
    }
  }
  retry.addEventListener("click", () => {
    if (!booted) { location.reload(); return; }
    if (failed === "conflict") {
      if (confirm("Discard unsaved changes in this tab and reload the latest saved workspace?")) {
        pending = null;
        failed = null;
        location.reload();
      }
    } else {
      failed = null;
      void flush();
    }
  });
  window.addEventListener("beforeunload", event => {
    if (saving || pending) {
      event.preventDefault();
      event.returnValue = "";
    }
  });
  void start();
})();
