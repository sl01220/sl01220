#!/usr/bin/env python3
"""Builds the profile's generated parts.

- media/banner-dark.svg / banner-light.svg: the full-width [ OK ] boot-log ticker, drawn
  with the Terminus 8x16 bitmap font as pixel rectangles (no font file is embedded).
- The live app table in README.md, between <!-- apps:start --> and <!-- apps:end -->.

Data: the CardputerZero store registry (live apps) and open store PRs by the author.
Runs daily from .github/workflows/update.yml; also fine to run by hand.
"""
import gzip, json, os, re, struct, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
AUTHOR = "sl01220"
OLD_AUTHORS = {"sl01220", "zedward856-spec"}   # store metadata from before the rename
REGISTRY = "https://cardputer.cc/generated/registry.json"
PRS = ("https://api.github.com/search/issues?per_page=50&q="
       "repo:CardputerZero/packages+is:pr+is:open+author:" + AUTHOR)

GREEN, AMBER = "#3FB950", "#FFB020"


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "profile-builder"})
    tok = os.environ.get("GITHUB_TOKEN")
    if tok and "api.github.com" in url:
        req.add_header("Authorization", "Bearer " + tok)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


# ---------- Terminus PSF1 bitmap font ----------
def load_psf(path):
    d = gzip.open(path).read()
    assert d[0:2] == b"\x36\x04", "PSF1 expected"
    mode, h = d[2], d[3]
    n = 512 if mode & 1 else 256
    glyphs = [d[4 + i * h: 4 + (i + 1) * h] for i in range(n)]
    cmap = {}
    if mode & 2:
        p, g = 4 + n * h, 0
        while g < n and p + 1 < len(d):
            (u,) = struct.unpack_from("<H", d, p); p += 2
            if u == 0xFFFF:
                g += 1
            elif u != 0xFFFE:
                cmap.setdefault(chr(u), g)
    else:
        cmap = {chr(i): i for i in range(n)}
    return glyphs, cmap, h


GLYPHS, CMAP, GH = load_psf(ROOT / "scripts/fonts/Uni2-TerminusBold16.psf.gz")
GW = 8


def text_path(s, x0, y0, scale=1):
    """SVG path data for string s with the top-left at (x0, y0); runs of lit pixels merged."""
    out = []
    for ci, ch in enumerate(s):
        g = GLYPHS[CMAP.get(ch, CMAP.get("?"))]
        for row in range(GH):
            bits, col = g[row], 0
            while col < GW:
                if bits & (0x80 >> col):
                    start = col
                    while col < GW and bits & (0x80 >> col):
                        col += 1
                    x = x0 + (ci * GW + start) * scale
                    out.append(f"M{x} {y0 + row * scale}h{(col - start) * scale}v{scale}h-{(col - start) * scale}z")
                else:
                    col += 1
    return "".join(out)


# ---------- data ----------
def gather():
    reg = get(REGISTRY)
    apps = reg if isinstance(reg, list) else reg.get("apps", reg.get("packages", []))
    mine = [a for a in apps if ((a.get("author") or {}).get("github") or "").lower() in OLD_AUTHORS]
    mine.sort(key=lambda a: a.get("published_at", ""))
    try:
        prs = get(PRS).get("items", [])
    except Exception:
        prs = []
    review = []
    for p in prs:
        m = re.match(r"publish:\s*(\S+)\s+(\S+)", p.get("title", ""))
        if m:
            review.append((m.group(1), m.group(2)))
    return mine, review, len(apps)


