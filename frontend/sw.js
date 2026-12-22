// No caching on purpose, so you never see a stale version.
// Push reminders will be added here later.
self.addEventListener("install", () => self.skipWaiting());
self.addEventListener("activate", event => event.waitUntil(self.clients.claim()));
