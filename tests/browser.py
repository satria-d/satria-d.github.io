"""Serve the Pages directory on loopback, substituting only synthetic ciphertext."""

import os
import secrets
import statistics
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from playwright.sync_api import sync_playwright

WEB = Path(os.getenv("RADAR_WEB", "web")).resolve()


class Pages(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(WEB), **kwargs)

    def log_message(self, *args):
        pass

    def do_GET(self):
        if self.path != "/data.enc.json":
            return super().do_GET()
        server = self.server
        server.requests += 1
        if server.offline:
            self.send_error(503)
            return
        if self.headers.get("If-None-Match") == server.etag:
            server.validations += 1
            self.send_response(304)
        else:
            self.send_response(200)
            self.send_header("Content-Length", str(len(server.data)))
            self.send_header("Content-Type", "application/json")
        self.send_header("Cache-Control", "no-cache")
        self.send_header("ETag", server.etag)
        self.end_headers()
        if self.headers.get("If-None-Match") != server.etag:
            self.wfile.write(server.data)


def check(page, server):
    errors = []
    page.on("pageerror", lambda _: errors.append("runtime"))
    page.set_default_timeout(6000)
    page.add_init_script("""window.kdfs=0;
    const orig=SubtleCrypto.prototype.deriveKey;
    SubtleCrypto.prototype.deriveKey=function(...args){window.kdfs++;return orig.apply(this,args)};""")
    page.goto("http://127.0.0.1:" + str(server.server_port))
    page.locator("#gate").wait_for()
    assert page.evaluate("""async () => {
      const {card} = await import('./app.mjs');
      const url = 'https://example.org/primary';
      const node = card({title:'Analyst',company:'Example',source:'Example',url,
        location:'Bandung',category:'Data & BI',match:85,
        links:[{name:'Example',url},{name:'Jooble Indonesia',url:'https://id.jooble.org/away/123'}]});
      const alt=node.querySelector('a[href^="https://id.jooble.org/away/"]');
      return node.textContent.includes('Tujuan akhir belum diperiksa') &&
        !!alt && alt.relList.contains('noreferrer') && alt.relList.contains('noopener');
    }""")
    password = secrets.token_urlsafe(25)

    def fixture(mode):
        server.data = page.evaluate(
            """async ([key,mode])=>{
          const {seal}=await import('./crypto.mjs');
          const jobs=Array.from({length:240},(_,i)=>({company:'Company '+i,title:'Analyst '+i,
            location:'Bandung',match:85,source:'Example',category:'Data & BI',url:'https://example.org/'+i,
            postedAt:'2026-01-01',evidence:'Example '.repeat(60)}));
          jobs.push({...jobs[0],title:'Actuarial Fellow',url:'https://example.org/fellow',actuarialCredential:true});
          jobs.push({...jobs[0],title:'Review example',url:'https://freehire.me/jobs/example',
            source:'Freehire',verification:'snippet',staleListing:true});
          jobs[0].category='Graduate Programs';
          jobs[0].verification='verified';
          jobs[0].postedAt=null;
          jobs[0].lastVerified=new Date().toISOString();
          jobs[1].experienceSignal='graduate';
          jobs[2].experienceSignal='two_years';
          if(mode==='bad')jobs.push(null,{...jobs[0],title:'Added',sources:42,location:{},deadline:'invalid',lastVerified:'invalid'});
          if(mode==='empty')jobs.length=0;
          return JSON.stringify(await seal({jobs,coverage:{successful:1,attempted:2,configured:3,activeUrls:240,estimatedUnique:232,categories:{Aktuaria:3,Perbankan:4},newUrls:2,knownDates:238,explicit:210,graduateSignals:12,uniqueExperience:{graduate:11}},lastSync:'2026-01-01',lastAttempt:'2026-01-01',
            sources:[{source:'Jooble Indonesia',status:'parse_error',partial:true,found:3,apiRequests:8,invalidRows:2,viaPublisher:{LinkedIn:1}},
             {source:'JobStreet',status:'blocked',stage:'robots',reason:'redirect_host',http:403,at:'2026-01-01'},
             {source:'Himalayas',status:'ok',signals:{'Data & BI':2}},{source:'Example',status:'ok',found:1,exclusive:3,estimatedUnique:5,categories:{Underwriting:2},discovered:42,checked:12},{source:'Glints',status:'manual',manualUrls:['https://glints.com/','https://glints.com/id/']}]},key));
        }""",
            [password, mode],
        ).encode()
        server.etag = '"' + mode + '"'

    def login(value):
        page.locator("#password").fill(value)
        page.locator("#submit").click()
        page.locator("#submit:enabled").wait_for(state="attached")

    def fits():
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"), (
            page.viewport_size
        )

    def refresh():
        return page.evaluate("""async ()=>{
          const button=document.querySelector('#refresh');
          const start=performance.now();
          button.click();button.click();
          while(button.disabled) await new Promise(resolve=>setTimeout(resolve,1));
          return performance.now()-start;
        }""")

    fixture("original")
    fits()
    login(secrets.token_urlsafe(23))
    assert page.locator("#gate").is_visible() and page.locator("#message").inner_text()
    login(password)
    assert page.locator("#total").inner_text() == "240"
    before = page.evaluate("kdfs")
    requests = server.requests
    validations = server.validations
    # Compare aggregate main-thread work and retained JavaScript heap, not just wall time.
    session = page.context.new_cdp_session(page)
    session.send("Performance.enable")

    def metrics():
        session.send("HeapProfiler.collectGarbage")
        return {
            m["name"]: m["value"]
            for m in session.send("Performance.getMetrics")["metrics"]
        }

    start = metrics()
    samples = [refresh() for _ in range(7)]
    end = metrics()
    print(
        "task_ms",
        round(1000 * (end["TaskDuration"] - start["TaskDuration"]), 1),
        "heap_before_kib",
        round(start["JSHeapUsedSize"] / 1024),
        "heap_after_kib",
        round(end["JSHeapUsedSize"] / 1024),
    )
    session.detach()
    diff = page.evaluate("kdfs") - before
    hits = server.validations - validations
    print(
        "width",
        page.viewport_size["width"],
        "median_ms",
        round(statistics.median(samples), 1),
        "kdfs",
        diff,
        "304",
        hits,
        "bytes",
        len(server.data),
    )
    assert server.requests - requests == 7
    if os.getenv("RADAR_BASELINE"):
        return
    assert diff == 0 and hits == 7
    # A new validator with identical bytes must still skip PBKDF2.
    server.etag = '"same-body"'
    refresh()
    assert page.evaluate("kdfs") == before
    validated = server.validations
    refresh()
    assert server.validations == validated + 1
    fits()
    assert "tingkat Fellow" not in page.locator("#feed-page").inner_text()
    assert "menerima fresh graduate" in page.locator("#feed-page").inner_text()
    page.locator("#categories button", has_text="Graduate Programs").click()
    assert page.locator(".job-card").count() == 1
    fits()
    page.locator("#reset").click()
    page.locator("#sort").select_option("shortlist")
    assert page.locator(".job-card").count() == 1
    page.locator("#reset").click()
    page.locator("#experience").select_option("graduate")
    assert page.locator(".job-card").count() == 1
    page.locator("#experience").select_option("junior")
    assert page.locator(".job-card").count() == 2
    fits()
    page.locator("#reset").click()
    page.locator("#scope-review").click()
    fits()
    assert page.locator(".job-card").count() == 1
    assert "Review example" in page.locator("#feed-page").inner_text()
    page.locator("#scope-closed").click()
    assert "Review example" not in page.locator("#feed-page").inner_text()
    page.locator("#scope-all").click()
    page.locator("#search").fill("Fellow")
    assert "tingkat Fellow" in page.locator("#feed-page").inner_text()
    page.locator("#scope-active").click()
    assert page.locator("#empty").is_visible()
    page.locator("#empty-reset").click()
    page.locator("#more").click()
    assert page.locator(".job-card").count() == 48
    page.locator("summary").first.click()
    refresh()
    assert page.locator("details").first.evaluate("e=>e.open")
    page.locator("#search").fill("unmatched")
    assert page.locator("#empty").is_visible()
    page.locator("#empty-reset").click()
    page.locator("#nav-sources").click()
    fits()
    assert "Sebagian iklan tidak terbaca" in page.locator("#sources").inner_text()
    assert "1 posisi via Jooble · penerbit LinkedIn" in page.locator("#sources").inner_text()
    assert "403" in page.locator("#sources").inner_text()
    assert "Pengalihan ke host lain" in page.locator("#sources").inner_text()
    assert "1 / 2" in page.locator("#coverage").inner_text()
    assert "Aktuaria 3" in page.locator("#coverage").inner_text()
    assert "Underwriting 2" in page.locator("#sources").inner_text()
    assert "232 posisi" in page.locator("#coverage").inner_text()
    assert "Sekitar 11 posisi berbeda menyebut menerima fresh graduate" in page.locator("#coverage").inner_text()
    assert "3 posisi terpantau" in page.locator("#sources").inner_text()
    assert "12 detail" in page.locator("#sources").inner_text()
    assert not page.locator("#dashboard").get_attribute("aria-busy")
    assert page.locator(".manual-links a").count() == 2
    assert "Data & BI (2)" in page.locator("#sources").inner_text()
    assert page.locator('a[href^="https://himalayas.app/"]').count() == 2
    page.locator("#nav-feed").click()
    server.offline = True
    refresh()
    assert (
        page.locator("#total").inner_text() == "240"
        and "belum berhasil" in page.locator("#notice").inner_text()
    )
    server.offline = False
    # Corrupt refresh with a new ETag cannot poison the last authenticated view.
    server.etag = '"damaged"'
    server.data = b'{"v":1}'
    refresh()
    assert page.locator("#total").inner_text() == "240"
    fixture("bad")
    refresh()
    assert page.locator("#total").inner_text() == "241"
    fixture("empty")
    refresh()
    assert page.locator("#empty").is_visible()
    page.evaluate(
        """()=>{document.querySelector('#refresh').click();document.querySelector('#lock').click()}"""
    )
    assert page.locator("#gate").is_visible() and page.locator(".job-card").count() == 0
    assert page.evaluate(
        "!localStorage.length&&!sessionStorage.length&&!document.querySelector('#password').value"
    )
    assert not page.locator("#coverage").text_content()
    login(password)
    assert page.locator("#empty").is_visible()
    page.locator(
        "#lock-mobile" if page.viewport_size["width"] < 751 else "#lock"
    ).click()
    assert not errors


with ThreadingHTTPServer(("127.0.0.1", 0), Pages) as server, sync_playwright() as p:
    server.offline = False
    server.requests = server.validations = 0
    threading.Thread(target=server.serve_forever, daemon=True).start()
    browser = p.chromium.launch(
        executable_path=os.getenv("CHROMIUM_PATH"), args=["--disable-gpu"]
    )
    for width in (1366, 390, 320):
        page = browser.new_page(
            viewport={"width": width, "height": 844},
            is_mobile=width < 751,
            has_touch=width < 751,
        )
        check(page, server)
        page.close()
    browser.close()
    server.shutdown()
