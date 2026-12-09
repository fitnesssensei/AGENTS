import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib

with lib.sync_playwright() as pw:
    b = lib.launch(pw)
    ctx, page = lib.fresh_page(b, 812, 375, dsf=2, is_mobile=True, has_touch=True)
    res = lib.open_and_skip(page)
    page.wait_for_timeout(500)

    data = page.evaluate(lib.BANNER_JS)
    p1 = lib.shot(page, "l1-01-812x375-landscape-banner.png")

    # чем именно задан font-size: собираем все совпавшие правила
    css = page.evaluate(r"""() => {
      const out = [];
      const walk = (rules, media) => { for (const r of rules) {
        if (r.cssRules && r.selectorText === undefined) { walk(r.cssRules, (media ? media + ' && ' : '') + r.conditionText); continue; }
        if (!r.selectorText) continue;
        if (/\.cookies(__text|__title)?\b/.test(r.selectorText)) {
          out.push({ sheet: r.parentStyleSheet ? (r.parentStyleSheet.ownerNode.getAttribute('data-inlined') || 'other') : '?',
                     media: media || '(none)', selector: r.selectorText, css: r.style.cssText });
        }
      } };
      for (const s of document.styleSheets) { try { walk(s.cssRules, null); } catch (e) {} }
      const sheets = Array.from(document.styleSheets).map(s => s.ownerNode.getAttribute('data-inlined'));
      return { rules: out, sheets,
               computedFont: getComputedStyle(document.querySelector('.cookies__text')).fontSize,
               computedPadding: getComputedStyle(document.querySelector('[data-cookies]')).padding };
    }""")

    # прокрутка в самый низ: плашка не должна съедать полэкрана
    at_bottom = lib.scroll_bottom(page)
    p2 = lib.shot(page, "l1-02-812x375-landscape-scrolled-bottom.png")
    bottom = page.evaluate(r"""() => {
      const r = el => { if (!el) return null; const x = el.getBoundingClientRect();
        return { top:+x.top.toFixed(1), bottom:+x.bottom.toFixed(1), height:+x.height.toFixed(1) }; };
      return { scrollY: Math.round(window.scrollY), max: Math.round(document.documentElement.scrollHeight - window.innerHeight),
               footer: r(document.querySelector('footer#contacts')), banner: r(document.querySelector('[data-cookies]')),
               tabbar: r(document.querySelector('.tabbar')), vh: window.innerHeight,
               docScrollWidth: document.documentElement.scrollWidth, docClientWidth: document.documentElement.clientWidth,
               bodyScrollWidth: document.body.scrollWidth, innerWidth: window.innerWidth };
    }""")

    # кнопки кликабельны: реальные клики
    click_ok = {}
    try:
        page.locator("[data-cookies-more]").click(timeout=4000)
        page.wait_for_timeout(600)
        click_ok["more"] = page.evaluate("""() => {
            const dlg = Array.from(document.querySelectorAll('[role="dialog"], dialog, .modal'))
              .filter(e => e.getBoundingClientRect().width > 0 && getComputedStyle(e).visibility !== 'hidden');
            return { opened: dlg.length, ids: dlg.map(d => d.className) }; }""")
        lib.shot(page, "l1-03-812x375-more-clicked.png")
        page.keyboard.press("Escape")
        page.wait_for_timeout(500)
    except Exception as e:
        click_ok["more"] = "FAILED: " + str(e).split("\n")[0]

    # портретная высота для сравнения (чистый контекст)
    ctx2, page2 = lib.fresh_page(b, 390, 844, dsf=2, is_mobile=True, has_touch=True)
    lib.open_and_skip(page2)
    page2.wait_for_timeout(400)
    portrait = page2.evaluate(lib.BANNER_JS)
    lib.shot(page2, "l1-04-390x844-portrait-for-comparison.png")
    ctx2.close()

    lib.log({"check": "l1-landscape-compact", "hints": res, "landscape": data,
             "cssRules": css, "atBottom": bottom, "clickTest": click_ok,
             "portraitReference": {"bannerHeight": portrait["bannerRect"]["height"],
                                   "fontSize": portrait["textFontSize"], "padding": portrait["bannerPadding"],
                                   "sharePct": portrait["bannerSharePct"]},
             "pageErrors": page.errors}, "l1-observations.json")
    ctx.close()
    b.close()
