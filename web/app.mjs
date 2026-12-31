import { open } from './crypto.mjs';
import {
  categories,
  colors,
  today,
  ageLabel,
  sourcesOf,
  normalized,
  filterJobs,
  metrics,
  relevanceScore,
} from './model.mjs';
import { descriptionContent } from './description.mjs';
const $ = (id) => document.getElementById(id),
  NS = 'http://www.w3.org/2000/svg';
const paths = {
  radar: [
    'M12 2a10 10 0 1 0 10 10',
    'M12 6a6 6 0 1 0 6 6',
    'M12 10a2 2 0 1 0 2 2',
    'M12 12 22 2',
  ],
  grid: ['M3 3h7v7H3z', 'M14 3h7v7h-7z', 'M3 14h7v7H3z', 'M14 14h7v7h-7z'],
  database: [
    'M3 6c0-4 18-4 18 0s-18 4-18 0',
    'M3 6v12c0 4 18 4 18 0V6',
    'M3 12c0 4 18 4 18 0',
  ],
  target: [
    'M12 2a10 10 0 1 0 0 20 10 10 0 0 0 0-20',
    'M12 6a6 6 0 1 0 0 12 6 6 0 0 0 0-12',
    'M12 10a2 2 0 1 0 0 4 2 2 0 0 0 0-4',
  ],
  briefcase: ['M3 7h18v14H3z', 'M8 7V3h8v4', 'M3 12h18', 'M10 12v3h4v-3'],
  clock: ['M12 2a10 10 0 1 0 0 20 10 10 0 0 0 0-20', 'M12 6v6l4 2'],
  calendar: ['M3 5h18v16H3z', 'M7 3v4M17 3v4M3 10h18'],
  search: ['M10 3a7 7 0 1 0 0 14 7 7 0 0 0 0-14', 'm16 16 5 5'],
  globe: [
    'M12 2a10 10 0 1 0 0 20 10 10 0 0 0 0-20',
    'M2 12h20',
    'M12 2c-6 5-6 15 0 20 6-5 6-15 0-20',
  ],
  sort: ['M7 3v18m-4-4 4 4 4-4', 'M17 21V3m-4 4 4-4 4 4'],
  pin: [
    'M20 10c0 6-8 12-8 12S4 16 4 10a8 8 0 1 1 16 0',
    'M12 7a3 3 0 1 0 0 6 3 3 0 0 0 0-6',
  ],
  wallet: ['M3 5h18v15H3z', 'M16 10h5v5h-5z', 'M3 5V3h15'],
  arrow: ['M4 12h16m-6-6 6 6-6 6'],
  external: ['M7 17 20 4M10 4h10v10', 'M4 4v16h16'],
  close: ['m6 6 12 12M6 18 18 6'],
  filter: ['M4 4h16l-6 8v7l-4 2v-9z'],
  sliders: ['M4 5h16M4 12h16M4 19h16', 'M8 2v6M16 9v6M10 16v6'],
  refresh: [
    'M20 10a8 8 0 0 0-14-5L3 8',
    'M3 3v5h5',
    'M4 14a8 8 0 0 0 14 5l3-3',
    'M16 16h5v5',
  ],
  lock: ['M5 10h14v12H5z', 'M8 10V6a4 4 0 0 1 8 0v4', 'M12 15v3'],
  shield: ['m12 2 9 4v6c0 6-9 10-9 10S3 18 3 12V6z', 'm8 12 3 3 5-6'],
  eye: [
    'M2 12s3-7 10-7 10 7 10 7-3 7-10 7S2 12 2 12',
    'M12 9a3 3 0 1 0 0 6 3 3 0 0 0 0-6',
  ],
  down: ['m6 9 6 6 6-6'],
  check: ['m5 12 4 4L20 5'],
};
export function icon(name, size = 17) {
  const s = document.createElementNS(NS, 'svg');
  for (const [k, v] of Object.entries({
    viewBox: '0 0 24 24',
    width: size,
    height: size,
    fill: 'none',
    stroke: 'currentColor',
    'stroke-width': 1.7,
    'stroke-linecap': 'round',
    'stroke-linejoin': 'round',
    'aria-hidden': 'true',
  }))
    s.setAttribute(k, v);
  for (const d of paths[name] || paths.globe) {
    const p = document.createElementNS(NS, 'path');
    p.setAttribute('d', d);
    s.append(p);
  }
  return s;
}
for (const e of document.querySelectorAll('[data-icon]'))
  e.append(icon(e.dataset.icon));
const el = (tag, text, cls) => {
  const e = document.createElement(tag);
  if (text !== undefined && text !== null)
    e.textContent = String(text).replace(/&amp;/g, '&');
  if (cls) e.className = cls;
  return e;
};
const withIcon = (name, text, cls) => {
  const e = el('span', null, cls);
  e.append(icon(name, 15), el('span', text));
  return e;
};
const formatter = new Intl.DateTimeFormat('id-ID', {
  day: 'numeric',
  month: 'short',
  hour: '2-digit',
  minute: '2-digit',
  timeZone: 'Asia/Jakarta',
});
const time = (v) =>
  typeof v === 'string' && Number.isFinite(Date.parse(v))
    ? formatter.format(new Date(v)) + ' WIB'
    : 'Belum tersedia';
