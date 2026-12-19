const { contextBridge } = require('electron');
contextBridge.exposeInMainWorld('localAgentDesktop', {
  isDesktopApp: true,
  version: '0.1.0',
});
