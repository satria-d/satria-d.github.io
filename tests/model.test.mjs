import { test } from 'node:test';
import assert from 'node:assert/strict';
import {
  today,
  daysAgo,
  normalized,
  filterJobs,
  metrics,
  ageLabel,
} from '../web/model.mjs';
const now = new Date('2026-11-20T18:00:00Z'); // 21 Nov WIB
const sample = [
  {
    title: 'Actuarial Analyst',
    company: 'A',
    location: 'Jakarta',
    category: 'Aktuaria',
    source: 'LinkedIn',
    sources: [{ name: 'Karier resmi' }],
    match: 95,
    postedAt: '2026-11-20',
    closed: false,
  },
  {
    title: 'Data Analyst',
    company: 'B',
    location: 'Bandung',
    category: 'Data & BI',
    source: 'Glints',
    postedAt: null,
    firstSeen: '2026-11-21',
    closed: false,
  },
  {
    title: 'Credit Analyst',
    company: 'C',
    location: 'Jakarta',
    category: 'Risk & Kredit',
    source: 'Kalibrr',
    postedAt: '2026-11-19',
    deadline: '2026-11-20',
    closed: false,
  },
  {
    title: 'Graduate Program',
    company: 'D',
    location: 'Indonesia',
    category: 'MT / ODP',
    source: 'Karier resmi',
    postedAt: '2026-11-22',
    deadline: '2026-11-24',
    closed: false,
  },
];
test('WIB day boundary and expired deadlines are consistent across filters and metrics', () => {
  assert.equal(today(now), '2026-11-21');
  assert.equal(daysAgo('2026-11-20', now), 1);
  const jobs = normalized(sample, now);
  assert.equal(jobs[2].closed, true);
  assert.equal(filterJobs(jobs, { scope: 'closed' }, now).length, 1);
  assert.deepEqual(metrics(jobs, now), { active: 3, recent: 1, deadline: 1 });
});
test('Combined category/location/source filters and missing dates do not use discovery timestamps', () => {
  const jobs = normalized(sample, now);
  assert.equal(
    filterJobs(
      jobs,
      { category: 'Aktuaria', location: 'Jakarta', source: 'Karier resmi' },
      now,
    )[0].company,
    'A',
  );
  assert.deepEqual(
    filterJobs(jobs, { age: 'unknown' }, now).map((j) => j.company),
    ['B'],
  );
  assert.equal(filterJobs(jobs, { age: '0' }, now).length, 0);
  assert.equal(ageLabel(null, false, now), 'Tanggal posting belum tercantum');
});
test('Archived duplicate never hides an active vacancy', () => {
  const j = sample[0];
  assert.equal(normalized([{ ...j, closed: true }, j], now).length, 1);
  assert.equal(normalized([{ ...j, closed: true }, j], now)[0].closed, false);
  assert.equal(
    filterJobs(normalized(sample, now), { query: 'nothing-matches' }, now)
      .length,
    0,
  );
});
test('Mixed records, malformed dates and source arrays cannot crash filters', () => {
  const rows = normalized(
    [
      null,
      {},
      12,
      { title: 1, company: 'A' },
      {
        ...sample[0],
        sources: {},
        location: 7,
        deadline: '2000-02-30',
        postedAt: 42,
        firstSeen: [],
      },
      { ...sample[0], company: 'C', sources: [null], deadline: 'bad' },
    ],
    now,
  );
  assert.equal(
    filterJobs(rows, { source: 'LinkedIn', age: 'unknown' }, now).length,
    1,
  );
  assert.equal(metrics(rows, now).active, 2);
  assert.equal(filterJobs(rows, { location: 'Bandung' }).length, 0);
});
test('Equivalent active vacancies retain both filter sources', () => {
  const jobs = normalized([sample[0], { ...sample[0], source: 'Extra' }], now);
  assert.equal(jobs.length, 1);
  assert.equal(filterJobs(jobs, { source: 'Extra' }).length, 1);
});

