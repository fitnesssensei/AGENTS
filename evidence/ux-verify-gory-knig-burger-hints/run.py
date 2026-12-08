import json, os
from playwright.sync_api import sync_playwright

BASE = "http://192.168.1.241:8000"
OUT = os.path.dirname(os.path.abspath(__file__))
shots = {}
res = {}

JS_STATE = """() => {
  const q = (s) => document.querySelector(s);
  const R = (el) => { if (!el) return null; const r = el.getBoundingClientRect();
    return {x:+r.x.toFixed(1), y:+r.y.toFixed(1), w:+r.width.toFixed(1), h:+r.height.toFixed(1),
            right:+r.right.toFixed(1), bottom:+r.bottom.toFixed(1),
            cx:+(r.left+r.width/2).toFixed(1), cy:+(r.top+r.height/2).toFixed(1)}; };
  const hints = q('.hints');
  const dots = Array.from(document.querySelectorAll('.hints__dot'));
  const btns = Array.from(document.querySelectorAll('.hints__actions button'));
  const next = q('[data-hints-next]'), skip = q('[data-hints-skip]');
  const hit = (el) => { if (!el) return null; const r = el.getBoundingClientRect();
    const t = document.elementFromPoint(r.left + r.width/2, r.top + r.height/2);
    return { topClass: t ? (t.className || t.tagName) : null,
             isButton: !!(t && (t === el || el.contains(t) || (t.closest && t.closest('button') === el))) }; };
  return {
    url: location.href, vw: window.innerWidth, vh: window.innerHeight, dpr: window.devicePixelRatio,
    hintsOpen: hints ? hints.classList.contains('is-open') : false,
    ariaHidden: hints ? hints.getAttribute('aria-hidden') : null,
    counter: q('[data-hints-counter]') ? q('[data-hints-counter]').textContent.trim() : null,
    title: q('[data-hints-title]') ? q('[data-hints-title]').textContent.trim() : null,
    text: q('[data-hints-text]') ? q('[data-hints-text]').textContent.trim() : null,
    dotCount: dots.length,
    dotActiveIdx: dots.findIndex(d => d.classList.contains('is-active')),
    buttons: btns.map(b => b.textContent.trim()),
    nextHit: hit(next), skipHit: hit(skip),
    burger: R(q('[data-open-panel="menu"]')),
    burgerHit: hit(q('[data-open-panel="menu"]')),
    spot: R(q('[data-hints-spot]')),
    bubble: R(q('[data-hints-bubble]')),
    arrow: R(q('[data-hints-arrow]')),
    arrowClass: q('[data-hints-arrow]') ? q('[data-hints-arrow]').className : null,
    search: R(q('[data-search]')),
    filterBtn: R(q('[data-filter-button]')),
    firstCard: R(q('.book-card')),
    tabbar: R(q('.tabbar')),
    tools: R(q('.tools')),
    sideFilters: R(q('.catalog__side')),
    hasMenuPanel: !!q('[data-panel="menu"]'),
    scrollW: document.documentElement.scrollWidth,
    clientW: document.documentElement.clientWidth,
    bodyScrollW: document.body.scrollWidth
  };
}"""

def inter(a, b):
    if not a or not b: return 0
    w = min(a["right"], b["right"]) - max(a["x"], b["x"])
    h = min(a["bottom"], b["bottom"]) - max(a["y"], b["y"])
    return round(max(0, w) * max(0, h), 1)

def snap(page, name):
    p = os.path.join(OUT, name)
    page.screenshot(path=p)
    shots[name] = p
    return p

def clean_page(ctx, url):
    page = ctx.new_page()
    page.goto(url, wait_until="load")
    page.wait_for_timeout(1400)
    return page

def analyze(st, target_key):
    t = st.get(target_key)
    spot = st["spot"]; bub = st["bubble"]; arrow = st["arrow"]
    ac = st["arrowClass"] or ""
    out = {}
    if t and spot:
        out["spotPad"] = {
          "left": round(spot["x"] - t["x"], 1), "top": round(spot["y"] - t["y"], 1),
          "right": round(t["right"] - spot["right"], 1), "bottom": round(t["bottom"] - spot["bottom"], 1)}
        out["targetInsideSpot"] = (spot["x"] <= t["x"] and spot["y"] <= t["y"] and
                                   spot["right"] >= t["right"] and spot["bottom"] >= t["bottom"])
    out["bubbleOverTargetArea"] = inter(bub, t)
    out["bubbleOverTargetPctOfTarget"] = (round(100 * inter(bub, t) / (t["w"]*t["h"]), 1)
                                          if t and t["w"]*t["h"] else None)
    out["bubbleOverSpotArea"] = inter(bub, spot)
    out["bubbleInViewport"] = bool(bub and bub["x"] >= 0 and bub["y"] >= 0 and
                                   bub["right"] <= st["vw"] and bub["bottom"] <= st["vh"])
    out["bubbleBox"] = bub
    if t and bub and arrow:
        out["arrowOnBubbleEdge"] = (("is-top" in ac and abs(arrow["bottom"] - bub["y"]) < 16) or
                                    ("is-bottom" in ac and abs(arrow["y"] - bub["bottom"]) < 16))
        out["arrowCenterDxFromTargetCenter"] = round(arrow["cx"] - t["cx"], 1)
        out["arrowTipGapToTarget"] = round(min(abs(arrow["y"] - t["bottom"]), abs(arrow["bottom"] - t["y"])), 1)
        out["arrowPointsAtTarget"] = (abs(arrow["cx"] - t["cx"]) < 8 and
            (("is-top" in ac and arrow["y"] >= t["bottom"] - 4) or
             ("is-bottom" in ac and arrow["bottom"] <= t["y"] + 4)))
    return out
