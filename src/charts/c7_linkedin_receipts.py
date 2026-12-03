"""Portrait 1080 x 1350 LinkedIn image: two exit receipts, Canning Vale and Hobart, drawn as HTML and screenshotted."""
import sys
import json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np
from playwright.sync_api import sync_playwright
from config import CHARTS, ROOT
from style import SIGNATURE

D = json.loads((ROOT / "tool" / "postcodes.json").read_text())
T, P = D["travel"], D["params"]
FONTS = (ROOT / "fonts").as_uri()


def trip(sl):
    """Road km and minutes one way for a straight-line distance, as in the tool."""
    ratio, speed = np.interp(sl, T["sl"], T["ratio"]), np.interp(sl, T["sl"], T["speed"])
    return sl * ratio, sl * ratio / speed * 60


def extra(sl_to, sl_base):
    """Extra weekly running cost and time cost compared with the nearest Coles or Woolworths."""
    (ka, ma), (kb, mb) = trip(sl_to), trip(sl_base)
    km, mins = max(ka - kb, 0), max(ma - mb, 0)
    return km, mins, km * 2 * P["cost_per_km"], mins * 2 / 60 * P["value_of_time"]


def money(v, sign=True):
    """Receipt-style dollars with a sign."""
    return (("+" if v >= 0 else "−") if sign else "") + f"${abs(v):,.2f}"


def line(k, v, cls=""):
    """One receipt line with dotted leaders."""
    return f'<div class="ln {cls}"><span>{k}</span><i></i><b>{v}</b></div>'


def receipt(pc, name, tilt):
    """HTML for one receipt at the base assumptions."""
    d_duo, d_aldi, d_ind = D["postcodes"][pc]["d"]
    S, share = P["weekly_spend"], P["aldi_share"]
    till = share * S * P["aldi_discount"]
    km_i, min_i, run_i, time_i = extra(d_ind, d_duo)
    ind = -S * P["iga_premium"] - run_i - time_i
    rows = [line("Weekly shop", money(S, False)), line("Moved to Aldi", f"{share:.0%}"), '<div class="sec">ALDI</div>']
    if d_aldi > 100:
        rows += [line("Nearest store", "over 100 km", "sub"), line("Aldi net", "not reachable", "strong")]
        aldi = -np.inf
    else:
        km_a, min_a, run_a, time_a = extra(d_aldi, d_duo)
        aldi = till - run_a - time_a
        rows += [line("Till saving, 15% off", f'<em class="pos">{money(till)}</em>', "sub"),
                 line(f"Extra drive {min_a:.0f} min", f'<em class="neg">{money(-run_a - time_a)}</em>', "sub"),
                 line("Aldi net", f'<em class="pos">{money(aldi)}</em>', "strong")]
    rows += ['<div class="sec">IGA OR INDEPENDENT</div>',
             line("25% dearer, whole shop", f'<em class="neg">{money(-S * P["iga_premium"])}</em>', "sub"),
             line(f"Extra drive {min_i:.0f} min", f'<em class="neg">{money(-run_i - time_i)}</em>', "sub"),
             line("Independent net", f'<em class="neg">{money(ind)}</em>', "strong")]
    best = max(aldi, ind)
    head = "YOU SAVE" if best > 0 else "LEAVING COSTS YOU"
    cls = "pos" if best > 0 else "neg"
    return (f'<article class="r" style="transform: rotate({tilt}deg)"><h3>Exit Receipt</h3>'
            f'<p class="meta">POSTCODE {pc} · {name}</p><hr>{"".join(rows)}<hr class="dbl">'
            f'<div class="tot"><p>{head}</p><strong class="{cls}">${abs(best):.2f}<small>/wk</small></strong></div>'
            f'<hr class="dbl"><div class="bar"></div></article>')


