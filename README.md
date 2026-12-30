# Radar Karier · GitHub Pages

Public web shell, encrypted career data. GitHub Actions checks snapshot age hourly and requests a scheduled sync after six hours. Actual start times vary. See [eligibility checks and scheduling](docs/verification-cadence.md). See [release checks and source development](docs/release-and-sources.md), [previous coverage, setup and rollback](docs/discovery.md) and the [initial audit](docs/stability.md). No GPT, OpenAI service, or AI API is used.

## First setup

Enable repository Settings → Pages → Source: GitHub Actions. Add repository Actions secret **RADAR_PASSWORD** with a unique password of at least 16 characters (a long random passphrase is best). Run Actions → Radar Karier → Run workflow. Use the same password on the published site. Never commit it.

## Privacy

Only `web/` is published. Data is encrypted before commit and upload with AES-256-GCM; PBKDF2-SHA256 uses 600,000 iterations, a fresh 32-byte salt and 12-byte nonce each time. Decryption happens in the browser. No password, decryption key, or decrypted data is saved in browser storage. The raw snapshot exists only in a temporary runner directory, is removed after collection and is not logged or uploaded as an artifact.

The shell and encrypted bytes are public. This is encryption, not server-side authentication: weak passwords can be guessed offline, and anyone who knows the password can read and share the data. Use a unique strong password. Historical ciphertext remains in Git history; changing the password does not revoke old copies. Password changes deliberately fail closed if old data cannot be decrypted; perform a deliberate re-encryption migration before rotating.

Old private project `satria-d/radar-karier` remains private and retains its existing data. This public Pages repo does not expose that repo or its plaintext records. Optional bootstrap secret RADAR_SEED holds the compressed legacy snapshot, read only before the first encrypted snapshot exists. Thereafter the collector decrypts and merges the previous encrypted snapshot, preserving history across source outages. No cross-repository token is needed.

## Source integrity

The scheduled collector supports public HTML boards, Bank Mandiri, EY, Zurich, Deloitte and StraitsX, seven Lever employers, Jobicy, public RSS feeds, YubHub, Jobs Every Hour, Lokr and Fungsi.id. Source rules and actual results vary. Himalayas contributes aggregate signals only. [Jooble Indonesia](docs/jooble.md) passed a production sync on 22 December 2026. Jooble and read-only OAuth alerts for a dedicated mailbox are skipped when their respective credentials are absent. See [results, access and setup](docs/graduate.md) and the [earlier source matrix](docs/automation.md). No manual search is required to operate the collector.

Robots rules and access denials stop collection. The dashboard retains history and marks unconfirmed sources. A failed request or missing result cannot close a vacancy. Only confirmed status or an explicit source deadline can archive a listing. Legacy encrypted snapshots can still display old source settings until a successful sync with the new code.

Health information and retry windows stay inside the encrypted snapshot. On a total outage only metadata changes. If every source is on cooldown the encrypted file stays unchanged. Ordinary code pushes reuse the committed snapshot. Start a release merge message with `[radar-sync] ` to request a full sync before publication. Only numeric coverage and Jooble counters enter the public run log. Scheduled and manual main runs can refresh it. Pull requests run checks only.

## Checks

Use Python 3.12 and Node 24 in a clean checkout with the existing encrypted bundle. No production password is needed.

```sh
python -m pip install -r requirements.txt playwright==1.62.0
python -m playwright install --with-deps chromium --only-shell
npm ci --ignore-scripts
npm test
python -m unittest discover -s tests
python tests/browser.py
node scripts/check-pages.mjs
```

Browser tests use synthetic encrypted fixtures on loopback. Set CHROMIUM_PATH to use an existing Chromium executable. To benchmark an older checkout, point RADAR_WEB at its web folder and set RADAR_BASELINE=1 for that run only. The baseline mode measures refresh without asserting the new behavior.

### Read-only coverage diagnostic

The optional public diagnostic measures source-level success, relevant links, estimated unique positions and detail links with explicit graduate/no-experience signals. It uses empty history, no optional credentials, no production password, and emits aggregate counts only. It does not establish coverage parity with blocked portals. The default excludes the six sources skipped in the 21 December follow-up sample. Use `--include-paused NAME` only after authorization and the source's retry window have been confirmed. The separate GitHub Actions workflow is manual only; normal PR verification remains offline.

```sh
python scripts/measure-coverage.py
```
