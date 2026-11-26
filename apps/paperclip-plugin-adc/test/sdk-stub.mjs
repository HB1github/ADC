// Nur fuer Tests: ersetzt @paperclipai/plugin-sdk, damit der echte Worker ohne Paperclip laeuft.
export const definePlugin = (plugin) => plugin;
export const runWorker = () => {};