test('Separate opening IDs survive same-title grouping, with cross-post URLs credited', () => {
  const j = { ...sample[0], url: 'https://example.org/1' };
  const jobs = normalized(
    [
      j,
      { ...j, url: 'https://example.org/2' },
      { ...j, source: 'Jobicy', url: 'https://jobicy.com/jobs/3' },
    ],
    now,
  );
  assert.equal(jobs.length, 2);
  assert.equal(jobs[0].links[1].url, 'https://jobicy.com/jobs/3');
  assert.equal(filterJobs(jobs, { source: 'Jobicy' }, now).length, 1);
});
test('An archived requisition and new one with a different URL remain accessible', () => {
  const j = { ...sample[0], url: 'https://example.org/1', closed: true };
  const jobs = normalized(
    [j, { ...j, url: 'https://example.org/2', closed: false }],
    now,
  );
  assert.equal(filterJobs(jobs, { scope: 'closed' }, now).length, 1);
  assert.equal(filterJobs(jobs, {}, now).length, 1);
});
test('Expiry time is respected and unknown dates cannot trigger closure', () => {
  const j = { ...sample[0], expiresAt: '2026-11-20T17:59:59Z' };
  assert.equal(normalized([j], now)[0].closed, true);
  assert.equal(
    normalized([{ ...j, expiresAt: 'unknown' }], now)[0].closed,
    false,
  );
});
test('Indonesian company aliases group across sources, preserving all links', () => {
  const j = {
    ...sample[0],
    company: 'PT. Nusantara Tbk',
    location: 'Kota Bandung, Indonesia',
    source: 'Dealls',
    url: 'https://dealls.com/1',
  };
  const other = {
    ...j,
    company: 'Nusantara',
    location: 'Bandung',
    source: 'Glints',
    url: 'https://glints.com/2',
  };
  const result = normalized([j, other], now);
  assert.equal(result.length, 1);
  assert.equal(result[0].links.length, 2);
  assert.equal(filterJobs(result, { source: 'Glints' }, now).length, 1);
});
test('Greater Jakarta excludes Bandung, malformed timestamps do not close jobs', () => {
  const rows = normalized(
    ['Depok', 'Tangerang', 'Jakarta Selatan', 'Bandung'].map((location, i) => ({
      ...sample[0],
      location,
      expiresAt: i ? '12/12/2001' : '2001-02-30T00:00:00Z',
    })),
    now,
  );
  assert.equal(filterJobs(rows, { location: 'Jabodetabek' }, now).length, 3);
  assert.equal(rows.filter((j) => j.closed).length, 0);
});
test('Financial cross-posts keep separate specialties and multi-city postings', () => {
  const first = {
    ...sample[0],
    company: 'PT. Sample (Persero) Tbk',
    title: 'Actuarial Analyst',
    location: 'Jakarta Selatan',
    source: 'Kalibrr',
    url: 'https://example.org/a',
  };
  const other = {
    ...first,
    company: 'Sample',
    location: 'DKI Jakarta, Indonesia',
    source: 'Glints',
    url: 'https://example.org/b',
  };
  const result = normalized(
    [
      first,
      other,
      { ...other, location: 'Jakarta / Bandung', url: 'https://example.org/c' },
      {
        ...other,
        title: 'Actuarial Analyst (Reserving)',
        url: 'https://example.org/d',
      },
    ],
    now,
  );
  assert.equal(result.length, 3);
  assert.equal(result[0].links.length, 2);
});

test('Ineligible legacy rows stay accessible without inflating active counts', () => {
  const rows = normalized(
    [
      { ...sample[0], actuarialCredential: true },
      { ...sample[1], statusChecked: true, closed: false },
      {
        ...sample[0],
        title: 'Risk Analyst',
        statusChecked: '2026-11-20T12:00:00Z',
        postedAt: '2027-01-01',
      },
    ],
    now,
  );
  assert.equal(filterJobs(rows, { scope: 'all' }, now).length, 3);
  assert.equal(filterJobs(rows, { scope: 'closed' }, now).length, 0);
  assert.equal(metrics(rows, now).active, 1);
  const active = filterJobs(rows, {}, now);
  assert.equal(active.length, 1);
  assert.equal(metrics(rows, now).recent, 0);
});

test('Bandung and programme aliases match the collector without losing originals', () => {
  const rows = normalized(
    [
      {
        ...sample[0],
        location: 'Bandung, West Java',
        title: 'Graduate Banking Programme',
        url: 'https://example.org/1',
      },
      {
        ...sample[0],
        location: 'Kota Bandung, Jawa Barat',
        title: 'Graduate Banking Program',
        source: 'Lokr',
        url: 'https://example.org/2',
      },
    ],
    now,
  );
  assert.equal(rows.length, 1);
  assert.equal(rows[0].links.length, 2);
});

