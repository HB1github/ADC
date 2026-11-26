import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

/**
 * Der Host laedt fuer alle Slots genau eine Datei und importiert sie als Blob-URL
 * (ui/src/plugins/slots.tsx). Dort werden nur bare Specifier auf Shim-URLs umgeschrieben;
 * relative Importe wie "./board.js" kann der Browser in einem Blob nicht aufloesen.
 * Deshalb wird der UI-Einstiegspunkt gebuendelt. React und das SDK bleiben external und
 * kommen zur Laufzeit aus der Bruecke des Hosts - das Bundle bringt keine eigene React-Kopie mit.
 */
const here = dirname(fileURLToPath(import.meta.url));
const root = join(here, "..");

let build;
try {
  ({ build } = await import("esbuild"));
} catch {
  console.error(
    "esbuild fehlt. Es kommt aus dem Paperclip-Workspace (bereits transitiv vorhanden);\n" +
      "im Plugin-Ordner bauen: npm run build  (bzw. pnpm --filter <plugin> build).",
  );
  process.exit(1);
}

await build({
  entryPoints: [join(root, "src/ui/index.tsx")],
  outfile: join(root, "dist/ui/index.js"),
  bundle: true,
  format: "esm",
  platform: "browser",
  target: "es2022",
  jsx: "automatic",
  external: ["react", "react-dom", "react-dom/client", "react/jsx-runtime", "@paperclipai/plugin-sdk/ui"],
  logLevel: "warning",
});
