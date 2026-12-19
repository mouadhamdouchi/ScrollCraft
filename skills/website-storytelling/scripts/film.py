import base64
import hashlib
import math
import time

from base import (
    FPS,
    H,
    Path,
    W,
    get,
    guard,
    helper,
    launch,
    openpage,
    put,
    serve,
    session,
    sys,
    url,
)
from playwright.sync_api import sync_playwright

rec = helper("frame-capture", "record")


def box(page, sel):
    el = page.locator(sel)
    if el.count() != 1:
        raise ValueError(f"Choose a unique visible target for {sel}, got {el.count()}")
    b = el.bounding_box()
    if not b or b["width"] <= 0 or b["height"] <= 0:
        raise ValueError("Invisible target " + sel)
    return [round(b[k], 2) for k in ("x", "y", "width", "height")]


def tick(page, clock, dt, y=None):
    page.evaluate(
        """async ([ms,y,clock])=>{
       if(y!==null) window.scrollTo({top:y,behavior:'instant'});
       if(clock) await window.__step(ms,null)
    }""",
        [dt, y, clock],
    )


def settle(page, clock, delay=0.48):
    page.wait_for_load_state("domcontentloaded")
    if clock:
        for _ in range(24):
            tick(page, clock, 1000 / FPS)
            page.wait_for_timeout(delay * 1000 / 24)
        page.evaluate("window.__arm()")
    else:
        page.wait_for_timeout(delay * 1000)
    page.evaluate(
        "Promise.race([document.fonts.ready,new Promise(r=>setTimeout(r,5000))]).then(()=>true)"
    )


