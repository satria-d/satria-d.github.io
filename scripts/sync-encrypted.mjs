import { readFile, writeFile, mkdtemp, rm, rename } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { spawnSync } from 'node:child_process';
import { seal, open } from '../web/crypto.mjs';
import { gunzipSync } from 'node:zlib';
import { isDeepStrictEqual } from 'node:util';
import { randomUUID } from 'node:crypto';

const password = process.env.RADAR_PASSWORD;
const target = 'web/data.enc.json';
const temp = target + '.' + randomUUID() + '.tmp';
if (!password || password.length < 16)
  throw Error('Missing or invalid sync credential.');
const dir = await mkdtemp(join(tmpdir(), 'radar-'));
const path = join(dir, 'jobs.json');

async function load() {
  let raw;
  try {
    raw = await readFile(target, 'utf8');
  } catch (e) {
    if (e.code !== 'ENOENT') throw e;
    if (!process.env.RADAR_SEED) return { jobs: [] };
    return JSON.parse(
      gunzipSync(Buffer.from(process.env.RADAR_SEED, 'base64')).toString(
        'utf8',
      ),
    );
  }
  return open(JSON.parse(raw), password);
}

try {
  const previous = await load();
  if (!Array.isArray(previous.jobs)) throw Error();
  await writeFile(path, JSON.stringify(previous), { mode: 0o600 });
  const childEnv = {
    PATH: process.env.PATH,
    HOME: process.env.HOME,
    PYTHONUTF8: '1',
    RADAR_ALERT_USER: process.env.RADAR_ALERT_USER || '',
    RADAR_ALERT_CLIENT_ID: process.env.RADAR_ALERT_CLIENT_ID || '',
    RADAR_ALERT_CLIENT_SECRET: process.env.RADAR_ALERT_CLIENT_SECRET || '',
    RADAR_ALERT_REFRESH_TOKEN: process.env.RADAR_ALERT_REFRESH_TOKEN || '',
    JOOBLE_ID_KEY: process.env.JOOBLE_ID_KEY || '',
  };
  const run = spawnSync('python', ['sync_jobs.py', '--path', path], {
    stdio: 'ignore',
    env: childEnv,
    timeout: 480000,
  });
  if (run.status !== 0) throw Error();
  const plain = await readFile(path, 'utf8');
  if (
    [
      childEnv.JOOBLE_ID_KEY,
      childEnv.RADAR_ALERT_USER,
      childEnv.RADAR_ALERT_CLIENT_ID,
      childEnv.RADAR_ALERT_CLIENT_SECRET,
      childEnv.RADAR_ALERT_REFRESH_TOKEN,
    ].some((value) => value.length >= 8 && plain.includes(value))
  )
    throw Error();
  const data = JSON.parse(plain);
  if (
    !Array.isArray(data.jobs) ||
    data.jobs.length < previous.jobs.length ||
    !Array.isArray(data.sources) ||
    !data.sources.length
  )
    throw Error();
  // The merger is append-only. Count checks alone miss replacement or
  // reordering of an equally sized history after a successful fetch.
  for (const [i, old] of previous.jobs.entries()) {
    const next = data.jobs[i];
    if (
      !old ||
      typeof old !== 'object' ||
      typeof old.url !== 'string' ||
      !old.url
    ) {
      if (!isDeepStrictEqual(old, next)) throw Error();
      continue;
    }
    if (
      old.url !== next?.url ||
      (old.firstSeen && !isDeepStrictEqual(old.firstSeen, next.firstSeen))
    )
      throw Error();
  }
  const success = data.sources.some(
    (s) =>
      !s.cooldown &&
      s.source !== 'Himalayas' &&
      (s.status === 'ok' || s.found > 0),
  );
  if (!success) {
    if (
      !isDeepStrictEqual(previous.jobs, data.jobs) ||
      data.lastSync !== (previous.lastSync ?? null)
    )
      throw Error();
    console.warn(
      '::warning::All automatic sources unavailable. History and last sync preserved.',
    );
  }
  // Do not re-encrypt on a run that made no attempts.
  if (data.sources.some((s) => !s.cooldown && s.status !== 'manual')) {
    const encrypted = await seal(data, password);
    if (!isDeepStrictEqual(await open(encrypted, password), data))
      throw Error();
    const serialized = JSON.stringify(encrypted) + '\n';
    await writeFile(temp, serialized, { flag: 'wx', flush: true });
    if ((await readFile(temp, 'utf8')) !== serialized) throw Error();
    await rename(temp, target);
  }
  const failed = data.sources.filter(
    (s) => !['ok', 'manual'].includes(s.status),
  ).length;
  if (failed)
    console.warn('::warning::Automatic sources needing attention: ' + failed);
  // Only bounded numeric counters from this run. No records or free text.
  const stats = (row, fields) => Object.fromEntries(fields.flatMap(k =>
    Number.isSafeInteger(row?.[k]) && row[k] >= 0 ? [[k, row[k]]] : []));
  const source = data.sources.find(s => s.source === 'Jooble Indonesia');
  const jooble = source?.cooldown ? undefined : source;
  const priority = ['Aktuaria', 'Graduate Programs', 'MT / ODP'];
  console.log('SYNC_COUNTS ' + JSON.stringify({
    ...stats(data.coverage, ['attempted', 'successful', 'activeUrls', 'estimatedUnique',
      'newGroups', 'overlap', 'uniqueRecent', 'graduateSignals', 'pendingReview', 'newGraduateGroups']),
    previousReview: stats(data.coverage?.previousReview, ['reported','reconstructed','reobserved','nowEligible','talentPool','publisherClosed','applicationUnconfirmed','staleListing','ageOrMissingDate']),
    newGraduates: stats(data.coverage?.newGraduates, priority),
    newByCategory: stats(data.coverage?.newByCategory, priority),
    explicitGraduates: stats(data.coverage?.explicitGraduates, priority),
    lokrMathGraduates: stats(data.coverage?.mathGraduates, priority),
    categories: stats(data.coverage?.categories, ['Aktuaria','Asuransi','Underwriting','Graduate Programs','MT / ODP','Risk & Kredit','Perbankan','Data & BI','Consulting & Advisory']),
    ...Object.fromEntries(['ButuhKerja.ID','Lokr','Deloitte','ITS Career Center','Indosat Ooredoo Hutchison','Info Loker Banten','PFI Mega Life','MSIG Indonesia','RWI Consulting','Atlas Reinsurance Broker','Bank Sinarmas','CAR Life Insurance','Freehire', 'FLIN', 'KPMG', 'WTW · Karier', 'Marsh · Karier'].map(name => {
      const info = data.sources.find(s => s.source === name);
      return [name, !info || info.cooldown ? {} : {
        ...stats(info, ['reviewLinkedIn','reviewJobStreet','proofChecks','confirmed','estimatedUnique', 'exclusive', 'checked', 'completedQueries', 'invalidRows', 'publisherIds', 'rechecked', 'withdrawn']),
        publishers: stats(info.viaPublisher, ['JobStreet', 'LinkedIn']),
      }];
    })),
    jooble: {
      configured: Number(!!source),
      cooldown: Number(source?.cooldown === true),
      partial: Number(jooble?.partial === true),
      ...(Number.isFinite(Date.parse(source?.retryAt)) && {
        retryInMinutes: Math.max(0, Math.ceil((Date.parse(source.retryAt) - Date.now()) / 60000)),
      }),
      ...stats(jooble, ['apiRequests', 'completedQueries', 'checked', 'matchedRows', 'awayRows',
        'recoveredLocalDelay', 'usableRows', 'estimatedUnique', 'uniqueJobs', 'invalidRows', 'repeatedIds', 'exclusive', 'http']),
      issues: stats(jooble?.issues, ['missing_company', 'missing_snippet', 'missing_link',
        'missing_location', 'missing_title', 'link', 'row', 'id', 'type', 'other']),
      linkTypes: stats(jooble?.linkTypes, ['unsafe', 'region', 'external', 'redirect', 'path']),
      publishers: stats(jooble?.viaPublisher, ['JobStreet', 'LinkedIn', 'Kalibrr']),
    },
  }));
  console.log('Sync complete. Encrypted history checked.');
} catch {
  console.error(
    'Encrypted sync failed. Check credentials, snapshot integrity and collector availability.',
  );
  process.exitCode = 1;
} finally {
  await rm(temp, { force: true });
  await rm(dir, { recursive: true, force: true });
}
