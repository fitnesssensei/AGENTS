import json, os
from playwright.sync_api import sync_playwright

BASE = "http://192.168.1.241:8000"

def rect(page, sel):
    return page.evaluate("""(sel) => {
      const el = document.querySelector(sel);
      if (!el) return null;
      const r = el.getBoundingClientRect();
      const cs = getComputedStyle(el);
      return {x:+r.x.toFixed(1), y:+r.y.toFixed(1), w:+r.width.toFixed(1), h:+r.height.toFixed(1),
              right:+r.right.toFixed(1), bottom:+r.bottom.toFixed(1),
              display: cs.display, visibility: cs.visibility, opacity: cs.opacity};
    }""", sel)

with sync_playwright() as pw:
    b = pw.chromium.launch(headless=True)
    ctx = b.new_context(viewport={"width":390,"height":844}, is_mobile=True,
                        device_scale_factor=2, has_touch=True)
    page = ctx.new_page()
    page.goto(BASE + "/mobile.html?hints=1", wait_until="load")
    page.wait_for_timeout(1500)

    out = page.evaluate("""() => ({
      url: location.href,
      vw: window.innerWidth, vh: window.innerHeight,
      dpr: window.devicePixelRatio,
      hintsClass: (document.querySelector('.hints')||{}).className,
      ariaHidden: (document.querySelector('.hints')||{}).getAttribute && document.querySelector('.hints').getAttribute('aria-hidden'),
      counter: (document.querySelector('[data-hints-counter]')||{}).textContent,
      title: (document.querySelector('[data-hints-title]')||{}).textContent,
      text: (document.querySelector('[data-hints-text]')||{}).textContent,
      dots: document.querySelectorAll('.hints__dot').length,
      dotActive: Array.from(document.querySelectorAll('.hints__dot')).findIndex(d=>d.classList.contains('is-active')),
      buttons: Array.from(document.querySelectorAll('.hints__actions button')).map(x=>({t:x.textContent.trim(), vis:!!(x.offsetWidth||x.offsetHeight)})),
      hasMenuPanel: !!document.querySelector('[data-panel="menu"]'),
      burgerCount: document.querySelectorAll('[data-open-panel="menu"]').length,
      hasSearch: !!document.querySelector('[data-search]'),
      hasFilterBtn: !!document.querySelector('[data-filter-button]'),
      cards: document.querySelectorAll('.book-card').length,
      hasTabbar: !!document.querySelector('.tabbar'),
      scrollW: document.documentElement.scrollWidth,
      innerW: window.innerWidth
    })""")
    out["burger"] = rect(page, '[data-open-panel="menu"]')
    out["spot"] = rect(page, '[data-hints-spot]')
    out["bubble"] = rect(page, '[data-hints-bubble]')
    out["arrow"] = rect(page, '[data-hints-arrow]')
    out["arrowClass"] = page.evaluate("(document.querySelector('[data-hints-arrow]')||{}).className")
    print(json.dumps(out, ensure_ascii=False, indent=2))
    ctx.close(); b.close()
