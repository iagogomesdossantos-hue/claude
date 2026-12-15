// Renderiza index.html quadro a quadro e gera leaf-grafico.mp4 (1920x1080, 30fps)
const { chromium } = require('playwright');
const { execFileSync } = require('child_process');
const fs = require('fs'), path = require('path');
const [,, framesDir, outFile] = process.argv;
(async () => {
  fs.mkdirSync(framesDir, { recursive: true });
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1920, height: 1080 }, deviceScaleFactor: 1 });
  await p.addInitScript(() => { window.__RECORD = true; });
  await p.goto('file://' + path.join(__dirname, 'index.html'));
  await p.evaluate(() => document.fonts.ready);
  const fps = 30, dur = await p.evaluate(() => window.DURATION);
  const n = Math.round(fps * dur);
  for (let i = 0; i <= n; i++) {
    await p.evaluate(t => setT(Math.min(t, window.DURATION)), i / fps);
    await p.screenshot({ path: path.join(framesDir, 'f' + String(i).padStart(4, '0') + '.png') });
  }
  await b.close();
  execFileSync('ffmpeg', ['-y', '-framerate', String(fps), '-i', path.join(framesDir, 'f%04d.png'),
    '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '16', '-movflags', '+faststart', outFile], { stdio: 'inherit' });
})();