# ---------- banner: a Linux boot log that prints downward ----------
def banner(mine, review, total, theme):
    fg, bg = ("#FFFFFF", "#000000") if theme == "dark" else ("#000000", "#FFFFFF")
    L = [("OK", "Started Optic kernel for sl01220."),
         ("OK", "Reached target Linux desktops: Optic DE."),
         ("OK", f"Mounted CardputerZero app store ({total} apps).")]
    for a in mine:
        L.append(("OK", f"Started {a['title']} {a.get('version', '')}."))
    for pkg, ver in review:
        L.append(("..", f"Waiting for {pretty(pkg)} {ver} review..."))
    L.append(("OK", f"Reached target Optic: {len(mine)} apps online."))
    L.append((None, "sl01220 login: "))

    S, LH, PADX, PADY, K = 2, 34, 40, 22, 3      # 2x Terminus, line height, padding, visible lines
    W, H = 1600, PADY * 2 + LH * K
    dt, hold = 0.45, 3.5
    T = dt * len(L) + hold
    pct = lambda t: f"{100 * t / T:.3f}%"
    col = {"OK": GREEN, "..": AMBER}
    lines, css = [], []
    for i, (tag, msg) in enumerate(L):
        y = PADY + i * LH + (LH - GH * S) // 2
        parts = []
        if tag:
            parts.append(f'<path fill="{fg}" d="{text_path("[", PADX, y, S)}"/>')
            parts.append(f'<path fill="{col[tag]}" d="{text_path(tag.center(4), PADX + GW * S, y, S)}"/>')
            parts.append(f'<path fill="{fg}" d="{text_path("] " + msg, PADX + 5 * GW * S, y, S)}"/>')
        else:
            parts.append(f'<path fill="{fg}" d="{text_path(msg, PADX, y, S)}"/>')
            cx = PADX + len(msg) * GW * S
            parts.append(f'<rect class="cur" x="{cx}" y="{y + 26}" width="{GW * S}" height="4" fill="{fg}"/>')
        t = dt * i
        css.append(f".l{i}{{animation:a{i} {T}s step-end infinite}}"
                   f"@keyframes a{i}{{0%{{opacity:0}}{pct(t)}{{opacity:1}}100%{{opacity:1}}}}")
        lines.append(f'<g class="l{i}">{"".join(parts)}</g>')
    # the column scrolls up one line at a time once the screen is full
    kf = ["0%{transform:translateY(0)}"]
    for i in range(K, len(L)):
        kf.append(f"{pct(dt * i)}{{transform:translateY(-{(i - K + 1) * LH}px)}}")
    css.append(f".col{{animation:sc {T}s step-end infinite}}@keyframes sc{{{''.join(kf)}}}")
    css.append(".cur{animation:bl 1s step-end infinite}@keyframes bl{50%{opacity:0}}")
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" shape-rendering="crispEdges">'
            f'<style>{"".join(css)}</style><rect width="{W}" height="{H}" rx="28" fill="{bg}"/>'
            f'<clipPath id="c"><rect y="{PADY}" width="{W}" height="{LH * K}"/></clipPath>'
            f'<g clip-path="url(#c)"><g class="col">{"".join(lines)}</g></g></svg>\n')


# ---------- README app table ----------
PRETTY = {"pn532": "PN532"}


def pretty(pkg):
    return PRETTY.get(pkg, " ".join(w.capitalize() for w in pkg.split("-")))


def table(mine, review):
    rows = ["| App | Version | What it does |", "|---|---|---|"]
    for a in mine:
        name = a["title"]
        src = (a.get("source_repo") or "").replace("github.com/zedward856-spec/", "github.com/sl01220/")
        label = f"[{name}]({src})" if src else name
        rows.append(f"| {label} | {a.get('version', '')} | {a.get('summary', '').rstrip('.')} |")
    for pkg, ver in review:
        rows.append(f"| {pretty(pkg)} | {ver} | *in review* |")
    return "\n".join(rows)


def main():
    mine, review, total = gather()
    for theme in ("dark", "light"):
        (ROOT / f"media/banner-{theme}.svg").write_text(banner(mine, review, total, theme))
    p = ROOT / "README.md"
    s = p.read_text()
    s = re.sub(r"<!-- apps:start -->.*?<!-- apps:end -->",
               lambda m: "<!-- apps:start -->\n" + table(mine, review) + "\n<!-- apps:end -->", s, flags=re.S)
    p.write_text(s)
    print(f"{len(mine)} live, {len(review)} in review, store {total}")


if __name__ == "__main__":
    main()