test('Experience filters require a detail signal and exclude snippets in either order', () => {
  const snippet = {
    ...sample[0],
    source: 'Alert',
    verification: 'snippet',
    experienceSignal: 'graduate',
    url: 'https://example.org/1',
  };
  const detail = {
    ...sample[0],
    source: 'Lokr',
    verification: 'verified',
    experienceSignal: 'one_year',
    url: 'https://example.org/2',
  };
  for (const pair of [
    [snippet, detail],
    [detail, snippet],
  ]) {
    const grouped = normalized(pair, now);
    assert.equal(
      filterJobs(grouped, { experience: 'graduate' }, now).length,
      0,
    );
    assert.equal(filterJobs(grouped, { experience: 'junior' }, now).length, 1);
    assert.equal(grouped[0].links.length, 2);
    assert.equal(grouped[0].source, 'Lokr');
  }
  assert.equal(
    filterJobs([snippet], { experience: 'graduate' }, now).length,
    0,
  );
  const noSignal = { ...detail };
  delete noSignal.experienceSignal;
  assert.equal(
    filterJobs(
      normalized([snippet, noSignal], now),
      { experience: 'graduate' },
      now,
    ).length,
    0,
  );
});

test('Archived programme labels, separate filters and ranking of verified openings', () => {
  const rows = normalized(Array.from({length:36}, (_,i)=>({
    company:'Firm '+i,title:i===0?'Banking Graduate Programme':'MDP',location:'Bandung',
    category:'MT / ODP',url:'https://example.org/'+i,source:'Firm',match:90,
    verification:i===1?'snippet':'verified',experienceSignal:i===0?'graduate':'one_year',
    lastVerified:i===2?'2025-01-01':'2026-11-21',
  })),now);
  assert.equal(filterJobs(rows,{category:'Graduate Programs'},now).length,1);
  assert.equal(filterJobs(rows,{category:'MT / ODP'},now).length,35);
  const result=filterJobs(rows,{sort:'shortlist'},now);
  assert.equal(result.length,30);
  assert.equal(result[0].company,'Firm 0');
  assert.ok(!result.some(j=>['Firm 1','Firm 2'].includes(j.company)));
});

test('Equivalent location suffix and StraitsX alias prefer a direct verified link without losing portal attribution',()=>{
  const job={company:'StraitsX (Fazz group)',title:'Banking Operations Intern (Jakarta Selatan)',location:'Jakarta',verification:'verified',url:'https://example.org/post',source:'Lokr',experienceSignal:'two_years'};
  const direct={...job,source:'StraitsX · Karier',company:'StraitsX',title:'Banking Operations Intern',location:'Jakarta, Jakarta, Indonesia',url:'https://example.org/original',experienceSignal:'graduate'};
  const rows=normalized([job,direct],now);
  assert.equal(rows.length,1);
  assert.deepEqual(rows[0].links.map(x=>x.url),[direct.url,job.url]);
  assert.equal(rows[0].experienceSignal,'two_years');
  assert.equal(normalized([job,{...direct,title:'Banking Operations Intern (Treasury)'}],now).length,2);
});

test('Workable employer aliases preserve direct posting and aggregator links', () => {
  const base = { title: 'Treasury Support', location: 'West Jakarta', verification: 'verified', match: 90 };
  const rows = normalized([
    { ...base, company: 'Funding Societies', source: 'Fungsi.id', url: 'https://fungsi.id/treasury' },
    { ...base, company: 'Funding Societies | Modalku Group', source: 'Funding Societies · Karier', url: 'https://apply.workable.com/j/EXAMPLE1' },
  ], now);
  assert.equal(rows.length, 1);
  assert.equal(rows[0].source, 'Funding Societies · Karier');
  assert.equal(rows[0].links.length, 2);
});

test('SR&T is a division, while Sr and Senior remain excluded', () => {
  const titles = ['SR&T - Amplify Program', 'SR&T Senior Analyst', 'Sr. Analyst'];
  const rows = titles.map((title) => ({ ...sample[0], title }));
  assert.deepEqual(filterJobs(rows).map(j => j.title), [titles[0]]);
});

test('BCA national programs keep both URLs and the bank placement list', () => {
  const direct = {company:'BCA', source:'BCA', title:'Credit Analyst Program',
    url:'https://example.org/direct', verification:'verified',
    location:'Bandung Jakarta Medan Semarang Surabaya'};
  const listing = {...direct, source:'Kalibrr', company:'PT Bank Central Asia Tbk',
    url:'https://example.org/listing', verification:'snippet', location:'Jakarta'};
  for (const pair of [[listing,direct], [direct,listing]]) {
    const rows = normalized(pair,now);
    assert.equal(rows.length,1);
    assert.equal(rows[0].links.length,2);
    assert.equal(rows[0].location,direct.location);
    assert.equal(rows[0].url,direct.url);
  }
  assert.equal(normalized([direct,{...listing,location:'Bali'}],now).length,2);
});

