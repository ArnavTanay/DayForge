// Lets reminders show on phones, and opens the app when one is tapped
self.addEventListener('notificationclick', e => {
  e.notification.close();
  e.waitUntil(clients.matchAll({ type: 'window' }).then(all => all[0] ? all[0].focus() : clients.openWindow('/')));
});
