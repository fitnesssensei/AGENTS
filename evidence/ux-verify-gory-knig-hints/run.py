import json, os
from playwright.sync_api import sync_playwright

BASE = "http://192.168.1.241:8000"
OUT = os.path.dirname(os.path.abspath(__file__))
res = {}

def snap(page, name):
    p = os.path.join(OUT, name)
    page.screenshot(path=p, full_page=False)
    return p

with sync_playwright() as pw:
    b = pw.chromium.launch(headless=True)

    # ---------- check 1 + 2: mobile, flag preset ----------
    ctx = b.new_context(viewport={"width": 390, "height": 844})
    page = ctx.new_page()
    page.goto(BASE + "/index.html", wait_until="load")
    page.evaluate("localStorage.setItem('gory-knig:hints:v1','1')")
    flag = page.evaluate("localStorage.getItem('gory-knig:hints:v1')")

    page.goto(BASE + "/mobile.html?hints=1", wait_until="load")
    page.wait_for_timeout(1200)
    info = page.evaluate("""() => {
      const n = document.querySelector('.hints');
      const bub = document.querySelector('.hints__bubble');
      const spot = document.querySelector('.hints__spot');
      const r = bub ? bub.getBoundingClientRect() : null;
      return {
        exists: !!n,
        cls: n ? n.className : null,
        open: n ? n.classList.contains('is-open') : false,
        ariaHidden: n ? n.getAttribute('aria-hidden') : null,
        display: n ? getComputedStyle(n).display : null,
        title: (document.querySelector('[data-hints-title]')||{}).textContent,
        counter: (document.querySelector('[data-hints-counter]')||{}).textContent,
        text: (document.querySelector('[data-hints-text]')||{}).textContent,
        buttons: Array.from(document.querySelectorAll('.hints__actions button')).map(x=>x.textContent.trim()),
        bubbleVisible: r ? (r.width>0 && r.height>0) : false,
        bubbleBox: r ? {x:Math.round(r.x),y:Math.round(r.y),w:Math.round(r.width),h:Math.round(r.height)} : null,
        spotVisible: spot ? getComputedStyle(spot).display !== 'none' : false,
        flag: localStorage.getItem('gory-knig:hints:v1'),
        url: location.href
      };
    }""")
    s1 = snap(page, "01-mobile-force-hints-390x844.png")

    page.goto(BASE + "/mobile.html", wait_until="load")
    page.wait_for_timeout(1200)
    info2 = page.evaluate("""() => {
      const n = document.querySelector('.hints');
      return { exists: !!n, cls: n ? n.className : null,
               open: n ? n.classList.contains('is-open') : false,
               display: n ? getComputedStyle(n).display : null,
               flag: localStorage.getItem('gory-knig:hints:v1'), url: location.href };
    }""")
    s2 = snap(page, "02-mobile-no-param-390x844.png")
    ctx.close()

    # ---------- check 3: clean index ----------
    ctx = b.new_context(viewport={"width": 390, "height": 844})
    page = ctx.new_page()
    page.goto(BASE + "/index.html", wait_until="load")
    page.wait_for_timeout(800)
    info3 = page.evaluate("""() => ({
      hintsInDom: !!document.querySelector('[data-hints]'),
      hintsClass: document.querySelectorAll('[data-hints]').length,
      flag: localStorage.getItem('gory-knig:hints:v1'),
      mobileLinks: Array.from(document.querySelectorAll('a[href]')).map(a=>a.getAttribute('href')).filter(h=>/mobile\\.html/.test(h)),
      desktopLinks: Array.from(document.querySelectorAll('a[href]')).map(a=>a.getAttribute('href')).filter(h=>/desktop\\.html/.test(h)),
      title: document.title, url: location.href
    })""")
    s3 = snap(page, "03-index-no-hints-390x844.png")

    # actually navigate to confirm links work
    nav = {}
    page.click("a[href='mobile.html']")
    page.wait_for_load_state("load")
    nav["afterClickMobile"] = page.url
    nav["mobileHintsOpen"] = page.evaluate("!!document.querySelector('.hints.is-open')")
    page.go_back(wait_until="load")
    page.wait_for_timeout(400)
    page.click("a[href='desktop.html']")
    page.wait_for_load_state("load")
    nav["afterClickDesktop"] = page.url
    ctx.close()

    # ---------- check 4: desktop forced ----------
    ctx = b.new_context(viewport={"width": 1280, "height": 800})
    page = ctx.new_page()
    page.goto(BASE + "/index.html", wait_until="load")
    page.evaluate("localStorage.setItem('gory-knig:hints:v1','1')")
    page.goto(BASE + "/desktop.html?hints=1", wait_until="load")
    page.wait_for_timeout(1500)
    info4 = page.evaluate("""() => {
      const n = document.querySelector('.hints');
      const bub = document.querySelector('.hints__bubble');
      const r = bub ? bub.getBoundingClientRect() : null;
      return { exists: !!n, cls: n ? n.className : null,
        open: n ? n.classList.contains('is-open') : false,
        display: n ? getComputedStyle(n).display : null,
        title: (document.querySelector('[data-hints-title]')||{}).textContent,
        counter: (document.querySelector('[data-hints-counter]')||{}).textContent,
        text: (document.querySelector('[data-hints-text]')||{}).textContent,
        buttons: Array.from(document.querySelectorAll('.hints__actions button')).map(x=>x.textContent.trim()),
        bubbleVisible: r ? (r.width>0 && r.height>0) : false,
        bubbleBox: r ? {x:Math.round(r.x),y:Math.round(r.y),w:Math.round(r.width),h:Math.round(r.height)} : null,
        flag: localStorage.getItem('gory-knig:hints:v1'), url: location.href };
    }""")
    s4 = snap(page, "04-desktop-force-hints-1280x800.png")
    ctx.close()
    b.close()

print(json.dumps({"c1":info,"c2":info2,"c3":info3,"nav":nav,"c4":info4,
                  "shots":{"c1":s1,"c2":s2,"c3":s3,"c4":s4},
                  "flagPreset": flag}, ensure_ascii=False, indent=2))
