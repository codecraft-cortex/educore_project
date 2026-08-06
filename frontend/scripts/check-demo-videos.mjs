#!/usr/bin/env node
/**
 * Ensures demo videos in public/videos stay within the 100 MB limit
 * and use a known extension.
 */
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const videosDir = path.resolve(__dirname, '../public/videos');
const MAX_BYTES = 100 * 1024 * 1024;
const ALLOWED = new Set([
  '.mp4',
  '.webm',
  '.ogg',
  '.ogv',
  '.mov',
  '.m4v',
  '.mkv',
  '.avi',
  '.wmv',
]);

if (!fs.existsSync(videosDir)) {
  console.log('check:demo-videos — no public/videos folder, skip');
  process.exit(0);
}

const files = fs
  .readdirSync(videosDir)
  .filter((name) => !name.startsWith('.') && name !== 'README.md');

let failed = false;

for (const name of files) {
  const full = path.join(videosDir, name);
  const stat = fs.statSync(full);
  if (!stat.isFile()) continue;

  const ext = path.extname(name).toLowerCase();
  if (!ALLOWED.has(ext)) {
    console.error(`✗ ${name}: extension "${ext || '(none)'}" not allowed`);
    failed = true;
    continue;
  }

  if (stat.size > MAX_BYTES) {
    const mb = (stat.size / (1024 * 1024)).toFixed(1);
    console.error(`✗ ${name}: ${mb} MB exceeds 100 MB — use YouTube/Vimeo or compress`);
    failed = true;
    continue;
  }

  const mb = (stat.size / (1024 * 1024)).toFixed(1);
  console.log(`✓ ${name} (${mb} MB)`);
}

if (failed) {
  process.exit(1);
}

console.log(
  files.length
    ? 'check:demo-videos — ok'
    : 'check:demo-videos — no video files yet (ok)',
);