with sync_playwright() as pw:
    b = pw.chromium.launch(headless=True)

    # ============ CHECK 1: 390x844, first step = burger ============
    ctx = b.new_context(viewport={"width":390,"height":844}, is_mobile=True,
                        device_scale_factor=2, has_touch=True)
    page = clean_page(ctx, BASE + "/mobile.html?hints=1")
    s1 = snap(page, "c1-01-mobile-step1-burger-390x844.png")
    st1 = page.evaluate(JS_STATE)
    res["c1"] = {"state": st1, "geo": analyze(st1, "burger"), "shot": s1}
    ctx.close()

    # ============ CHECK 2: step order via «Дальше» ============
    ctx = b.new_context(viewport={"width":390,"height":844}, is_mobile=True,
                        device_scale_factor=2, has_touch=True)
    page = clean_page(ctx, BASE + "/mobile.html?hints=1")
    st0 = page.evaluate(JS_STATE)
    steps = [{"step": 1, "shot": snap(page, "c2-01-step1-burger-390x844.png"),
              "state": st0, "geo": analyze(st0, "burger")}]
    keys = {2: "search", 3: "filterBtn", 4: "firstCard", 5: "tabbar"}
    names = {2: "c2-02-step2-search-390x844.png", 3: "c2-03-step3-filters-390x844.png",
             4: "c2-04-step4-bookcard-390x844.png", 5: "c2-05-step5-tabbar-390x844.png"}
    click_err = None
    for n in range(2, 6):
        try:
            page.click("[data-hints-next]", timeout=5000)
        except Exception as e:
            click_err = "step%d: %s" % (n, str(e)[:200])
            break
        page.wait_for_timeout(900)
        st = page.evaluate(JS_STATE)
        steps.append({"step": n, "shot": snap(page, names[n]), "state": st,
                      "geo": analyze(st, keys[n])})
    closing = None
    try:
        page.click("[data-hints-next]", timeout=5000)
        page.wait_for_timeout(700)
        closing = page.evaluate("""() => ({open: !!document.querySelector('.hints.is-open'),
          ariaHidden: document.querySelector('.hints') ? document.querySelector('.hints').getAttribute('aria-hidden') : null,
          flag: localStorage.getItem('gory-knig:hints:v1')})""")
    except Exception as e:
        closing = {"error": str(e)[:200]}
    res["c2"] = {"steps": steps, "clickError": click_err, "afterFinalClick": closing}
    ctx.close()

    # ============ CHECK 3: narrow viewports ============
    res["c3"] = {}
    for w, h, tag in [(320, 568, "320x568"), (360, 640, "360x640")]:
        ctx = b.new_context(viewport={"width":w,"height":h}, is_mobile=True,
                            device_scale_factor=2, has_touch=True)
        page = clean_page(ctx, BASE + "/mobile.html?hints=1")
        p = snap(page, "c3-%s-step1-burger.png" % tag)
        st = page.evaluate(JS_STATE)
        geo = analyze(st, "burger")
        adv = None
        try:
            page.click("[data-hints-next]", timeout=5000)
            page.wait_for_timeout(800)
            adv = {"clicked": True,
                   "counter": page.evaluate("(document.querySelector('[data-hints-counter]')||{}).textContent.trim()"),
                   "shot": snap(page, "c3-%s-step2-after-next.png" % tag)}
        except Exception as e:
            adv = {"clicked": False, "error": str(e)[:200]}
        res["c3"][tag] = {"state": st, "geo": geo, "shot": p, "advance": adv,
                          "hScroll": st["scrollW"] > st["clientW"] or st["bodyScrollW"] > st["clientW"]}
        ctx.close()

    # ============ CHECK 4: desktop 1280x800 ============
    ctx = b.new_context(viewport={"width":1280,"height":800}, device_scale_factor=1)
    page = clean_page(ctx, BASE + "/desktop.html?hints=1")
    s4 = snap(page, "c4-01-desktop-step1-1280x800.png")
    st4 = page.evaluate(JS_STATE)
    geo4 = analyze(st4, "firstCard")
    res["c4"] = {"state": st4, "geo": geo4, "shot": s4}
    ctx.close()

    b.close()

res["shots"] = shots
print(json.dumps(res, ensure_ascii=False, indent=2))