def capture(out, data, preview=False):
    target = guard(get(out / "survey.json")["source"], out)
    prefix = "draft" if preview else "take"
    folder = out / prefix
    folder.mkdir(exist_ok=True)
    errors = []
    events = []
    frames = []
    clock = data["clock"]
    with serve(target) as address, sync_playwright() as pw:
        browser = launch(pw)
        page = session(browser, errors)
        if clock:
            page.add_init_script(rec.CLOCK)
        openpage(page, address)
        settle(page, clock, 1)
        cdp = page.context.new_cdp_session(page)
        last = None
        prev = None
        start = time.monotonic()
        for i, s in enumerate(data["shots"]):
            print(f"Take {i + 1}: {s['title']}", flush=True)
            if s.get("url"):
                dest = url.urljoin(address, s["url"])
                if url.urlsplit(dest)[:2] != url.urlsplit(address)[:2]:
                    raise ValueError("Shot must stay on the same site")
                openpage(page, dest)
                settle(page, clock, s.get("wait", 0.7))
            n0, n1, hit = s["start"], s["end"], s["hit"]
            sel = s.get("click", s.get("hover"))
            glide = round(s.get("glide", 1.7 if "scroll" in s else 0) * FPS)
            if hit + glide >= n1:
                raise ValueError("Scroll passes cut")
            event = {
                "shot": i + 1,
                "frame": hit,
                "target": sel,
                "glide": glide,
                "startY": page.evaluate("scrollY"),
            }
            static = s.get("static", data["static"])
            action = bool(sel or "scroll" in s)
            move = max(n0, hit - 49)
            endmove = hit + max(78, glide + 10)
            keys = {
                n0,
                n1 - 1,
                hit,
                move,
                hit + glide,
                min(n1 - 1, endmove),
                min(n1 - 1, hit + glide + 18),
            }
            if not static or action:
                lo, hi = (move, min(n1, endmove + 1)) if static else (n0, n1)
                keys.update(range(lo, hi, 10 if preview else 1))
            x0, y0 = 300, 510
            for f in sorted(k for k in keys if n0 <= k < n1):
                if sel and f == move:
                    x, y, w, h = event["box"] = box(page, sel)
                    cx, cy = x + w / 2, y + h / 2
                    if not (0 <= cx < W and 0 <= cy < H):
                        raise ValueError(f"Scroll to {sel} first")
                    x0 = cx + (-235 if cx > W / 2 else 235)
                    y0 = cy + (-125 if cy > H / 2 else 125)
                    event["from"] = [x0, y0]
                if sel and move <= f <= hit:
                    r = rec.smooth((f - move) / max(1, hit - move))
                    page.mouse.move(
                        x0 + (cx - x0) * r,
                        y0 + (cy - y0) * r - 32 * math.sin(math.pi * r),
                    )
                if f == hit and action:
                    sy = page.evaluate("scrollY")
                    if s.get("click"):
                        locator = page.locator(sel)
                        safe = locator.evaluate("""e=>{
                          const r=e.getBoundingClientRect(),p=document.elementFromPoint(r.x+r.width/2,r.y+r.height/2);
                          const a=e.closest('a');
                          return p && (p===e||e.contains(p)) && !e.disabled && !e.closest('input[type=file],input[type=submit],button[type=submit],button:not([type])[form],a[download]') && !(e.form && e.type==='submit') && (!a || (a.origin===location.origin&&(!a.target||a.target==='_self')))
                        }""")
                        if not safe:
                            raise RuntimeError("Blocked or obscured action " + sel)
                        before = page.url
                        page.mouse.click(cx, cy)
                        page.wait_for_timeout(max(120, s.get("wait", 0) * 1000))
                        if page.url.split("#")[0] != before.split("#")[0]:
                            settle(page, clock)
                        if url.urlsplit(page.url)[:2] != url.urlsplit(address)[:2]:
                            raise RuntimeError("Unexpected external navigation")
                    ey = page.evaluate("scrollY")
                    if "scroll" in s:
                        dest = s["scroll"]
                        metrics = page.evaluate(rec.METRICS)
                        if isinstance(dest, str) and dest.endswith("%"):
                            ey = metrics["max"] * float(dest[:-1]) / 100
                        elif isinstance(dest, str):
                            r = box(page, dest)
                            ey = sy + r[1] + r[3] / 2 - H / 2
                        else:
                            ey = float(dest)
                        ey = max(0, min(metrics["max"], ey))
                    if glide:
                        event["toY"] = ey
                        if abs(ey - sy) < 2:
                            raise RuntimeError("Scroll did not move, check the target")
                scroll = None
                if glide and hit <= f <= hit + glide:
                    r = (f - hit) / glide
                    scroll = sy + (ey - sy) * (
                        0.87 * rec.smooth(r) + 0.13 * (1 - math.cos(math.pi * r)) / 2
                    )
                tick(
                    page,
                    clock,
                    1000 * (f - prev if prev is not None else 1) / FPS,
                    scroll,
                )
                prev = f
                if f == n1 - 1:
                    event["endY"] = page.evaluate("scrollY")
                    if glide and abs(event["endY"] - ey) > 4:
                        raise RuntimeError("Scroll destination changed")
                    if "expect" in s:
                        es, needle = s["expect"]
                        el = page.locator(es)
                        if (
                            not el.is_visible()
                            or needle.casefold() not in el.inner_text().casefold()
                        ):
                            raise RuntimeError(
                                f"Expected {needle} in {es} after {sel}. Inspect the page state."
                            )
                        event["verified"] = s["expect"]
                    if s.get("mark"):
                        event["mark"] = box(page, s["mark"])
                for attempt in range(3):
                    try:
                        raw = base64.b64decode(
                            cdp.send(
                                "Page.captureScreenshot",
                                {
                                    "format": "jpeg",
                                    "quality": 98,
                                    "optimizeForSpeed": True,
                                },
                            )["data"]
                        )
                        break
                    except Exception:
                        if attempt == 2:
                            raise
                        page.wait_for_timeout(200)
                key = hashlib.sha256(raw).digest()
                if key != last or f == n0:
                    (folder / f"{f}.jpg").write_bytes(raw)
                    frames.append(f)
                    last = key
            events.append(event)
            print(
                f"  frame {n1}, {len(frames)} distinct samples, {time.monotonic() - start:.1f}s",
                flush=True,
            )
        take = {
            "events": events,
            "frames": frames,
            "errors": sorted(set(errors)),
            "browser": browser.version,
            "preview": preview,
            "planHash": hashlib.sha256((out / "plan.json").read_bytes()).hexdigest(),
        }
        put(out / (prefix + ".json"), take)
        browser.close()
        if errors:
            print("Review page errors:", take["errors"][:6])
        return take


if __name__ == "__main__":
    out = Path(sys.argv[1]).resolve()
    capture(out, get(out / "timing.json"), "--preview" in sys.argv)
