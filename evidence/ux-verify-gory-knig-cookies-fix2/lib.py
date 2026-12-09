import json, os, sys
from playwright.sync_api import sync_playwright

BASE = "http://192.168.1.241:8000"
MOBILE = BASE + "/mobile.html"
OUT = os.path.dirname(os.path.abspath(__file__))

BANNER_JS = r"""
() => {
  const r = el => { if (!el) return null; const x = el.getBoundingClientRect();
    return { top:+x.top.toFixed(1), bottom:+x.bottom.toFixed(1), left:+x.left.toFixed(1),
             right:+x.right.toFixed(1), width:+x.width.toFixed(1), height:+x.height.toFixed(1) }; };
  const b = document.querySelector('[data-cookies]');
  const txt = b.querySelector('.cookies__text');
  const title = b.querySelector('.cookies__title');
  const acc = b.querySelector('[data-cookies-accept]');
  const more = b.querySelector('[data-cookies-more]');
  const cs = getComputedStyle(b), ts = getComputedStyle(txt);
  const doc = document.documentElement;
  const br = r(b), ar = r(acc), mr = r(more);
  const hit = rect => { const el = document.elementFromPoint(rect.left + rect.width/2, rect.top + rect.height/2);
    return el ? { tag: el.tagName, cls: String(el.className), inAccept: !!el.closest('[data-cookies-accept]'),
                  inMore: !!el.closest('[data-cookies-more]') } : null; };
  return {
    viewport: { w: window.innerWidth, h: window.innerHeight, dpr: window.devicePixelRatio },
    bannerRect: br,
    bannerPadding: cs.padding,
    bannerPaddingTop: cs.paddingTop, bannerPaddingBottom: cs.paddingBottom,
    bannerZ: cs.zIndex, bannerVisibility: cs.visibility, bannerClass: b.className,
    bannerSharePct: +(br.height / window.innerHeight * 100).toFixed(1),
    textFontSize: ts.fontSize, textLineHeight: ts.lineHeight,
    textRect: r(txt),
    titleFontSize: title ? getComputedStyle(title).fontSize : null,
    accept: { rect: ar, text: acc.textContent.trim(), pointerEvents: getComputedStyle(acc).pointerEvents },
    more: { rect: mr, text: more.textContent.trim() },
    acceptHit: hit(ar), moreHit: hit(mr),
    buttonsFullyVisible: ar.top >= 0 && ar.bottom <= window.innerHeight && mr.top >= 0 && mr.bottom <= window.innerHeight,
    scrollWidth: doc.scrollWidth, clientWidth: doc.clientWidth,
    horizontalOverflow: doc.scrollWidth - doc.clientWidth,
    bodyScrollWidth: document.body.scrollWidth,
    bodyPaddingBottom: getComputedStyle(document.body).paddingBottom,
    bodyClass: document.body.className,
    cookiesVar: b.style.getPropertyValue('--cookies-h') || getComputedStyle(document.body).getPropertyValue('--cookies-h'),
    mqMaxHeight480: window.matchMedia('(max-height: 480px)').matches,
    mqLandscape: window.matchMedia('(orientation: landscape)').matches,
    tabbar: r(document.querySelector('.tabbar')),
    innerHeight: window.innerHeight,
  };
}
"""


def launch(pw):
    return pw.chromium.launch(headless=True)


def fresh_page(browser, width, height, dsf=2, is_mobile=True, has_touch=True):
    ctx = browser.new_context(viewport={"width": width, "height": height},
                              device_scale_factor=dsf, is_mobile=is_mobile, has_touch=has_touch,
                              locale="ru-RU")
    page = ctx.new_page()
    page.errors = []
    page.on("pageerror", lambda e: page.errors.append("pageerror: " + str(e)))
    page.on("console", lambda m: page.errors.append("console." + m.type + ": " + m.text) if m.type == "error" else None)
    return ctx, page


def open_and_skip(page, url=MOBILE):
    page.goto(url, wait_until="load")
    page.wait_for_timeout(900)
    before = page.evaluate("""() => {
        const h = document.querySelector('[data-hints-modal]') || document.querySelector('[data-hints]');
        const b = document.querySelector('[data-cookies]');
        return {
          hintsFound: !!h,
          hintsBox: h ? (() => { const r = h.getBoundingClientRect(); return { w: Math.round(r.width),
              h: Math.round(r.height), vis: getComputedStyle(h).visibility,
              disp: getComputedStyle(h).display }; })() : null,
          skipExists: !!document.querySelector('[data-hints-skip]'),
          skipText: document.querySelector('[data-hints-skip]') ? document.querySelector('[data-hints-skip]').textContent.trim() : null,
          bannerVis: b ? getComputedStyle(b).visibility : null,
          ls: Object.keys(localStorage),
        }; }""")
    shot(page, "00-before-skip-hints.png")
    try:
        page.locator("[data-hints-skip]").click(timeout=5000)
        page.wait_for_timeout(700)
        skipped = "clicked [data-hints-skip]"
    except Exception as e:
        skipped = "FAILED: " + str(e).split("\n")[0]
    after = page.evaluate("""() => {
        const h = document.querySelector('[data-hints-modal]') || document.querySelector('[data-hints]');
        const b = document.querySelector('[data-cookies]');
        return {
          hintsAfter: h ? (() => { const r = h.getBoundingClientRect(); return { w: Math.round(r.width),
              h: Math.round(r.height), vis: getComputedStyle(h).visibility,
              disp: getComputedStyle(h).display, cls: h.className,
              ariaHidden: h.getAttribute('aria-hidden') }; })() : null,
          bannerAfter: b ? { vis: getComputedStyle(b).visibility, cls: b.className,
                             ariaHidden: b.getAttribute('aria-hidden') } : null,
          ls: Object.keys(localStorage),
        }; }""")
    return {"before": before, "skipAction": skipped, "after": after}


def shot(page, name, full_page=False):
    p = os.path.join(OUT, name)
    page.screenshot(path=p, full_page=full_page)
    return p


def scroll_bottom(page, tries=8):
    st = None
    for _ in range(tries):
        page.evaluate("() => window.scrollTo(0, document.documentElement.scrollHeight)")
        page.wait_for_timeout(350)
        st = page.evaluate("""() => ({ y: Math.round(window.scrollY),
            max: Math.round(document.documentElement.scrollHeight - window.innerHeight) })""")
        if st["y"] >= st["max"] - 1:
            return st
    return st


def log(obj, name):
    p = os.path.join(OUT, name)
    with open(p, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)
    print(json.dumps(obj, ensure_ascii=False, indent=2))
    return p
