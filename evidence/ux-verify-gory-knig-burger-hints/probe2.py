import json, os
from playwright.sync_api import sync_playwright
BASE = "http://192.168.1.241:8000"

with sync_playwright() as pw:
    b = pw.chromium.launch(headless=True)
    ctx = b.new_context(viewport={"width":390,"height":844}, is_mobile=True,
                        device_scale_factor=2, has_touch=True)
    page = ctx.new_page()
    page.goto(BASE + "/mobile.html?hints=1", wait_until="load")
    page.wait_for_timeout(1400)
    out = {}
    # 1) tap directly on burger while hint is open
    page.touchscreen.tap(351, 29)
    page.wait_for_timeout(600)
    out["afterTapBurger"] = page.evaluate("""() => ({
      hintsOpen: !!document.querySelector('.hints.is-open'),
      menuOpen: !!document.querySelector('[data-panel="menu"].is-open, [data-panel="menu"][aria-hidden="false"]'),
      menuAria: (document.querySelector('[data-panel="menu"]')||{}).getAttribute && document.querySelector('[data-panel="menu"]').getAttribute('aria-hidden'),
      overlayTag: (document.elementFromPoint(351,29)||{}).className,
      flag: localStorage.getItem('gory-knig:hints:v1')
    })""")
    # 2) tap in dimmed area outside bubble (should close per design)
    page.touchscreen.tap(20, 700)
    page.wait_for_timeout(600)
    out["afterTapOutside"] = page.evaluate("""() => ({hintsOpen: !!document.querySelector('.hints.is-open'),
      flag: localStorage.getItem('gory-knig:hints:v1')})""")
    # 3) after hints closed, burger works
    page.touchscreen.tap(351, 29)
    page.wait_for_timeout(700)
    out["afterBurgerTapWhenClosed"] = page.evaluate("""() => ({
      menuAria: (document.querySelector('[data-panel="menu"]')||{}).getAttribute && document.querySelector('[data-panel="menu"]').getAttribute('aria-hidden'),
      menuClass: (document.querySelector('[data-panel="menu"]')||{}).className,
      visible: (() => { const m=document.querySelector('[data-panel="menu"]'); if(!m) return null;
        const r=m.getBoundingClientRect(); return {x:Math.round(r.x),y:Math.round(r.y),w:Math.round(r.width),h:Math.round(r.height)};})()
    })""")
    page.screenshot(path=os.path.join(os.path.dirname(os.path.abspath(__file__)), "extra-burger-tap-after-hints.png"))
    ctx.close(); b.close()
print(json.dumps(out, ensure_ascii=False, indent=2))
