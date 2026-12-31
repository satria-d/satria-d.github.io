import { test } from 'node:test';
import assert from 'node:assert/strict';
import { cp, mkdtemp, readFile, rm, writeFile, mkdir } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { spawnSync } from 'node:child_process';
import { randomUUID } from 'node:crypto';
import { seal } from '../web/crypto.mjs';

const workflow = await readFile('.github/workflows/pages.yml', 'utf8');
const [verify, rest] = workflow.split('\n  prepare:');
const [prepare, publish] = rest.split('\n  publish:');

test('PR isolation and stale revision guards on collection, deployment and retry', async () => {
  assert.doesNotMatch(
    verify,
    /secrets\.|write|sync-encrypted|coverage_sample|sample_public|JOOBLE_ID_KEY/,
  );
  for (const job of [prepare, publish])
    assert.ok(
      job.includes(
        "github.ref == 'refs/heads/main' && github.event_name != 'pull_request'",
      ),
    );
  assert.doesNotMatch(prepare, /pages: write|id-token: write/);
  assert.doesNotMatch(publish, /contents: write|secrets\./);
  assert.match(prepare, /deployment: false/);
  assert.equal(workflow.match(/persist-credentials: false/g)?.length, 3);
  // Evaluate the actual ref comparisons against a fake GitHub response.
  const guards = [
    ...workflow.matchAll(
      /const \{data\} = await github\.rest\.git\.getRef[^\n]+\n +if [^\n]+/g,
    ),
  ];
  assert.equal(guards.length, 3);
  for (const [script] of guards) {
    const AsyncFunction = Object.getPrototypeOf(async () => {}).constructor;
    const check = new AsyncFunction(
      'github',
      'core',
      'context',
      'process',
      script.replace(
        /\$\{\{ needs\.prepare\.outputs\.revision \}\}/g,
        'expected',
      ),
    );
    for (const sha of ['expected', 'superseded']) {
      let failed = false;
      const github = {
        rest: {
          git: {
            async getRef({ ref }) {
              assert.equal(ref, 'heads/main');
              return { data: { object: { sha } } };
            },
          },
        },
      };
      await check(
        github,
        {
          setFailed: () => {
            failed = true;
          },
        },
        { repo: {}, sha: 'expected' },
        { env: { EXPECTED_REVISION: 'expected' } },
      );
      assert.equal(failed, sha !== 'expected');
    }
  }
});

