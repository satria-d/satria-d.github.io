// Reject plaintext files and unexpected assets before publishing the web root.
import { readFile, readdir, lstat } from 'node:fs/promises';
import { join } from 'node:path';
import { ITERATIONS } from '../web/crypto.mjs';
const root = 'web';
const required = [
  'app.mjs',
  'crypto.mjs',
  'model.mjs',
  'description.mjs',
  'index.html',
  'style.css',
  'fonts.css',
  'data.enc.json',
];
const files = await readdir(root, { recursive: true });
if (!required.every((name) => files.includes(name)))
  throw Error('Incomplete Pages bundle');
for (const file of files) {
  if (
    (await lstat(join(root, file))).isSymbolicLink() ||
    !(
      required.includes(file) ||
      file === 'fonts' ||
      /^fonts\/(font-\d+\.woff|[a-z]+-OFL\.txt)$/.test(file)
    )
  )
    throw Error('Unexpected Pages asset');
}
const html = await readFile('web/index.html', 'utf8');
if (
  !html.includes("script-src 'self'") ||
  !html.includes("connect-src 'self'") ||
  !html.includes('src="app.mjs"')
)
  throw Error('Missing application or policy');
let data;
try {
  data = JSON.parse(await readFile('web/data.enc.json', 'utf8'));
} catch {
  throw Error('Unreadable envelope');
}
if (
  Object.keys(data || {})
    .sort()
    .join() !== 'ciphertext,iterations,iv,kdf,salt,v' ||
  data.v !== 1 ||
  data.kdf !== 'PBKDF2-SHA256' ||
  data.iterations !== ITERATIONS ||
  Buffer.from(data.salt, 'base64').length !== 32 ||
  Buffer.from(data.iv, 'base64').length !== 12 ||
  Buffer.from(data.ciphertext, 'base64').length <= 16
)
  throw Error('Invalid encrypted envelope');
console.log('Pages bundle and encrypted envelope verified.');