const dayFormatter = new Intl.DateTimeFormat('id-ID', {
  day: 'numeric',
  month: 'short',
  year: 'numeric',
  timeZone: 'Asia/Jakarta',
});
const date = (v) =>
  v && Number.isFinite(Date.parse(v + 'T12:00:00+07:00'))
    ? dayFormatter.format(new Date(v + 'T12:00:00+07:00'))
    : 'Belum tercantum';
let etag = '',
  encrypted = '',
  renderDay = '',
  nextExpiry = Infinity,
  request;
let snapshot = null,
  jobs = [],
  sessionPassword = '',
  selectedCategory = '',
  scope = 'active',
  limit = 24,
  busy = false,
  session = 0;
function notice(text = '') {
  $('notice').hidden = !text;
  $('notice').textContent = text;
}
function setPage(page) {
  $('feed-page').hidden = page !== 'feed';
  $('sources-page').hidden = page !== 'sources';
  $('page-title').textContent =
    page === 'feed' ? 'Lowongan' : 'Sumber & sinkron';
  for (const p of ['feed', 'sources']) {
    const b = $('nav-' + p);
    b.classList.toggle('selected', p === page);
    if (p === page) b.setAttribute('aria-current', 'page');
    else b.removeAttribute('aria-current');
  }
}
function lock() {
  session++;
  request?.abort();
  busy = false;
  encrypted = etag = '';
  nextExpiry = Infinity;
  $('submit').disabled = $('refresh').disabled = false;
  document.body.classList.remove('page-loading');
  $('dashboard').removeAttribute('aria-busy');
  $('search').value = '';
  $('count').textContent = $('showing').textContent = '';
  selectedCategory = '';
  snapshot = null;
  jobs = [];
  sessionPassword = '';
  $('jobs').replaceChildren();
  $('sources').replaceChildren();
  $('categories').replaceChildren();
  $('source').replaceChildren(el('option', 'Semua sumber'));
  $('source').options[0].value = '';
  for (const k of ['total', 'week', 'due']) $(k).textContent = '0';
  $('last-sync').textContent = '';
  $('age').value = $('location').value = '';
  $('sort').value = 'fit';
  $('coverage').replaceChildren();
  $('coverage').hidden = true;
  $('sync-dot').classList.remove('online');
  $('last-attempt').textContent = '';
  $('updated').textContent = 'Belum tersinkron';
  $('password').value = '';
  $('password').type = 'password';
  $('show-password').setAttribute('aria-pressed', 'false');
  $('show-password').setAttribute('aria-label', 'Tampilkan password');
  $('dashboard').hidden = true;
  $('gate').hidden = false;
  $('message').textContent = '';
  notice();
  $('password').focus();
}
for (const k of ['lock', 'lock-mobile']) $(k).addEventListener('click', lock);
window.addEventListener('pagehide', lock);
$('nav-feed').addEventListener('click', () => setPage('feed'));
$('nav-sources').addEventListener('click', () => setPage('sources'));
$('show-password').addEventListener('click', () => {
  const show = $('password').type === 'password';
  $('password').type = show ? 'text' : 'password';
  $('show-password').setAttribute('aria-pressed', String(show));
  $('show-password').setAttribute(
    'aria-label',
    show ? 'Sembunyikan password' : 'Tampilkan password',
  );
});
async function fetchSnapshot(password) {
  const controller = (request = new AbortController());
  const timeout = setTimeout(() => controller.abort(), 20000);
  let bytes, validator;
  try {
    // Revalidate ciphertext using the browser HTTP cache, including ETags when available.
    const r = await fetch('./data.enc.json', {
      cache: 'no-cache',
      headers: etag && snapshot ? { 'If-None-Match': etag } : {},
      signal: controller.signal,
      credentials: 'omit',
      redirect: 'error',
    });
    if (r.status === 304 && etag && snapshot) return null;
    validator = r.headers.get('etag') || '';
    if (!r.ok) throw Error();
    bytes = await r.text();
  } catch {
    throw Error('unavailable');
  } finally {
    clearTimeout(timeout);
  }
  if (snapshot && encrypted === bytes) {
    if (request === controller) etag = validator;
    return null;
  }
  const data = await open(JSON.parse(bytes), password);
  if (!Array.isArray(data?.jobs)) throw Error('schema');
  data.sources = Array.isArray(data.sources)
    ? data.sources.filter((s) => typeof s?.source === 'string')
    : [];
  return { data, bytes, validator };
}
$('unlock').addEventListener('submit', async (e) => {
  e.preventDefault();
  if (busy) return;
  busy = true;
  const attempt = ++session;
  const password = $('password').value;
  $('submit').disabled = true;
  $('message').textContent = 'Membuka radar karier…';
  try {
    const { data, bytes, validator } = await fetchSnapshot(password);
    if (attempt !== session) return;
    snapshot = data;
    encrypted = bytes;
    etag = validator;
    sessionPassword = password;
    $('password').value = '';
    $('password').type = 'password';
    $('show-password').setAttribute('aria-pressed', 'false');
    $('show-password').setAttribute('aria-label', 'Tampilkan password');
    $('message').textContent = '';
    selectedCategory = '';
    scope = 'active';
    $('search').value = '';
    $('age').value = '';
    $('location').value = '';
    $('experience').value = '';
    $('sort').value = 'fit';
    setPage('feed');
    setup();
    $('gate').hidden = true;
    $('dashboard').hidden = false;
    $('search').focus();
  } catch (e) {
    if (attempt !== session) return;
    lock();
    $('message').textContent =
      e.message === 'unavailable'
        ? 'Data belum tersedia. Tunggu sinkronisasi pertama selesai, lalu coba lagi.'
        : 'Password tidak cocok atau data belum dapat dibuka. Coba ketik ulang password dashboard.';
  } finally {
    if (attempt === session) {
      busy = false;
      $('submit').disabled = false;
    }
  }
});
function summary() {
  const automatic = snapshot.sources.filter(
    (s) => s.status !== 'manual' && s.source !== 'Himalayas',
  );
  const failed = automatic.filter((s) => s.status !== 'ok').length;
  const stale =
    typeof snapshot.lastSync !== 'string' ||
    !Number.isFinite(Date.parse(snapshot.lastSync)) ||
    Date.now() - Date.parse(snapshot.lastSync) > 86400000;
  $('sync-dot').classList.toggle('online', !stale && !failed);
  if (stale)
    return 'Data belum tersinkron dalam 24 jam terakhir. Periksa Sumber & sinkron.';
  if (failed)
    return (
      failed +
      ' dari ' +
      automatic.length +
      ' sumber otomatis terganggu. Riwayat tetap tersedia. Periksa Sumber & sinkron.'
    );
  return '';
}
async function refresh(quiet = false) {
  if (!sessionPassword || busy) return;
  busy = true;
  const current = session;
  document.body.classList.add('page-loading');
  $('refresh').disabled = true;
  $('dashboard').setAttribute('aria-busy', 'true');
  try {
    const result = await fetchSnapshot(sessionPassword);
    if (current !== session) return;
    if (result) {
      snapshot = result.data;
      encrypted = result.bytes;
      etag = result.validator;
    }
    if (result || renderDay !== today() || Date.now() >= nextExpiry) setup();
    notice(
      summary() ||
        (quiet
          ? ''
          : result
            ? 'Data terbaru sudah dimuat.'
            : 'Data belum berubah.'),
    );
  } catch {
    if (current === session)
      notice(
        'Pembaruan belum berhasil. Data yang sudah terbuka tetap bisa dilihat.',
      );
  } finally {
    if (current === session) {
      busy = false;
      $('refresh').disabled = false;
      document.body.classList.remove('page-loading');
      $('dashboard').removeAttribute('aria-busy');
    }
  }
}
$('refresh').addEventListener('click', () => refresh());
window.setInterval(() => {
  if (!document.hidden) void refresh(true);
}, 300000);
function setup() {
  renderDay = today();
  jobs = normalized(snapshot.jobs);
  nextExpiry = Infinity;
  for (const job of jobs)
    if (!job.closed && job.expiresAt)
      nextExpiry = Math.min(nextExpiry, Date.parse(job.expiresAt));
  const selected = $('source').value;
  $('source').replaceChildren(el('option', 'Semua sumber'));
  $('source').options[0].value = '';
  for (const value of [...new Set(jobs.flatMap(sourcesOf))].sort()) {
    const o = el('option', value);
    o.value = value;
    $('source').append(o);
  }
  $('source').value = [...$('source').options].some((o) => o.value === selected)
    ? selected
    : '';
  if (selectedCategory && !jobs.some((j) => j.category === selectedCategory))
    selectedCategory = '';
  const stats = metrics(jobs);
  for (const [k, v] of [
    ['total', stats.active],
    ['week', stats.recent],
    ['due', stats.deadline],
  ])
    $(k).textContent = v;
  $('updated').textContent = snapshot.lastSync
    ? 'Sinkron ' + time(snapshot.lastSync)
    : 'Belum tersinkron';
  $('last-sync').textContent = time(snapshot.lastSync);
  $('last-attempt').textContent =
    'Percobaan terakhir ' + time(snapshot.lastAttempt);
  $('sources').replaceChildren();
  function breakdown(counts) {
    return categories
      .filter(
        (name) => Number.isSafeInteger(counts?.[name]) && counts[name] > 0,
      )
      .map((name) => name + ' ' + counts[name])
      .join(' · ');
  }
  const c = snapshot.coverage;
  const panel = $('coverage');
  panel.replaceChildren();
  panel.hidden = true;
  const fields = [
    'successful',
    'attempted',
    'configured',
    'activeUrls',
    'newUrls',
    'knownDates',
    'explicit',
  ];
  if (c && fields.every((k) => Number.isSafeInteger(c[k]) && c[k] >= 0)) {
    panel.hidden = false;
    for (const [number, label] of [
      [c.successful + ' / ' + c.attempted, 'Sumber berhasil dari yang dicoba'],
      [c.activeUrls, 'Tautan relevan pada pencarian ini'],
      [c.newUrls, 'Tautan baru di riwayat'],
      [c.knownDates, 'Dengan tanggal posting'],
    ]) {
      const block = el('div');
      block.append(el('strong', number), el('span', label));
      panel.append(block);
    }
    if (
      Number.isSafeInteger(c.estimatedUnique) &&
      c.estimatedUnique >= 0 &&
      c.estimatedUnique <= c.activeUrls
    )
      panel.append(
        el(
          'small',
          'Perkiraan ' +
            c.estimatedUnique +
            ' posisi berbeda berdasarkan perusahaan, jabatan, dan lokasi. Posisi dengan beberapa ID tetap dapat dilihat.',
        ),
      );
    const graduates = c.uniqueExperience?.graduate;
    if (Number.isSafeInteger(graduates) && graduates >= 0 && graduates <= c.estimatedUnique)
      panel.append(el('small', 'Sekitar ' + graduates + ' posisi berbeda menyebut menerima fresh graduate atau tanpa pengalaman. Cek persyaratan lainnya.'));
    else if (Number.isSafeInteger(c.graduateSignals) && c.graduateSignals >= 0 && c.graduateSignals <= c.activeUrls)
      panel.append(el('small', c.graduateSignals + ' tautan detail menyebut menerima fresh graduate atau tanpa pengalaman. Cek persyaratan lainnya.'));
    if (Number.isSafeInteger(c.newGroups) && c.newGroups >= 0)
      panel.append(el('small', c.newGroups + ' perkiraan posisi baru dibanding riwayat'));
    if (Number.isSafeInteger(c.pendingReview) && c.pendingReview > 0)
      panel.append(el('small', c.pendingReview + ' posisi perlu dicek dan tidak dihitung sebagai aktif.'));
    if (breakdown(c.categories))
      panel.append(
        el('small', 'Estimasi per kategori · ' + breakdown(c.categories)),
      );
    panel.append(
      el(
        'small',
        c.configured -
          c.attempted +
          ' sumber otomatis dalam jeda. ' +
          c.explicit +
          ' tautan punya indikasi pengalaman dari teks atau level sumber. Satu posisi bisa memiliki beberapa tautan.',
      ),
    );
  }
  const labels = {
    blocked: 'Akses ditolak',
    rate_limited: 'Batas permintaan',
    parse_error: 'Format tidak terbaca',
    unavailable: 'Tidak tersedia',
    configuration: 'Periksa konfigurasi integrasi',
    network: 'Koneksi terputus',
    timeout: 'Batas waktu terlewati',
    policy: 'Akses dibatasi',
    manual: 'Cek manual',
  };
  const labelsManual = new Map([
    ['LinkedIn', ['Data analyst', 'Graduate banking']],
    ['JobStreet', ['Jakarta', 'Bandung']],
    ['Glints', ['Bandung', 'Jakarta']],
    ['Kalibrr', ['Data analyst', 'BFI Finance']],
    ['Dealls', ['Data analyst', 'Business analyst']],
  ]);
  for (const s of snapshot.sources) {
    const row = el('div', null, 'source-row'),
      logo = el('span', null, 'source-icon'),
      info = el('div'),
      status = el(
        'span',
        null,
        s.status === 'ok' ? 'source-good' : 'source-error',
      );
    logo.append(icon('globe', 18));
    info.append(el('strong', s.source));
    if (s.status === 'manual') {
      status.classList.add('manual-links');
      info.append(
        el(
          'small',
          s.reason === 'restricted'
            ? 'Akses otomatis dibatasi oleh sumber.'
            : 'Belum ada izin integrasi yang terkonfirmasi.',
        ),
      );
      const links = Array.isArray(s.manualUrls) ? s.manualUrls : [s.manualUrl];
      for (const [index, url] of links.entries()) {
        if (typeof url !== 'string') continue;
        const link = safeLink(
          url,
          links.length > 1
            ? labelsManual.get(s.source)?.[index] || 'Pencarian ' + (index + 1)
            : 'Cek manual',
          'manual-link',
        );
        if (link) status.append(link);
      }
      if (!status.childElementCount) status.append(el('span', 'Cek manual'));
    } else {
      info.append(
        el(
          'small',
          (s.cooldown ? 'Dalam jeda · pemeriksaan terakhir ' : 'Diperiksa ') +
            time(s.at),
        ),
      );
      if (
        !s.cooldown &&
        Number.isSafeInteger(s.activeUrls) &&
        Number.isSafeInteger(s.newUrls)
      ) {
        info.append(
          el(
            'small',
            s.activeUrls +
              ' tautan relevan · ' +
              s.newUrls +
              ' baru di riwayat',
          ),
        );
      }
      if (
        !s.cooldown &&
        Number.isSafeInteger(s.estimatedUnique) &&
        breakdown(s.categories)
      )
        info.append(
          el(
            'small',
            'Estimasi ' +
              s.estimatedUnique +
              ' posisi · ' +
              breakdown(s.categories),
          ),
        );
      if (!s.cooldown && s.source === 'Kalibrr' && Number.isSafeInteger(s.enriched))
        info.append(el('small', s.enriched + ' ringkasan dengan deskripsi dari halaman daftar'));
      if (!s.cooldown && ['Jooble Indonesia', 'Freehire', 'Lamar Langsung', 'Info Loker Banten'].includes(s.source)) {
        for (const board of ['JobStreet', 'LinkedIn', 'Kalibrr']) {
          const count = s.viaPublisher?.[board];
          if (Number.isSafeInteger(count) && count > 0)
            info.append(el('small', count + ' posisi via ' + (s.source === 'Jooble Indonesia' ? 'Jooble' : s.source) + ' · penerbit ' + board));
        }
        const metrics = [
          [s.indexGraduate, 'posisi dengan sinyal lulusan baru dari agregator'],
          [s.indexRecentDegree, 'juga menyebut Matematika atau semua jurusan pada iklan yang ditandai baru'],
          [s.apiRequests, 'permintaan API'],
          [s.awayRows, 'tautan pengalihan Jooble dengan ID sesuai'],
          [s.invalidRows, 'iklan dilewati'],
          [s.repeatedIds, 'ID berulang'],
        ].filter(([n]) => Number.isSafeInteger(n) && n >= 0);
        if (metrics.length)
          info.append(el('small', metrics.map(([n, label]) => n + ' ' + label).join(' · ')));
      }
      if (!s.cooldown && s.source === 'Notifikasi lowongan') {
        for (const platform of ['JobStreet', 'LinkedIn']) {
          const count = s.alertLinks?.[platform];
          if (Number.isSafeInteger(count) && count >= 0)
            info.append(el('small', platform + ' · ' + count + ' tautan dari notifikasi'));
        }
      }
      if (!s.cooldown && Number.isSafeInteger(s.exclusive) && s.exclusive > 0)
        info.append(
          el('small', s.exclusive + ' posisi terpantau hanya di sumber ini'),
        );
      if (!s.cooldown && Number.isSafeInteger(s.discovered))
        info.append(
          el(
            'small',
            s.discovered +
              ' tautan ditemukan · ' +
              (Number.isSafeInteger(s.checked) ? s.checked : 0) +
              (s.listingOnly ? ' kartu terbaca' : ' detail diperiksa'),
          ),
        );
      const scan = s.source === 'Himalayas';
      if (scan) {
        const signals = categories.filter(
          (k) => Number.isSafeInteger(s.signals?.[k]) && s.signals[k] > 0,
        );
        info.append(
          el(
            'small',
            'Pemantauan terpisah tanpa arsip. ' +
              signals.map((k) => k + ' (' + s.signals[k] + ')').join(', '),
          ),
        );
        const root = 'https://himalayas.app/jobs/countries/indonesia';
        const routes = el('div', null, 'other-links');
        routes.append(safeLink(root, 'Remote Indonesia', 'manual-link'));
        if (signals.includes('Data & BI'))
          routes.append(
            safeLink(
              root + '/entry-level-data-analyst',
              'Data analyst pemula',
              'manual-link',
            ),
          );
        info.append(routes);
      }
      if (s.status === 'ok') {
        status.append(
          icon('check', 14),
          el(
            'span',
            s.cooldown
              ? 'Menunggu jadwal'
              : scan
                ? 'Pemindaian selesai'
                : Number.isInteger(s.found) && s.found > 0
                  ? s.found + ' rekaman diproses'
                  : 'Tidak ada hasil cocok',
          ),
        );
      } else {
        const reason =
          s.partial === true && s.status === 'parse_error'
            ? 'Sebagian iklan tidak terbaca'
            : typeof s.status === 'string' && Object.hasOwn(labels, s.status)
            ? labels[s.status]
            : 'Belum berhasil';
        status.append(
          el(
            'span',
            reason + (Number.isInteger(s.http) ? ' · HTTP ' + s.http : ''),
          ),
        );
        const causes = {
          redirect_loop: 'Tautan mengarah kembali ke alamat yang sama.',
          redirect_limit: 'Lebih dari dua pengalihan.',
          redirect_host: 'Pengalihan ke host lain dihentikan.',
          redirect_wait: 'Server meminta jeda sebelum pengalihan.',
          robots_path: 'Aturan robot membatasi jalur ini.',
          robots_html: 'Berkas aturan robot tidak terbaca.',
        };
        if (s.stage === 'robots')
          info.append(el('small', 'Terhenti saat memeriksa robots.txt.'));
        if (typeof s.reason === 'string' && Object.hasOwn(causes, s.reason))
          info.append(el('small', causes[s.reason]));
        if (Number.isInteger(s.found) && s.found > 0)
          info.append(el('small', s.found + ' hasil parsial'));
        if (s.lastSuccess)
          info.append(el('small', 'Berhasil terakhir ' + time(s.lastSuccess)));
        if (s.retryAt)
          info.append(el('small', 'Coba lagi paling cepat ' + time(s.retryAt)));
        if (Number.isInteger(s.failures) && s.failures > 1)
          info.append(
            el('small', s.failures + ' kali terganggu berturut-turut'),
          );
      }
    }
    row.append(logo, info, status);
    $('sources').append(row);
  }
  if (!snapshot.sources.length)
    $('sources').append(el('p', 'Status sumber belum tersedia.', 'attempt'));
  notice(summary());
  limit = 24;
  renderCategories();
  render();
}
function renderCategories() {
  const container = $('categories');
  container.replaceChildren(icon('sliders'));
  for (const value of [
    '',
    ...categories,
    ...new Set(
      jobs.map((j) => j.category).filter((c) => c && !categories.includes(c)),
    ),
  ]) {
    const b = el(
      'button',
      value || 'Semua kategori',
      selectedCategory === value ? 'selected-chip' : '',
    );
    b.setAttribute('aria-pressed', String(selectedCategory === value));
    b.addEventListener('click', () => {
      selectedCategory = value;
      limit = 24;
      renderCategories();
      render();
    });
    container.append(b);
  }
}
for (const id of ['search', 'age', 'source', 'sort', 'location', 'experience'])
  $(id).addEventListener('input', () => {
    if ($('sort').value === 'shortlist') scope = 'active';
    limit = 24;
    render();
  });