test('Syndicated programme variants count once without merging other locations or promoting snippets', () => {
  const a = {...sample[0], title:'Actuarial Modelling Intern', source:'Freehire', company:'Prudential Syariah',
    url:'https://freehire.me/jobs/one', verification:'snippet', experienceSignal:'graduate'};
  const b = {...a, title:'Actuary Modelling Intern', url:'https://freehire.me/jobs/two'};
  const rows = normalized([a,b],now);
  assert.equal(rows.length,1);
  assert.equal(rows[0].links.length,2);
  assert.equal(filterJobs(rows,{experience:'graduate'}).length,0);
  assert.equal(normalized([a,{...b,location:'Bandung'}],now).length,2);
  const credit = {...a, title:'Credit Analyst (English Speaker)', company:'Nityo Infotech'};
  assert.equal(normalized([credit,{...b,company:'Nityo Infotech Indonesia',
    title:'Credit Analyst (English Proficiency Required)'}],now).length,1);
});

test('Old aggregator leads remain searchable outside active and archived scopes', () => {
  const old = {...sample[0], source:'Freehire', verification:'snippet', publisherSeen:'2026-11-13',
    url:'https://freehire.me/jobs/test-post', postedAt:'2026-11-12', lastVerified:'2026-11-21'};
  const fresh = {...old, publisherSeen:'2026-11-14'};
  const list = normalized([old],now);
  assert.equal(filterJobs(list,{},now).length,0);
  assert.equal(metrics(list,now).active,0);
  assert.equal(filterJobs(list,{scope:'review'},now).length,1);
  assert.equal(filterJobs(list,{scope:'closed'},now).length,0);
  assert.equal(filterJobs(list,{scope:'all'},now).length,1);
  assert.equal(filterJobs(normalized([fresh],now),{},now).length,1);
  for(const input of [{...fresh,staleListing:true},{...fresh,publisherClosed:true},
    {...fresh,deadline:'2026-11-18'},{...fresh,source:'Jooble Indonesia',updatedOn:null},
    {...fresh,source:'Jooble Indonesia',updatedOn:'2026-11-06'}, {...fresh,lastVerified:'2026-11-02'}])
    assert.equal(filterJobs(normalized([input],now),{},now).length,0);
  const direct={...fresh,source:'Insurer',verification:'verified',url:'https://example.org/verified'};
  for(const pair of [[old,direct],[direct,old]]) {
    const rows=normalized(pair,now);
    assert.equal(rows.length,1);
    assert.equal(rows[0].url,direct.url);
    assert.equal(rows[0].links.length,2);
    assert.equal(metrics(rows,now).active,1);
  }
});

test('Undated employer listings require recent direct verification, preserving the archive', () => {
  const now = new Date('2026-12-30T05:00:00Z');
  for (const source of ['FLIN', 'KPMG']) {
    const listing = {company:source,source,title:'Risk Analyst',verification:'verified'};
    for (const lastVerified of [undefined, '2026-12-22T05:00:00Z']) {
      const rows = normalized([{...listing,lastVerified}], now);
      assert.equal(filterJobs(rows,{},now).length,0);
      assert.equal(filterJobs(rows,{scope:'review'},now).length,1);
      assert.equal(filterJobs(rows,{scope:'closed'},now).length,0);
    }
    assert.equal(filterJobs(normalized([{...listing,lastVerified:'2026-12-30T01:00:00Z'}],now),{},now).length,1);
  }
});

test('Dated insurer cross-post uses a verified detail and retains both links', () => {
  const index = {company:'Prudential Syariah', title:'Actuarial Modelling Intern',
    location:'Jakarta', source:'Freehire', publisher:'workday', verification:'snippet',
    url:'https://freehire.me/jobs/example', postedAt:'2026-11-20', publisherSeen:'2026-11-20',
    experienceSignal:'graduate'};
  const detail = {...index, source:'Lokr', publisher:undefined, company:'Prudential Indonesia',
    verification:'verified',experienceSignal:'title_only',url:'https://lokr.id/job-opening/test'};
  for (const entries of [[index,detail],[detail,index]]) {
    const list = normalized(entries,now);
    assert.equal(list.length,1);
    assert.equal(list[0].links.length,2);
    assert.equal(list[0].url,detail.url);
    assert.equal(filterJobs(list,{experience:'graduate'},now).length,0);
  }
  for (const edit of [{postedAt:'2026-11-19'},{postedAt:null},{location:'Bandung'},
    {source:'Fungsi.id'}, {closed:true}, {title:'Actuarial Pricing Intern'}])
    assert.equal(normalized([index,{...detail,...edit}],now).length,2);
  assert.equal(normalized([{...index,publisher:'linkedin'},detail],now).length,2);
});

