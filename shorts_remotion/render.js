const { bundle } = require("@remotion/bundler");
const { renderFrames, selectComposition } = require("@remotion/renderer");
const path = require("path");
const fs = require("fs");
const { execSync } = require("child_process");

const OUTPUT_DIR = path.resolve("../shorts_pipeline/output/remotion");
const DATA_DIR = path.resolve("./public/data");

const CLIPS = [
  "s01-semantic",
  "s02-semantic",
  "s03-semantic",
  "s04-semantic",
  "s05-semantic",
];

async function renderOne(serveUrl, clipId) {
  const finalOutput = path.join(OUTPUT_DIR, `${clipId}_short.mp4`);
  if (fs.existsSync(finalOutput)) {
    console.log(`  [SKIP] ${clipId} (exists)`);
    return;
  }

  const dataPath = path.join(DATA_DIR, `${clipId}.json`);
  const clipData = JSON.parse(fs.readFileSync(dataPath, "utf-8"));

  // 1. Select composition (overlay-only, transparent bg)
  const composition = await selectComposition({
    serveUrl,
    id: clipId.replace(/_/g, "-"),
    inputProps: clipData,
  });

  // 2. Render PNG frames with alpha
  const framesDir = path.join(OUTPUT_DIR, `${clipId}_frames`);
  fs.mkdirSync(framesDir, { recursive: true });

  console.log(`  [FRAMES] ${clipId}: ${composition.durationInFrames} frames...`);
  const start = Date.now();

  await renderFrames({
    composition,
    serveUrl,
    imageFormat: "png",
    outputDir: framesDir,
    inputProps: clipData,
    concurrency: 4,
  });

  const renderTime = ((Date.now() - start) / 1000).toFixed(1);
  console.log(`  [FRAMES DONE] ${renderTime}s`);

  // 3. Composite: overlay PNG sequence onto 9:16 video
  const videoInput = path.resolve(`./public/clips/${clipId}.mp4`);
  const overlayInput = path.join(framesDir, "element-%03d.png");

  console.log(`  [COMPOSITE] video + overlays...`);
  const compStart = Date.now();

  const compositeCmd = [
    "ffmpeg", "-y",
    `-i "${videoInput}"`,
    "-framerate 30",
    `-i "${overlayInput}"`,
    "-filter_complex", '"[0:v][1:v]overlay=0:0:format=auto,format=yuv420p"',
    "-c:v", "libx264", "-preset", "fast", "-crf", "21",
    "-c:a", "copy",
    `"${finalOutput}"`
  ].join(" ");

  execSync(compositeCmd, { stdio: "inherit" });

  const compTime = ((Date.now() - compStart) / 1000).toFixed(1);
  const sizeMB = (fs.statSync(finalOutput).size / (1024 * 1024)).toFixed(1);

  console.log(`  [OK] ${clipId}: render ${renderTime}s + composite ${compTime}s = ${sizeMB}MB\n`);

  // Cleanup frames
  fs.rmSync(framesDir, { recursive: true, force: true });
}

async function main() {
  fs.mkdirSync(OUTPUT_DIR, { recursive: true });

  console.log("Bundling Remotion...");
  const serveUrl = await bundle({
    entryPoint: path.resolve("./src/index.ts"),
    webpackOverride: (config) => config,
  });
  console.log("Bundle ready.\n");

  const singleClip = process.argv[2];
  const clipsToRender = singleClip ? [singleClip] : CLIPS;

  for (const clipId of clipsToRender) {
    try {
      await renderOne(serveUrl, clipId);
    } catch (e) {
      console.error(`  [FAIL] ${clipId}: ${e.message}`);
    }
  }

  console.log("Done!");
}

main().catch(console.error);