for (const value of ['active', 'review', 'closed', 'all'])
  $('scope-' + value).addEventListener('click', () => {
    scope = value;
    if (scope !== "active" && $("sort").value === "shortlist") $("sort").value = "fit";
    limit = 24;
    render();
  });
function reset() {
  $('sort').value = 'fit';
  selectedCategory = '';
  for (const id of ['search', 'age', 'source', 'location', 'experience']) $(id).value = '';
  limit = 24;
  renderCategories();
  render();
}
$('reset').addEventListener('click', reset);
$('empty-reset').addEventListener('click', reset);
$('clear-search').addEventListener('click', () => {
  $('search').value = '';
  limit = 24;
  render();
  $('search').focus();
});
$('more').addEventListener('click', () => {
  const start = $('jobs').children.length;
  limit += 24;
  render();
  const first = $('jobs').children[start]?.querySelector('h3 a');
  first?.focus();
});
function safeLink(url, text, cls) {
  try {
    const u = new URL(url);
    if (u.protocol !== 'https:' || u.username || u.password) return null;
    const a = el('a', text, cls);
    a.href = u.href;
    a.target = '_blank';
    a.rel = 'noopener noreferrer';
    return a;
  } catch {
    return null;
  }
}
export function card(j) {
  const color = Object.hasOwn(colors, j.category)
      ? colors[j.category]
      : 'green',
    article = el('article', null, 'job-card'),
    main = el('div', null, 'job-main'),
    company = el(
      'div',
      String(j.company || '?')
        .replace(/^PT\s+/i, '')
        .split(/\s+/)
        .slice(0, 2)
        .map((s) => s[0])
        .join('')
        .toUpperCase(),
      'company-icon ' + color,
    ),
    title = el('div', null, 'job-title-wrap'),
    companyLine = el('div', null, 'job-company');
  companyLine.append(
    el('span', j.company),
    el('span', '·', 'dot-separator'),
    el('span', j.source || 'Karier perusahaan', 'source-label'),
  );
  const h = el('h3');
  h.append(safeLink(j.url, j.title) || el('span', j.title));
  title.append(companyLine, h);
  main.append(company, title);
  article.append(main);
  const meta = el('div', null, 'job-meta');
  const score = relevanceScore(j.match),
    badge = el('span', null, 'job-relevance');
  badge.append(
    icon('target', 15),
    el('span', 'Relevansi bidang'),
    el(
      'strong',
      score === null
        ? 'Belum tersedia'
        : new Intl.NumberFormat('id-ID', { maximumFractionDigits: 1 }).format(
            score,
          ) + '/100',
    ),
  );
  badge.title =
    'Skor heuristik berdasarkan bidang, persyaratan, dan lokasi; bukan peluang diterima.';
  badge.setAttribute(
    'aria-label',
    score === null
      ? 'Skor relevansi bidang belum tersedia'
      : 'Relevansi bidang ' +
          score +
          ' dari 100. Skor heuristik, bukan peluang diterima.',
  );
  meta.append(badge, withIcon('pin', j.location || 'Lokasi belum tercantum'));
  if (j.employment) meta.append(withIcon('briefcase', j.employment));
  meta.append(
    withIcon(
      'wallet',
      j.salary || 'Gaji belum tercantum',
      j.salary ? 'salary-known' : '',
    ),
  );
  article.append(meta);
  const dates = el('div', null, 'job-dates'),
    posted = el('span');
  posted.append(
    icon('clock', 14),
    el(j.postedAt ? 'strong' : 'span', ageLabel(j.postedAt, j.postedApprox)),
  );
  if (j.postedAt) posted.append(el('span', date(j.postedAt), 'date-detail'));
  dates.append(posted);
  const soon =
    j.deadline &&
    !j.closed &&
    (Date.parse(j.deadline) - Date.parse(today())) / 86400000 <= 7;
  const deadline = el('span', null, soon ? 'soon' : '');
  deadline.append(icon('calendar', 14));
  if (j.deadline)
    deadline.append(el('span', 'Deadline'), el('strong', date(j.deadline)));
  else deadline.append(el('span', 'Deadline belum tercantum'));
  dates.append(deadline);
  article.append(dates);
  if (j.evidence || j.reason) {
    const details = el('details', null, 'evidence');
    details.append(el('summary', 'Persyaratan & kecocokan'));
    const body = el('div', null, 'evidence-body');
    body.append(descriptionContent(j.evidence || j.reason));
    details.append(body);
    if (j.evidence && j.reason) {
      const reason = el('div', null, 'evidence-body');
      reason.append(descriptionContent(j.reason));
      details.append(reason);
    }
    if (j.lastVerified)
      details.append(
        el(
          'div',
          (j.verification === 'snippet'
            ? 'Ringkasan ditemukan '
            : 'Terakhir diperiksa ') + time(j.lastVerified),
          'verification',
        ),
      );
    article.append(details);
  }
  if (j.verification === 'snippet')
    article.append(
      el(
        'small',
        'Ringkasan ' +
          j.source +
          '. Periksa syarat lengkap dan status di sumber.',
        'verification',
      ),
    );
  if (j.source === 'Kalibrr' && j.listingGraduate === true)
    article.append(el('small', 'Kartu sumber menandai terbuka bagi lulusan baru. Periksa kualifikasi lengkap.', 'verification'));
  else if (j.source === 'Kalibrr' && j.listingEntry === true)
    article.append(el('small', 'Level pemula di kartu sumber. Penerimaan lulusan baru belum dipastikan.', 'verification'));
  if (['Jooble Indonesia', 'Freehire'].includes(j.source)) {
    const metadata = [];
    if (j.source === 'Freehire') {
      if (j.staleListing) metadata.push('Iklan lama, cek apakah masih dibuka');
      if (j.degreeSignal === true) metadata.push('Teks menyebut Matematika atau semua jurusan');
    }
    if (typeof j.publisher === 'string' && /^[a-zA-Z0-9.-]{2,100}$/.test(j.publisher))
      metadata.push('Penerbit ' + j.publisher);
    if (typeof j.updatedOn === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(j.updatedOn))
      metadata.push('Diperbarui penyedia ' + date(j.updatedOn));
    if (metadata.length) article.append(el('small', metadata.join(' · '), 'verification'));
  }
  if (['LinkedIn', 'JobStreet'].includes(j.via))
    article.append(el('small', 'Notifikasi dari ' + j.via, 'verification'));
  if (sourcesOf(j).includes('YubHub')) {
    const credit = el('small', null, 'verification');
    credit.append(
      safeLink('https://yubhub.co/', 'Data by YubHub (https://yubhub.co)'),
      ' · ',
      safeLink('https://creativecommons.org/licenses/by/4.0/', 'CC BY 4.0'),
      ' · Disaring dan dikelompokkan oleh Radar Karier.',
    );
    article.append(credit);
  }
  if (sourcesOf(j).includes('Jobs Every Hour'))
    article.append(safeLink('https://jobseveryhour.com/', 'Jobs Every Hour'));
  if (j.source === 'Info Loker Banten' && /^https:\/\/infolokerbanten\.com\/[a-z0-9-]+\/?$/.test(j.articleUrl))
    article.append(safeLink(j.articleUrl, 'Baca ringkasan Info Loker Banten · tautan JobStreet belum diperiksa'));
  if (j.source === 'Lamar Langsung' && /^https:\/\/lamarlangsung\.com\/[a-z0-9-]+\/?$/.test(j.articleUrl))
    article.append(safeLink(j.articleUrl, 'Baca ringkasan Lamar Langsung · tautan JobStreet belum diperiksa'));
  if (j.source === 'Lokr' && /^\d{4}-\d{2}-\d{2}$/.test(j.employerCheckedOn))
    article.append(el('small', 'Menurut Lokr, lowongan aktif di situs perusahaan pada ' + date(j.employerCheckedOn), 'verification'));
  if (j.source === 'ITS Career Center' && j.campusLogin)
    article.append(el('small', 'Iklan publik dari ITS. Portal meminta akun pelamar. Periksa akses dan syarat program sebelum mendaftar.', 'verification'));
  if (j.source === 'Indosat Ooredoo Hutchison')
    article.append(el('small', 'Tautan Ambiz dicantumkan oleh Indosat. Periode lamaran dicocokkan dengan pengumuman perusahaan.', 'verification'));
  if (j.multiDepartment)
    article.append(el('small', 'Magang lintas divisi. Penempatan di aktuaria belum dipastikan.', 'verification'));
  if ([j.url, ...(j.links || []).map(link => link.url)].some(url =>
    typeof url === 'string' && url.startsWith('https://id.jooble.org/away/')))
    article.append(el('small', 'Jooble akan mengalihkan ke situs lain. Tujuan akhir belum diperiksa.', 'verification'));
  if (j.review)
    article.append(el('small', j.requirementsUnconfirmed ? 'Cek jurusan dan pengalaman yang diterima pada pengumuman resmi.' : j.source === 'Lamar Langsung' ? 'Ringkasan sudah lebih dari 14 hari. Periksa apakah lamaran masih dibuka di JobStreet.' : j.applicationUnconfirmed
      ? (j.source === 'Info Loker Banten' ? 'Lama pengalaman belum jelas. Periksa iklan aslinya.' : 'Program tercantum di portal perusahaan. Pembukaan pendaftaran belum terkonfirmasi.')
      : j.talentPool
      ? 'Perusahaan menampung lamaran untuk peluang mendatang. Belum ada kepastian rekrutmen aktif.'
      : j.publisherClosed ? 'Iklan pada agregator telah ditutup. Status di perusahaan belum terkonfirmasi.'
      : 'Kebaruan iklan belum terkonfirmasi. Periksa status dan tenggat pada sumber.', 'verification'));
  if (j.statusChecked === true && !j.closed)
    article.append(el('small', 'Tidak lagi sesuai kriteria', 'verification'));
  if (j.actuarialCredential === true)
    article.append(
      el(
        'small',
        'Iklan menyebut kualifikasi profesi aktuaria tingkat Fellow. Periksa apakah wajib sebelum melamar.',
        'verification',
      ),
    );
  const experienceMessage = new Map([
    ['graduate', 'Iklan menyebut menerima fresh graduate atau tanpa pengalaman. Cek syarat lainnya.'],
    ['one_year', 'Iklan menyebut pengalaman 1 tahun. Periksa apakah wajib atau diutamakan.'],
    ['two_years', 'Iklan menyebut pengalaman 2 tahun. Periksa apakah wajib atau diutamakan.'],
    ['early_career', 'Indikasi awal karier; penerimaan fresh graduate belum terkonfirmasi.'],
  ]).get(j.experienceSignal);
  if (experienceMessage && !(j.experienceSignal === 'graduate' && j.actuarialCredential === true))
    article.append(el('small', experienceMessage, 'verification'));
  if (j.experienceEvidence === 'title')
    article.append(
      el(
        'small',
        'Kandidat berdasarkan judul. Periksa syarat pengalaman.',
        'verification',
      ),
    );
  if (
    !j.closed &&
    (j.source === 'Karier perusahaan' ||
      snapshot?.sources?.some(
        (s) => s.status !== 'ok' && s.source === j.source,
      ))
  )
    article.append(
      el(
        'small',
        'Status terkini belum terkonfirmasi. Periksa di situs asal sebelum melamar.',
        'verification',
      ),
    );
  if (j.links?.length > 1) {
    const more = el('div', null, 'other-links');
    for (const { name, url } of j.links.slice(1)) {
      const link = safeLink(
        url,
        'Lihat di ' + (name || 'sumber lain'),
        'manual-link',
      );
      if (link) more.append(link);
    }
    article.append(more);
  }
  const footer = el('div', null, 'job-footer'),
    tags = el('div', null, 'job-tags');
  tags.append(el('span', j.category || 'Lainnya', 'tag ' + color));
  if (j.review) tags.append(el('span', 'Perlu dicek', 'tag sand'));
  if (j.closed) tags.append(el('span', 'Arsip', 'tag closed'));
  const n = sourcesOf(j).length;
  if (n > 1)
    tags.append(el('span', '+' + (n - 1) + ' sumber', 'extra-sources'));
  footer.append(tags);
  const link = safeLink(
    j.url,
    j.closed ? 'Lihat arsip' : 'Lihat lowongan',
    'open-link',
  );
  if (link) {
    link.append(icon('external', 16));
    footer.append(link);
  }
  article.append(footer);
  return article;
}
function render() {
  if (!snapshot) return;
  const filters = {
    query: $('search').value,
    category: selectedCategory,
    source: $('source').value,
    location: $('location').value,
    experience: $('experience').value,
    age: $('age').value,
    scope,
    sort: $('sort').value,
  };
  const out = filterJobs(jobs, filters);
  $('count').textContent = filters.sort === 'shortlist'
    ? out.length + ' pilihan · detail diperiksa 7 hari terakhir'
    : out.length + ' lowongan ditemukan';
  for (const value of ['active', 'review', 'closed', 'all']) {
    const b = $('scope-' + value);
    b.classList.toggle('chosen', scope === value);
    b.setAttribute('aria-pressed', String(scope === value));
  }
  $('clear-search').hidden = !filters.query;
  $('reset').hidden = !(
    filters.sort !== "fit" ||
    filters.query ||
    filters.category ||
    filters.source ||
    filters.location ||
    filters.experience ||
    filters.age
  );
  if (filters.sort === 'shortlist') limit = 30;
  $('jobs').replaceChildren(...out.slice(0, limit).map(card));
  $('empty').hidden = out.length > 0;
  $('more').hidden = out.length <= limit;
  $('showing').textContent = out.length
    ? 'Menampilkan ' +
      Math.min(limit, out.length) +
      ' dari ' +
      out.length +
      ' lowongan · ≈ tanggal perkiraan'
    : '';
}