HTML = f"""<!doctype html><meta charset="utf-8"><style>
@font-face {{ font-family: Archivo; src: url({FONTS}/Archivo-ExtraBold.ttf); font-weight: 800; }}
@font-face {{ font-family: Plex; src: url({FONTS}/IBMPlexSans-Regular.ttf); font-weight: 400; }}
@font-face {{ font-family: Plex; src: url({FONTS}/IBMPlexSans-SemiBold.ttf); font-weight: 600; }}
@font-face {{ font-family: Mono; src: url({FONTS}/IBMPlexMono-Regular.ttf); font-weight: 400; }}
@font-face {{ font-family: Mono; src: url({FONTS}/IBMPlexMono-SemiBold.ttf); font-weight: 600; }}
* {{ box-sizing: border-box; margin: 0; }}
body {{ width: 1080px; height: 1350px; background: #e9ecef; color: #111418; font-family: Plex; padding: 70px 64px 48px; display: flex; flex-direction: column; }}
.kick {{ font-weight: 600; font-size: 21px; letter-spacing: .08em; color: #1d4ea0; }}
h1 {{ font-family: Archivo; font-weight: 800; font-size: 60px; line-height: 1.04; letter-spacing: -.015em; margin: 14px 0 0; }}
.sub1 {{ font-size: 24px; color: #4a5058; margin-top: 18px; line-height: 1.4; }}
.pair {{ display: flex; gap: 36px; margin-top: 38px; align-items: flex-start; justify-content: center; }}
.r {{ width: 460px; background: #fff; font-family: Mono; font-size: 18px; line-height: 1.6; padding: 30px 28px 44px;
  -webkit-mask: conic-gradient(from -45deg at bottom, #0000, #000 1deg 89deg, #0000 90deg) 50% / 22px 100%;
  filter: drop-shadow(0 2px 0 #cfd4da); }}
.r h3 {{ font-family: Archivo; font-size: 30px; text-align: center; }}
.meta {{ text-align: center; font-size: 15px; color: #4a5058; letter-spacing: .04em; margin-top: 2px; }}
hr {{ border: 0; border-top: 2px dashed #8a929d; margin: 14px 0; }}
hr.dbl {{ border-top: 4px double #111418; }}
.ln {{ display: flex; gap: 8px; align-items: baseline; }}
.ln i {{ flex: 1; border-bottom: 2px dotted #9aa1aa; transform: translateY(-5px); min-width: 10px; }}
.ln b {{ font-weight: 400; }}
.ln.sub {{ padding-left: 2ch; font-size: 16.5px; color: #4a5058; }}
.ln.strong, .ln.strong b {{ font-weight: 600; }}
.sec {{ font-weight: 600; letter-spacing: .04em; margin-top: 12px; }}
em {{ font-style: normal; }} .pos {{ color: #1d4ea0; }} .neg {{ color: #b0124a; }}
.tot {{ text-align: center; }}
.tot p {{ font-weight: 600; letter-spacing: .08em; font-size: 15px; }}
.tot strong {{ font-family: Archivo; font-size: 58px; line-height: 1.1; display: block; }}
.tot small {{ font-size: 24px; }}
.bar {{ height: 40px; width: 70%; margin: 18px auto 0; background: repeating-linear-gradient(90deg, #111418 0 2px, #0000 2px 4px, #111418 4px 5px, #0000 5px 8px, #111418 8px 11px, #0000 11px 12px); }}
.cta {{ margin: 34px 0 28px; text-align: center; font-size: 25px; line-height: 1.4; }}
.cta b {{ font-weight: 600; }}
.foot {{ margin-top: auto; display: flex; justify-content: space-between; align-items: flex-end; font-size: 16px; color: #6f7680; line-height: 1.45; }}
.foot b {{ color: #111418; font-weight: 600; white-space: nowrap; }}
</style>
<p class="kick">EXIT, VOICE AND LOYALTY CARDS</p>
<h1>Australians don't trust Coles and Woolworths. So why don't we leave?</h1>
<p class="sub1">I mapped every supermarket in Australia and all 25 million of us to work out what leaving would actually cost. Here are two postcodes, for a typical household's $200 weekly shop.</p>
<div class="pair">{receipt("6155", "CANNING VALE WA", -1.2)}{receipt("7000", "HOBART TAS", 1.2)}</div>
<p class="cta">For {D["national"]["captive_people"] / 1e6:.1f} million Australians, leaving Coles and Woolworths costs more than staying.<br><b>Check your postcode: link in the comments.</b></p>
<div class="foot"><p>70% of the shop at Aldi (15% cheaper) or all of it at an independent (25% dearer).<br>Driving at $0.30/km plus $15/hour. Stores: OpenStreetMap. People: ABS Census 2021.<br>My own views, not my employer's.</p><b>{SIGNATURE}</b></div>
"""

page = CHARTS / "linkedin_receipts.html"
page.write_text(HTML)
with sync_playwright() as p:
    browser = p.chromium.launch()
    tab = browser.new_page(viewport={"width": 1080, "height": 1350}, device_scale_factor=2)
    tab.goto(page.as_uri())
    tab.wait_for_timeout(500)
    tab.screenshot(path=str(CHARTS / "linkedin_receipts.png"))
    browser.close()
page.unlink()