test('A withdrawn or stale detail cannot change live graduate eligibility in either order', () => {
  const live={...sample[0],source:'Employer',url:'https://example.org/job',
    experienceSignal:'graduate',verification:'verified'};
  for(const edit of [{publisherClosed:true},{staleListing:true},{postedAt:'2026-09-01'}]) {
    const withdrawn={...live,source:'Lokr',url:'https://lokr.id/job-opening/old',
      experienceSignal:'two_years',actuarialCredential:true,statusChecked:true,...edit};
    for(const pair of [[live,withdrawn],[withdrawn,live]]) {
      const list=normalized(pair,now);
      assert.equal(list.length,1);
      assert.equal(list[0].links.length,2);
      assert.equal(filterJobs(list,{experience:'graduate'},now).length,1);
    }
  }
});

test('Verification timestamps use the WIB date at the seven-day boundary', () => {
  const row={...sample[0],source:'KPMG',url:'https://example.org/job',
    verification:'verified',lastVerified:'2026-11-13T17:00:00Z'};
  assert.equal(daysAgo(row.lastVerified,now),7);
  assert.equal(daysAgo('2026-11-13T16:59:59Z',now),8);
  assert.equal(daysAgo('2026-11-14T00:00:00+07:00',now),7);
  for(const value of ['2026-11-14invalid','2026-02-30T12:00:00Z','bad',{}])
    assert.equal(daysAgo(value,now),null);
  assert.equal(filterJobs(normalized([row],now),{sort:'shortlist'},now).length,1);
});

test('portal notices and publisher ages never inflate active roles', () => {
  const base = {...sample[1],lastVerified:'2026-11-21',verification:'verified'};
  for (const source of ['PFI Mega Life','CAR Life Insurance','RWI Consulting','MSIG Indonesia','Atlas Reinsurance Broker','Bank Sinarmas']) {
    assert.equal(normalized([{...base,source}],now)[0].review,false);
    assert.equal(normalized([{...base,source,lastVerified:'2026-11-13'}],now)[0].review,true);
    assert.equal(normalized([{...base,source,applicationUnconfirmed:true}],now)[0].review,true);
  }
  const board={...base,source:'Info Loker Banten',verification:'snippet'};
  assert.equal(normalized([{...board,postedAt:'2026-11-06'}],now)[0].review,true);
  assert.equal(normalized([{...board,postedAt:'2026-11-07'}],now)[0].review,false);
});

test('company and campus programmes expire on their deadline in WIB and go to review after seven days without a check', () => {
  for (const source of ['ITS Career Center','Indosat Ooredoo Hutchison','Mandiri Utama Finance']) {
    const row = {...sample[0],source,verification:'verified',lastVerified:'2026-11-21',deadline:'2026-11-21'};
    const [current] = normalized([row], now);
    assert.equal(current.closed, false);
    assert.equal(current.review, false);
    assert.equal(normalized([{...row,deadline:'2026-11-20'}],now)[0].closed, true);
    assert.equal(normalized([{...row,lastVerified:'2026-11-13'}],now)[0].review, true);
    assert.equal(normalized([{...row,applicationUnconfirmed:true}],now)[0].review, true);
  }
});

test('renewed publisher evidence expires separately from the original posting date', () => {
  const row = {...sample[0], source:'Lokr', datedConfirmation:true, degreeSignal:true,
    experienceSignal:'graduate', verification:'verified', lastVerified:'2026-11-20',
    postedAt:'2026-10-01', publisherConfirmedOn:'2026-11-15'};
  assert.equal(normalized([row],now)[0].review,false);
  for (const change of [{publisherConfirmedOn:'2026-11-14'}, {publisherConfirmedOn:'2026-11-22'},
    {degreeSignal:false}, {applicationUnconfirmed:true}, {datedConfirmation:false}, {postedAt:'2025-11-21'}])
    assert.equal(normalized([{...row,...change}],now)[0].review,true);
});

test('Deloitte regional aliases only collapse the same graduate track in the same city', () => {
  const job = {...sample[0], title:'SR&T - Amplify Program',company:'Deloitte',source:'Deloitte',location:'Jakarta',url:'https://example.org/a'};
  const copy = {...job, company:'Deloitte Southeast Asia',source:'Lokr',url:'https://example.org/b'};
  assert.equal(normalized([job,copy],now).length,1);
  assert.equal(normalized([job,{...copy,source:'Deloitte'}],now).length,2);
  assert.equal(normalized([job,{...copy,title:'T&T - Amplify Program'}],now).length,2);
  assert.equal(normalized([job,{...copy,location:'Bandung'}],now).length,2);
});
