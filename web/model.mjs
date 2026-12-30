export const categories = [
  'MT / ODP',
  'Graduate Programs',
  'Consulting & Advisory',
  'Aktuaria',
  'Underwriting',
  'Asuransi',
  'Risk & Kredit',
  'Data & BI',
  'Perbankan',
];
export const colors = {
  'MT / ODP': 'green',
  'Graduate Programs': 'teal',
  'Consulting & Advisory': 'blue',
  Aktuaria: 'purple',
  Underwriting: 'blue',
  Asuransi: 'teal',
  'Risk & Kredit': 'blue',
  'Data & BI': 'sand',
  Perbankan: 'teal',
};
export function relevanceScore(value) {
  if (
    (typeof value !== 'number' && typeof value !== 'string') ||
    (typeof value === 'string' && !value.trim())
  )
    return null;
  const score = Number(value);
  return Number.isFinite(score) && score >= 0 && score <= 100 ? score : null;
}
const wib = new Intl.DateTimeFormat('en-CA', {
  timeZone: 'Asia/Jakarta',
  year: 'numeric',
  month: '2-digit',
  day: '2-digit',
});
export function today(now = new Date()) {
  return wib.format(now);
}
export function daysAgo(value, now = new Date()) {
  if (typeof value !== 'string' || !calendarDay(value.slice(0, 10))) return null;
  let day = value;
  if (value.length > 10) {
    if (!/^.{10}T\d{2}:\d{2}(?::\d{2}(?:\.\d+)?)?(?:Z|[+-]\d{2}:\d{2})$/.test(value))
      return null;
    const moment = new Date(value);
    if (!Number.isFinite(moment.getTime())) return null;
    day = today(moment);
  }
  return Math.floor((Date.parse(today(now)) - Date.parse(day)) / 86400000);
}
export function ageLabel(value, approx = false, now = new Date()) {
  const days = daysAgo(value, now);
  if (days === null || !Number.isFinite(days) || days < 0)
    return 'Tanggal posting belum tercantum';
  return (
    (approx ? '≈ ' : '') +
    (days === 0
      ? 'Hari ini'
      : days === 1
        ? 'Kemarin'
        : days < 7
          ? days + ' hari lalu'
          : days < 30
            ? Math.floor(days / 7) + ' minggu lalu'
            : days < 365
              ? Math.floor(days / 30) + ' bulan lalu'
              : Math.floor(days / 365) + ' tahun lalu')
  );
}
const text = (value) => (typeof value === 'string' ? value.trim() : '');
function calendarDay(value) {
  if (!/^\d{4}-\d{2}-\d{2}$/.test(text(value))) return null;
  const d = new Date(value);
  return Number.isFinite(+d) && d.toISOString().slice(0, 10) === value
    ? value
    : null;
}
export function sourcesOf(job) {
  const names = Array.isArray(job.sources)
    ? job.sources.map((s) => text(s?.name))
    : [];
  return [...new Set([text(job.source), ...names].filter(Boolean))];
}
function identityPart(value) {
  return value
    .toLowerCase()
    .replace(/&amp;/g, '&')
    .replace(/[^\p{L}\p{N}]+/gu, ' ')
    .trim();
}
function sameRegion(place, region) {
  if (region.toLowerCase() === 'jabodetabek')
    return /\b(jabodetabek|jakarta|tangerang|bogor|bekasi|depok|bsd city)\b/i.test(
      place,
    );
  return place.toLowerCase().includes(region.toLowerCase());
}
const indexes = new Set(['Info Loker Banten', 'Jooble Indonesia', 'Freehire', 'YubHub', 'Lokr', 'Fungsi.id', 'Jobs Every Hour']);
function needsReview(j, now) {
  if (j.applicationUnconfirmed || j.talentPool || j.staleListing || j.publisherClosed) return true;
  const direct = ['Mandiri Utama Finance', 'ITS Career Center', 'Indosat Ooredoo Hutchison', 'FLIN', 'KPMG', 'Bank Sinarmas', 'PFI Mega Life', 'Atlas Reinsurance Broker', 'MSIG Indonesia', 'RWI Consulting', 'CAR Life Insurance'].includes(j.source);
  if (!direct && !indexes.has(j.source)) return false;
  function recent(value, limit) {
    const age = daysAgo(text(value), now);
    return Number.isFinite(age) && age >= 0 && age <= limit;
  }
  if (direct) return !recent(j.lastVerified, 7);
  if (j.lastVerified && !recent(j.lastVerified, 7)) return true;
  if (j.source === 'Lokr' && j.datedConfirmation === true && j.degreeSignal === true &&
      j.verification === 'verified' && j.experienceSignal === 'graduate' &&
      recent(calendarDay(j.publisherConfirmedOn), 6) && recent(j.postedAt, 90)) return false;
  if (j.source === 'Info Loker Banten') return !recent(j.postedAt, 14);
  if (j.source === 'Jooble Indonesia') return !recent(j.updatedOn, 14);
  if (j.source === 'Freehire' && !recent(j.publisherSeen, 7)) return true;
  if (j.source === 'YubHub') return true;
  return !recent(j.postedAt, 30) && !(j.verification === 'verified' && j.deadline >= today(now));
}
// Keep stricter requirements from undated details, but never import the
// eligibility of a withdrawn, stale, or expired cross-post into a live one.
function obsoleteCopy(j) {
  return j.review && (j.applicationUnconfirmed || j.publisherClosed || j.talentPool || j.staleListing ||
    j.postedAt || j.lastVerified);
}
export function normalized(jobs, now = new Date()) {
  const date = today(now),
    groups = new Map();
  // Match a dated Workday posting, never equate the two insurers in general.
  const modellingDates = new Set();
  for (const job of jobs) {
    if (job?.source === 'Freehire' && job.publisher === 'workday' && !job.closed &&
        job.company === 'Prudential Syariah' && job.location === 'Jakarta' &&
        /^actuar(?:ial|y) modelling intern$/i.test(text(job.title)) && calendarDay(job.postedAt))
      modellingDates.add(job.postedAt);
  }
  for (const raw of jobs) {
    if (!text(raw?.title) || !text(raw?.company)) continue;
    const j = { ...raw };
    for (const field of [
      'title',
      'company',
      'source',
      'category',
      'location',
      'employment',
      'salary',
      'evidence',
      'reason',
      'url',
      'firstSeen',
      'lastVerified',
    ]) {
      j[field] = text(raw[field]);
    }
    // Reclassify legacy programmes in memory without rewriting archived data.
    if (['MT / ODP','Aktuaria','Perbankan','Risk & Kredit','Asuransi'].includes(j.category)
        && /\b(?:young maybanker program|gdp|graduate (?:trainees?|training|analysts?|associates?|scheme|banker|talent|rotational|accelerated|development|program(?:me)?s?|(?:banking|bank|finance|risk|insurance|consulting|actuarial|management|leadership) (?:development )?(?:program(?:me)?s?|analysts?|trainees?))|(?:banking|global) graduate|management associate program(?:me)?s?|future talent|the complete banker)\b/i.test(identityPart(j.title)))
      j.category = 'Graduate Programs';
    j.updatedOn = calendarDay(raw.updatedOn);
    j.postedAt = calendarDay(raw.postedAt);
    j.deadline = calendarDay(raw.deadline);
    const expires =
      typeof raw.expiresAt === 'string' &&
      calendarDay(raw.expiresAt.slice(0, 10)) &&
      /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(?::\d{2}(?:\.\d+)?)?(?:Z|[+-]\d{2}:\d{2})$/.test(
        raw.expiresAt,
      )
        ? Date.parse(raw.expiresAt)
        : NaN;
    j.expiresAt = Number.isFinite(expires) ? raw.expiresAt : null;
    j.closed =
      raw.closed === true ||
      expires <= now.getTime() ||
      !!(j.deadline && j.deadline < date);
    j.review = !j.closed && needsReview(j, now);
    j.match = relevanceScore(raw.match);
    let company =
      identityPart(j.company)
        .replace(/^straitsx fazz group$/, "straitsx")
        .replace(/^funding societies modalku group$/, 'funding societies')
        .replace(/^pt /, '')
        .replace(/(?: (?:persero|tbk|ltd|limited))+$/, '')
        .replace(/^bank central asia$/, 'bca') || j.company;
    if (company === 'deloitte southeast asia' && identityPart(j.title).includes('amplify program'))
      company = 'deloitte';
    let region = identityPart(j.location)
      .replace(/^indonesia kota tidak disebut$/, 'indonesia')
      .replace(/ (?:indonesia|id)$/, '')
      .replace(/^(?:location|lokasi) /, '')
      .replace(/^kota /, '');
    if (
      /^(?:(?:dki|south|north|central|west|east) )?jakarta(?: (?:pusat|selatan|timur|barat|utara))?(?: dki jakarta| jakarta)?$/.test(
        region,
      )
    )
      region = 'jakarta';
    if (
      ['bandung jawa barat', 'bandung west java', 'bandung bandung'].includes(
        region,
      )
    )
      region = 'bandung';
    const jobTitle = region === 'jakarta'
      ? j.title.replace(/\((?:kota )?jakarta(?: pusat| selatan| utara| timur| barat)?\)\s*$/i, '')
      : j.title;
    let title = identityPart(jobTitle).replace(/\bprogramme\b/g, 'program');
    if (['nityo infotech', 'nityo infotech indonesia'].includes(company) && region === 'jakarta' &&
        ['credit analyst english speaker', 'credit analyst english proficiency required'].includes(title)) {
      company = 'nityo infotech';
      title = 'credit analyst english';
    }
    if (company === 'prudential indonesia' && region === 'jakarta' && j.source === 'Lokr' &&
        !j.closed && title === 'actuarial modelling intern' && modellingDates.has(j.postedAt))
      company = 'prudential syariah';
    if (company === 'prudential syariah' && region === 'jakarta' && title === 'actuary modelling intern')
      title = 'actuarial modelling intern';
    // The Jakarta office and national placement list refer to the same cohort.
    if (company === 'bca' && ['BCA', 'Kalibrr'].includes(j.source)) {
      if ((['management development program mdp', 'wealth management program wmp'].includes(title)
           && ['jakarta', 'indonesia'].includes(region)) ||
          (title === 'credit analyst program' &&
           ['jakarta', 'bandung jakarta medan semarang surabaya'].includes(region)))
        region = 'bca program';
    }
    const k = JSON.stringify([company, title, region]);
    // Separate same-employer requisitions can have identical display text.
    // Group cross-posts for display only, retaining every attributed URL.
    j.links = j.url ? [{ name: j.source, url: j.url }] : [];
    let old = groups.get(k);
    if (!old) {
      groups.set(k, j);
      continue;
    }
    if (old.closed !== j.closed) {
      if (old.url && j.url && old.url !== j.url) {
        if (old.closed) {
          groups.set(k, j);
          groups.set(k + '#' + old.url, old);
        } else groups.set(k + '#' + j.url, j);
      } else if (old.closed) groups.set(k, j);
      continue;
    }
    if (
      old.links.some(
        (link) => j.source !== "Freehire" && link.name === j.source && j.url && link.url !== j.url,
      )
    ) {
      groups.set(k + '#' + j.url, j);
      continue;
    }
    const preferDirect = ['Lokr', 'Fungsi.id', 'Jooble Indonesia'].includes(old.source) &&
      !['Lokr', 'Fungsi.id', 'Jooble Indonesia'].includes(j.source);
    if ((old.review && !j.review) || (old.review === j.review &&
        (old.verification === 'snippet' || preferDirect) && j.verification === 'verified')) {
      // Never turn a snippet's experience claim into a verified one.
      old = {
        ...j,
        links: [...j.links, ...old.links.filter(link => link.url !== j.url)],
        sources: sourcesOf(old).map((name) => ({ name })),
        ...(old.verification === 'verified' && j.verification === 'verified' && !obsoleteCopy(old) && {
          statusChecked: (old.review === j.review && old.statusChecked === true) || j.statusChecked === true,
          actuarialCredential: (old.review === j.review && old.actuarialCredential === true) || j.actuarialCredential === true,
          experienceSignal: ['two_years', 'one_year'].find(
            signal => [old.experienceSignal, j.experienceSignal].includes(signal),
          ) || j.experienceSignal,
        }),
      };
      groups.set(k, old);
    }
    if (j.review === old.review && j.actuarialCredential === true) old.actuarialCredential = true;
    if (j.review === old.review && j.statusChecked === true) old.statusChecked = true;
    // On cross-posts, do not hide stricter experience indications.
    const experienceRank = [
      'title_only',
      'early_career',
      'graduate',
      'one_year',
      'two_years',
    ];
    if (
      (j.review === old.review || (!obsoleteCopy(j) && ['one_year', 'two_years'].includes(j.experienceSignal))) &&
      j.verification !== 'snippet' && old.verification !== 'snippet' &&
      experienceRank.indexOf(j.experienceSignal) >
        experienceRank.indexOf(old.experienceSignal)
    )
      old.experienceSignal = j.experienceSignal;
    old.sources = [...new Set([...sourcesOf(old), ...sourcesOf(j)])].map(
      (name) => ({ name }),
    );
    if (j.url && !old.links.some((link) => link.url === j.url))
      old.links.push(...j.links);
  }
  return [...groups.values()];
}
// Keep historical evidence accessible under Semua without calling it closed.
function recommended(job) {
  return (
    !job.closed && !job.review &&
    !/\bbnp[\s.-]*paribas\b/i.test(job.company || '') &&
    !/\b(?:senior|sr|principal|director|manager|managerial|supervisor|head|fellow|fsai|fsa|fcas|manajer|kepala)\b/i.test((job.title || '').replace(/^\s*sr\s*&\s*t\b/i, '')) &&
    job.actuarialCredential !== true &&
    job.statusChecked !== true
  );
}

