import contextlib
import functools
import http.server
import importlib.util
import json
import os
import sys
import threading
import urllib.parse as url
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RT = Path(os.environ["LOCALAPPDATA"]) / "ScrollCraft" / "runtime"
os.environ["PLAYWRIGHT_BROWSERS_PATH"] = str(RT / "browsers")
os.environ["PYTHONUTF8"] = "1"
os.environ["PATH"] = str(RT / "bin") + os.pathsep + os.environ["PATH"]
sys.dont_write_bytecode = True


def helper(name, mod):
    path = ROOT.parent / name / "scripts" / (mod + ".py")
    spec = importlib.util.spec_from_file_location(mod, path)
    obj = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(obj)
    return obj


def put(p, d):
    p.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf8")


def get(p):
    return json.loads(p.read_text(encoding="utf-8-sig"))


FPS = 60
W, H = 1440, 810


def guard(target, out):
    u = url.urlsplit(target)
    if u.scheme in ["http", "https"]:
        if not u.hostname or u.username or u.password:
            raise ValueError("Use a URL without embedded credentials")
        return target
    path = Path(target).resolve(strict=True)
    base = path if path.is_dir() else path.parent
    if out.is_relative_to(base) or base.is_relative_to(out):
        raise ValueError("Use a separate production folder outside the site")
    if not (path / "index.html" if path.is_dir() else path).is_file():
        raise ValueError(
            "Serve a staged app or pass its static build directory with index.html"
        )
    return str(path)


@contextlib.contextmanager
def serve(target):
    if url.urlsplit(target).scheme in ["http", "https"]:
        yield target
        return
    path = Path(target)
    folder = path if path.is_dir() else path.parent

    class SafeStatic(helper("frame-capture", "serve").Handler):
        def list_directory(self, path):
            return self.send_error(404)

        def send_head(self):
            requested = Path(self.translate_path(self.path)).resolve()
            if requested.is_dir():
                requested = (requested / "index.html").resolve()
            if (
                not requested.is_relative_to(folder)
                or any(x.startswith(".") for x in requested.relative_to(folder).parts)
                or requested.suffix.lower()
                in (".env", ".pem", ".key", ".py", ".ps1", ".bat", ".db", ".sqlite")
                or self.headers.get("Host") != f"127.0.0.1:{self.server.server_port}"
            ):
                return self.send_error(403)
            return super().send_head()

    with http.server.ThreadingHTTPServer(
        ("127.0.0.1", 0), functools.partial(SafeStatic, directory=str(folder))
    ) as srv:
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            yield f"http://127.0.0.1:{srv.server_port}/" + (
                "" if path.is_dir() else url.quote(path.name)
            )
        finally:
            srv.shutdown()


def launch(pw):
    return pw.chromium.launch(
        headless=True, chromium_sandbox=True, args=["--hide-scrollbars"]
    )


def session(browser, errors):
    ctx = browser.new_context(
        viewport={"width": W, "height": H},
        device_scale_factor=4 / 3,
        accept_downloads=False,
        service_workers="block",
        locale="en-US",
    )
    ctx.set_default_timeout(9000)

    def route(r):
        if r.request.method in ["GET", "HEAD", "OPTIONS"]:
            r.continue_()
        else:
            r.abort()

    ctx.route("**/*", route)
    ctx.route_web_socket("**/*", lambda ws: ws.close())
    page = ctx.new_page()
    page.on("pageerror", lambda e: errors.append(str(e)[:250]))
    page.on(
        "response",
        lambda r: (
            errors.append(str(r.status) + " " + r.url.split("?")[0][:180])
            if r.status >= 400
            else None
        ),
    )
    return page


def openpage(page, target):
    response = page.goto(target, wait_until="domcontentloaded", timeout=60000)
    if response and response.status >= 400:
        raise RuntimeError(f"Page returned {response.status}")
    page.evaluate(
        "Promise.race([document.fonts.ready,new Promise(r=>setTimeout(r,5000))]).then(()=>true)"
    )


def survey(target, out):
    from playwright.sync_api import sync_playwright

    src = guard(target, out)
    if out.exists() and any(out.iterdir()):
        raise ValueError("Choose a fresh production directory")
    out.mkdir(exist_ok=True, parents=True)
    errors = []
    with serve(src) as address, sync_playwright() as pw:
        b = launch(pw)
        page = session(b, errors)
        openpage(page, address)
        page.wait_for_timeout(1100)
        probe = page.evaluate(helper("site-check", "check").PROBE)
        data = page.evaluate("""() => {
          const clip=s=>(s||'').replace(/\\s+/g,' ').slice(0,150);
          return {title:document.title,description:document.querySelector('meta[name=description]')?.content,text:document.body.innerText.slice(0,10000),
          height:document.documentElement.scrollHeight,
          controls:[...document.querySelectorAll('h1,h2,h3,section,button,a,input,summary,[role=tab],[role=button],select')].filter(e=>e.getClientRects().length).slice(0,120).map(e=>{
            let r=e.getBoundingClientRect();return {tag:e.localName,id:e.id?'#'+CSS.escape(e.id):undefined,name:clip(e.ariaLabel||e.innerText||e.placeholder),href:e.getAttribute('href')?.split('?')[0],y:Math.round(r.y),x:Math.round(r.x)}
          })} }""")
        data.update(
            source=src, screen=[W, H], probe=probe, errors=errors, browser=b.version
        )
        page.screenshot(path=str(out / "landing.jpg"), quality=94)
        page.evaluate('scrollTo({top:document.body.scrollHeight,behavior:"instant"})')
        page.wait_for_timeout(400)
        page.screenshot(path=str(out / "bottom.jpg"), quality=92)
        put(out / "survey.json", data)
        b.close()
        print(json.dumps(data, ensure_ascii=False))