test('offline Pages packaging and data commit use only the checked snapshot and reject concurrent updates', async (t) => {
  const root = await mkdtemp(join(tmpdir(), 'radar-git-'));
  t.after(() => rm(root, { recursive: true, force: true }));
  const cwd = join(root, 'work');
  await mkdir(cwd);
  await cp('web', join(cwd, 'web'), {
    recursive: true,
    filter: (p) => !p.endsWith('data.enc.json'),
  });
  await cp('scripts/check-pages.mjs', join(cwd, 'scripts/check-pages.mjs'));
  const path = join(cwd, 'web/data.enc.json');
  const data = await seal({ jobs: [] }, randomUUID());
  const write = (d) => writeFile(path, JSON.stringify(d));
  await write(data);
  const env = {
    PATH: process.env.PATH,
    HOME: root,
    GIT_CONFIG_NOSYSTEM: '1',
    GIT_ALLOW_PROTOCOL: 'file',
    GITHUB_OUTPUT: join(root, 'out'),
  };
  function git(...args) {
    const r = spawnSync('git', args, { cwd, encoding: 'utf8', env });
    assert.equal(r.status, 0, r.stderr);
    return r.stdout.trim();
  }
  git('init', '-b', 'simulation');
  git('init', '--bare', join(root, 'origin.git'));
  git('remote', 'add', 'origin', join(root, 'origin.git'));
  git('add', '.');
  git(
    '-c',
    'user.name=test',
    '-c',
    'user.email=test@example.org',
    'commit',
    '-m',
    'fixture',
  );
  git('push', 'origin', 'simulation');
  const original = git('rev-parse', 'HEAD');
  const script = prepare
    .split('id: save')[1]
    .split('run: |')[1]
    .split('\n      - uses:')[0];
  assert.ok(script.includes('HEAD:refs/heads/main'));
  const run = (event, release = "false") =>
    spawnSync(
      'bash',
      [
        '-c',
        script.replace('HEAD:refs/heads/main', 'HEAD:refs/heads/simulation'),
      ],
      { cwd, env: { ...env, GITHUB_EVENT_NAME: event, RELEASE_SYNC: release } },
    ).status;
  assert.equal(run('push'), 0);
  assert.equal(git('rev-parse', 'HEAD'), original);
  await write({ ...data, iv: data.iv + '!!!' });
  assert.notEqual(run('schedule'), 0);
  await write(await seal({ jobs: [{}] }, randomUUID()));
  const unexpected = join(cwd, 'web/jobs.json');
  await writeFile(unexpected, '{}');
  assert.notEqual(run('schedule'), 0);
  await rm(unexpected);
  assert.notEqual(run('push'), 0);
  git('restore', '--staged', 'web/data.enc.json');
  await writeFile(join(cwd, 'other'), 'ignored');
  assert.ok(prepare.includes("startsWith(github.event.head_commit.message, '[radar-sync] ')"));
  assert.equal(run('push', 'true'), 0);
  const revision = git('rev-parse', 'HEAD');
  assert.notEqual(revision, original);
  assert.equal(
    git('diff', '--name-only', original, revision),
    'web/data.enc.json',
  );
  assert.equal(git('rev-parse', 'origin/simulation'), revision);
  assert.ok(
    (await readFile(env.GITHUB_OUTPUT, 'utf8')).endsWith(
      'revision=' + revision + '\n',
    ),
  );
  // Restore just the application from a known-good revision. The latest data must survive.
  const latestData = await readFile(path);
  git('switch', '-c', 'rollback', revision);
  await writeFile(join(cwd, 'web/app.mjs'), 'throw Error()');
  git('add', 'web/app.mjs');
  git(
    '-c',
    'user.name=test',
    '-c',
    'user.email=test@example.org',
    'commit',
    '-m',
    'simulate regression',
  );
  git(
    'restore',
    '--source=' + original,
    '--staged',
    '--worktree',
    '--',
    'web/app.mjs',
  );
  git(
    '-c',
    'user.name=test',
    '-c',
    'user.email=test@example.org',
    'commit',
    '-m',
    'restore application only',
  );
  assert.deepEqual(await readFile(path), latestData);
  assert.equal(
    git('rev-parse', 'HEAD:web/app.mjs'),
    git('rev-parse', original + ':web/app.mjs'),
  );
  assert.equal(run('push'), 0);
  // Start a competing, divergent commit in the temporary checkout.
  git('switch', '-c', 'concurrent', original);
  await write(await seal({ jobs: [{}, {}] }, randomUUID()));
  assert.notEqual(run('schedule'), 0);
  assert.equal(git('rev-parse', 'origin/simulation'), revision);
});

test('scheduled ticks use committed snapshot age and skip stale revisions', async () => {
  assert.match(verify, /cron: '17,47 \* \* \* \*'/);
  assert.match(verify, /needs: cadence\s+if: needs.cadence.outputs.due == 'true'/);
  const code = verify.split('script: |')[1].split('\n  verify:')[0];
  const AsyncFunction = Object.getPrototypeOf(async () => {}).constructor;
  const due = new AsyncFunction('github', 'context', 'Date', 'core', code);
  const now = Date.parse('2026-12-31T02:30:00Z');
  const clock = { now: () => now, parse: Date.parse };
  const context = { eventName: 'schedule', sha: 'head' };
  const repos = { getBranch: async () => ({ data: { commit: { sha: 'head' } } }) };
  const check = () => due({ rest: { repos } }, context, clock, { info() {} });
  for (const eventName of ['push', 'pull_request', 'workflow_dispatch']) {
    assert.equal(await due(null, { eventName }), true);
  }
  context.sha = 'superseded';
  assert.equal(await check(), false);
  context.sha = 'head';
  repos.listCommits = async () => ({ data: [] });
  assert.equal(await check(), true);
  for (const age of [0, 21599999, 21600000, 86000000, -1, NaN]) {
    repos.listCommits = async args => {
      assert.deepEqual(args, { sha: 'head', path: 'web/data.enc.json', per_page: 1 });
      const date = isNaN(age) ? 'broken' : new Date(now - age).toISOString();
      return { data: [{ commit: { committer: { date } } }] };
    };
    if (!(age >= 0)) await assert.rejects(check(), /Invalid snapshot/);
    else assert.equal(await check(), age >= 21600000);
  }
});
