// Nur fuer Tests: die Quellen importieren "./x.js" (so baut tsc); ohne Build liegt daneben "x.ts".
import { existsSync } from "node:fs";
import { registerHooks } from "node:module";

registerHooks({
  resolve(specifier, context, next) {
    if (specifier === "@paperclipai/plugin-sdk") return { url: new URL("./sdk-stub.mjs", import.meta.url).href, shortCircuit: true };
    if (specifier.startsWith(".") && specifier.endsWith(".js")) {
      const ts = new URL(specifier.slice(0, -3) + ".ts", context.parentURL);
      if (!existsSync(new URL(specifier, context.parentURL)) && existsSync(ts)) return next(ts.href, context);
    }
    return next(specifier, context);
  },
});
