// Use the packaged canonical renderer and its unmodified strict verifier.
// A scoped stylesheet corrects the bundled 100vw top-bar scrollbar overflow.
// No plugin files, chart renderer, metrics, or verification rules are changed.
import { dirname, resolve } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { writeFileSync } from 'node:fs';

const plugin = process.argv[2];
if (!plugin) throw new Error('Usage: node deliver_briefing.mjs <data-analytics-plugin-root>');
const scripts = resolve(plugin, 'skills/build-report/scripts');
const { buildPortableArtifact, readPackagedReaderRuntime } = await import(pathToFileURL(resolve(scripts,'build_portable_artifact.mjs')));
const { deliverPortableArtifact } = await import(pathToFileURL(resolve(scripts,'deliver_portable_artifact.mjs')));
const here = dirname(fileURLToPath(import.meta.url));
const out = resolve(here, '../coauthor-executive');
const runtimeFix = `<style data-roho-renderer-fix="scrollbar-safe-topbar">
.dashboard-shell > .analytics-top-bar {
  width: calc(100% + var(--ds-gutter) + var(--ds-gutter));
  margin-left: calc(-1 * var(--ds-gutter));
  margin-right: calc(-1 * var(--ds-gutter));
}
</style>`;
const fallbackFix = `<style data-roho-fallback-fix="scrollbar-safe-topbar">
@media screen {
  .portable-fallback > .portable-page-header {
    width: calc(100% + 64px); margin-left: -32px; margin-right: -32px;
  }
}
@media screen and (max-width: 600px) {
  .portable-fallback > .portable-page-header {
    width: calc(100% + 32px); margin-left: -16px; margin-right: -16px;
  }
}
</style>`;
const packagedRuntime = readPackagedReaderRuntime().html;
// The bundled script itself contains HTML strings; target the real final head.
const headEnd = packagedRuntime.lastIndexOf('</head>');
if (headEnd < 0) throw new Error('Packaged reader has no closing head');
const runtime = packagedRuntime.slice(0,headEnd) + runtimeFix + packagedRuntime.slice(headEnd);
const receipt = await deliverPortableArtifact({
  inputPath: resolve(out,'artifact.json'),
  outputPath: resolve(out,'ROHO_Research_Briefing.html'),
  screenshotPath: resolve(out,'qa-failure.png'),
}, {build: (input, options = {}) => {
  const html = buildPortableArtifact(input, {...options, runtimeHtml:runtime}).replace('</head>', fallbackFix + '</head>');
  writeFileSync(resolve(out,'preview.html'), html);
  return html;
}});
writeFileSync(resolve(out,'delivery-receipt.json'), JSON.stringify(receipt,null,2) + '\n');
console.log(JSON.stringify(receipt));
if (!receipt.ok) process.exitCode = 1;