export function filterJobs(
  jobs,
  {
    query = '',
    category = '',
    source = '',
    location = '',
    experience = '',
    age = '',
    scope = 'active',
    sort = 'fit',
  } = {},
  now = new Date(),
) {
  const text = query.toLowerCase().trim();
  const shortlist = sort === 'shortlist' && scope === 'active';
  const rank = new Map();
  const result = jobs
    .filter((j) => {
      if (shortlist) {
        const checked = daysAgo(j.lastVerified, now);
        const age = daysAgo(j.postedAt, now);
        if (j.verification !== 'verified' || !/^https:\/\//.test(j.url || '') ||
            !Number.isFinite(checked) || checked < 0 || checked > 7 ||
            (age !== null && age > 180 && !j.deadline) ||
            relevanceScore(j.match) === null || (age !== null && age < 0)) return false;
        const experienceBonus = {graduate:12, early_career:3, one_year:-3, two_years:-8};
        rank.set(j, Number(j.match) +
          (Object.hasOwn(experienceBonus, j.experienceSignal) ? experienceBonus[j.experienceSignal] : 0) +
          (j.category === 'Aktuaria' ? 8 : 0) +
          (age !== null && age <= 30 ? 4 : 0));
      }
      if (scope === 'review' && !j.review) return false;
      if (scope === 'active' && !recommended(j)) return false;
      if (scope !== 'all' && j.closed !== (scope === 'closed')) return false;
      if (experience) {
        if (
          j.verification === 'snippet' ||
          j.actuarialCredential === true ||
          j.statusChecked === true
        )
          return false;
        const signals =
          experience === 'junior'
            ? ['graduate', 'one_year', 'two_years']
            : ['graduate'];
        if (!signals.includes(j.experienceSignal)) return false;
      }
      if (category && j.category !== category) return false;
      if (source && !sourcesOf(j).includes(source)) return false;
      if (location && !sameRegion(j.location || '', location)) return false;
      if (
        text &&
        ![j.title, j.company, j.location, j.category]
          .join(' ')
          .toLowerCase()
          .includes(text)
      )
        return false;
      if (age === 'unknown') return !j.postedAt;
      if (age) {
        const days = daysAgo(j.postedAt, now);
        if (days === null || !Number.isFinite(days) || days < 0) return false;
        return age === 'old'
          ? days >= 30
          : age === '0'
            ? days === 0
            : days < Number(age);
      }
      return true;
    })
    .sort((a, b) => {
      if (sort === 'deadline')
        return (a.deadline || '9999').localeCompare(b.deadline || '9999');
      if (shortlist) {
        const advantage = rank.get(b) - rank.get(a);
        if (advantage) return advantage;
      }
      const newest =
        (b.postedAt || '').localeCompare(a.postedAt || '') ||
        (b.firstSeen || '').localeCompare(a.firstSeen || '');
      return sort === 'new'
        ? newest
        : (Number(b.match) || 0) - (Number(a.match) || 0) || newest;
    });
  return shortlist ? result.slice(0,30) : result;
}
export function metrics(jobs, now = new Date()) {
  const date = today(now),
    active = jobs.filter(recommended);
  return {
    active: active.length,
    recent: active.filter((j) => {
      const n = daysAgo(j.postedAt, now);
      return n !== null && n >= 0 && n < 7;
    }).length,
    deadline: active.filter(
      (j) =>
        j.deadline &&
        j.deadline >= date &&
        (Date.parse(j.deadline) - Date.parse(date)) / 86400000 <= 7,
    ).length,
  };
}
