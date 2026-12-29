import { test } from 'node:test';
import assert from 'node:assert/strict';
import {
  mkdtemp,
  readFile,
  writeFile,
  rm,
  mkdir,
  readdir,
} from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join, resolve } from 'node:path';
import { spawnSync } from 'node:child_process';
import { randomUUID } from 'node:crypto';
import { seal, open } from '../web/crypto.mjs';

test('encrypted boundary survives interruption, bad credentials, truncation and outage without logging secrets', async (t) => {
  const cwd = await mkdtemp(join(tmpdir(), 'radar-test-'));
  t.after(() => rm(cwd, { recursive: true, force: true }));
  await mkdir(join(cwd, 'web'));
  const key = randomUUID(),
    marker = randomUUID(),
    mailMarker = randomUUID(),
    apiMarker = randomUUID();
  const path = join(cwd, 'web/data.enc.json');
  const previous = {
    jobs: [
      { title: marker, url: 'https://example.org/1', firstSeen: '2020-01-01' },
      { url: { malformed: true } },
    ],
    lastSync: '2026-01-01',
  };
  const original = JSON.stringify(await seal(previous, key));
  await writeFile(path, original);
  async function execute(code, password = key) {
    await writeFile(
      join(cwd, 'sync_jobs.py'),
      `import json,os,sys
assert 'RADAR_PASSWORD' not in os.environ and 'RADAR_SEED' not in os.environ
p=sys.argv[-1]
data=json.load(open(p))
data['coverage']={'activeUrls':data['jobs'][0]['title']}
print(data['jobs'][0]['title'])
print(os.environ.get('JOOBLE_ID_KEY',''))
data['sources']=[{'status':'unavailable','found':0}]
${code}
json.dump(data,open(p,'w'))
`,
    );
    const result = spawnSync(
      process.execPath,
      [resolve('scripts/sync-encrypted.mjs')],
      {
        cwd,
        encoding: 'utf8',
        env: {
          ...process.env,
          RADAR_PASSWORD: password,
          RADAR_SEED: marker,
          JOOBLE_ID_KEY: apiMarker,
          RADAR_ALERT_REFRESH_TOKEN: mailMarker,
          TMPDIR: cwd,
        },
      },
    );
    for (const secret of [key, marker, password, apiMarker, mailMarker])
      assert.ok(!(result.stdout + result.stderr).includes(secret));
    assert.deepEqual((await readdir(cwd)).sort(), ['sync_jobs.py', 'web']);
    assert.deepEqual(await readdir(join(cwd, 'web')), ['data.enc.json']);
    if (result.status === 0)
      assert.match(result.stdout, /SYNC_COUNTS .*"jooble":/);
    if (code.includes('viaPublisher')) {
      const report = JSON.parse(result.stdout.split('SYNC_COUNTS ')[1].split('\n')[0]);
      assert.deepEqual(report.jooble.publishers, { LinkedIn: 1 });
      assert.deepEqual(report.jooble.issues, { id: 4 });
      assert.equal(report.jooble.partial, 1);
    }
    return result.status;
  }
  for (const [code, password] of [
    ['', randomUUID()],
    ['sys.exit(1)'],
    ["data['unexpected']=os.environ.get('JOOBLE_ID_KEY')"],
    ["data['unexpected']=os.environ.get('RADAR_ALERT_REFRESH_TOKEN')"],
    ["data['jobs']=[]"],
    ["data['jobs']=[{}]"],
    [
      "data['sources']=[{'source':'Himalayas','status':'ok'}];data['lastSync']='today'",
    ],
    [
      "data['sources']=[{'status':'ok'}];data['jobs'][0]['url']='https://example.org/2'",
    ],
    ["data['sources']=[{'status':'ok'}];data['jobs'][0]['firstSeen']='now'"],
  ]) {
    assert.equal(await execute(code, password), 1);
    assert.ok((await readFile(path, 'utf8')) === original);
  }
  assert.equal(await execute(''), 0);
  const data = await open(JSON.parse(await readFile(path, 'utf8')), key);
  assert.ok(data.jobs[0].title === marker);
  assert.equal(data.lastSync, previous.lastSync);
  assert.equal(data.sources[0].status, 'unavailable');
  assert.equal(
    await execute(
      "data['sources']=[{'source':'BCA','status':'ok','found':1}];data['jobs'].append({'title':'Analyst','company':'Example','url':'https://example.org/new'})",
    ),
    0,
  );
  assert.equal(await execute(
    "data['sources']=[{'source':'Jooble Indonesia','partial':True,'status':'parse_error','found':1,'viaPublisher':{'LinkedIn':1,'Kalibrr':-1,'other':4},'issues':{'link':data['jobs'][0]['title'],'id':4}}]",
  ), 0);
  const next = await open(JSON.parse(await readFile(path, 'utf8')), key);
  assert.equal(next.jobs.length, 3);
  assert.deepEqual(next.jobs.slice(0, 2), previous.jobs);
});
