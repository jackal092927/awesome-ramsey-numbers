// Render the share images from the generated chart: assets/social-card.png and assets/descent.mp4.
//
// Needs Google Chrome and two npm packages, installed outside the repository:
//   npm i --prefix /tmp/ramsey-media playwright-core@1.57.0 mp4-muxer@5.1.3
//   NODE_PATH=/tmp/ramsey-media/node_modules node scripts/media.js
// Run python3 scripts/progress.py --write first. The MP4 is H.264, 1920x960, for posting on social media.
const { chromium } = require('playwright-core');
const fs = require('fs');
const path = require('path');

const ROOT = path.resolve(__dirname, '..');
const W = 1280, H = 640, SCALE = 1.5, FPS = 30, SECONDS = 8.5, SLOW = 0.8;

(async () => {
  const browser = await chromium.launch({ channel: 'chrome' });
  const card = await browser.newPage({ viewport: { width: W, height: H } });
  await card.goto('file://' + path.join(ROOT, 'assets/social-card.svg'));
  await card.screenshot({ path: path.join(ROOT, 'assets/social-card.png') });

  // Seek the CSS animations of the README chart frame by frame.
  const stage = await browser.newPage({ viewport: { width: W, height: H }, deviceScaleFactor: SCALE });
  const svg = fs.readFileSync(path.join(ROOT, 'assets/descent.svg'), 'utf8');
  await stage.setContent(`<!DOCTYPE html><body style="margin:0;background:#0f1115">${svg}</body>`);
  await stage.waitForTimeout(300);
  await stage.evaluate(() => document.getAnimations().forEach(a => a.pause()));

  // WebCodecs needs a secure context, so the encoder runs in a file page.
  const blank = path.join(require('os').tmpdir(), 'ramsey-media-blank.html');
  fs.writeFileSync(blank, '<!DOCTYPE html><title>encoder</title>');
  const enc = await browser.newPage();
  await enc.goto('file://' + blank);
  await enc.addScriptTag({ path: path.join(path.dirname(require.resolve('mp4-muxer')), 'mp4-muxer.js') });
  const w = Math.round(W * SCALE), h = Math.round(H * SCALE);
  const status = await enc.evaluate(async ({ w, h, FPS }) => {
    const cfg = { codec: 'avc1.640028', width: w, height: h, bitrate: 8e6, framerate: FPS };
    if (!(await VideoEncoder.isConfigSupported(cfg)).supported) return 'H.264 encoding is not supported';
    window.muxer = new Mp4Muxer.Muxer({ target: new Mp4Muxer.ArrayBufferTarget(), video: { codec: 'avc', width: w, height: h }, fastStart: 'in-memory' });
    window.encoder = new VideoEncoder({ output: (c, m) => muxer.addVideoChunk(c, m), error: e => { throw e; } });
    encoder.configure(cfg);
    return 'ok';
  }, { w, h, FPS });
  if (status !== 'ok') throw new Error(status);
  const frames = Math.round(SECONDS * FPS);
  for (let i = 0; i < frames; i++) {
    await stage.evaluate(t => document.getAnimations().forEach(a => { a.currentTime = t; }), (i / FPS) * 1000 * SLOW);
    const png = (await stage.screenshot({ type: 'png' })).toString('base64');
    await enc.evaluate(async ({ png, i, FPS }) => {
      const bmp = await createImageBitmap(await (await fetch('data:image/png;base64,' + png)).blob());
      const frame = new VideoFrame(bmp, { timestamp: Math.round(i * 1e6 / FPS), duration: Math.round(1e6 / FPS) });
      encoder.encode(frame, { keyFrame: i % (FPS * 2) === 0 });
      frame.close(); bmp.close();
      while (encoder.encodeQueueSize > 4) await new Promise(r => setTimeout(r, 5));
    }, { png, i, FPS });
  }
  const b64 = await enc.evaluate(async () => {
    await encoder.flush(); muxer.finalize();
    const buf = new Uint8Array(muxer.target.buffer);
    let s = '';
    for (let i = 0; i < buf.length; i += 0x8000) s += String.fromCharCode(...buf.subarray(i, i + 0x8000));
    return btoa(s);
  });
  fs.writeFileSync(path.join(ROOT, 'assets/descent.mp4'), Buffer.from(b64, 'base64'));
  await browser.close();
  console.log(`assets/social-card.png, assets/descent.mp4 (${frames} frames)`);
})().catch(e => { console.error(e); process.exit(1); });
