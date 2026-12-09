import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib

with lib.sync_playwright() as pw:
    b = lib.launch(pw)
    ctx, page = lib.fresh_page(b, 812, 375, dsf=2, is_mobile=True, has_touch=True)
    res = lib.open_and_skip(page)
    page.wait_for_timeout(400)
    out = {"hints": res}
    try:
        page.locator("[data-cookies-accept]").click(timeout=4000)
        page.wait_for_timeout(900)
        out["afterAccept"] = page.evaluate("""() => {
            const ban = document.querySelector('[data-cookies]');
            return { bannerVis: getComputedStyle(ban).visibility, bannerClass: ban.className,
                     ariaHidden: ban.getAttribute('aria-hidden'),
                     bodyPaddingBottom: getComputedStyle(document.body).paddingBottom,
                     bodyClass: document.body.className, ls: Object.keys(localStorage),
                     horizontalOverflow: document.documentElement.scrollWidth - document.documentElement.clientWidth }; }""")
        lib.shot(page, "l1-05-812x375-after-accept-click.png")
    except Exception as e:
        out["afterAccept"] = {"error": "FAILED: " + str(e).split("\n")[0]}
    lib.log(out, "l1b-observations.json")
    ctx.close()
    b.close()
