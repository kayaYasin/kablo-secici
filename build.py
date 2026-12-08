# -*- coding: utf-8 -*-
"""app.html (Artifact parçası) -> index.html (tam PWA sayfası) + manifest + service worker + simgeler.
Kullanım:  python build.py
"""
import json, re, hashlib, pathlib
from PIL import Image, ImageDraw

D = pathlib.Path(__file__).resolve().parent
src = (D / "app.html").read_text(encoding="utf-8")
i = src.index("</style>") + len("</style>")
head, body = src[:i], src[i:]

import base64
logo = D / "voltora-logo.png"
if logo.exists():
    uri = "data:image/png;base64," + base64.b64encode(logo.read_bytes()).decode("ascii")
    body = body.replace('src="voltora-logo.png"', f'src="{uri}"')

ver = hashlib.sha1((src + str(logo.stat().st_size if logo.exists() else 0)).encode("utf-8")).hexdigest()[:10]

index = f"""<!doctype html>
<html lang="tr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="theme-color" content="#25313A">
<link rel="manifest" href="manifest.webmanifest">
<link rel="icon" type="image/png" href="icon-192.png">
<link rel="apple-touch-icon" href="icon-192.png">
<style>:root{{padding-top:env(safe-area-inset-top,0px);padding-bottom:env(safe-area-inset-bottom,0px)}}body{{margin:0}}img{{max-width:100%}}[hidden]{{display:none!important}}</style>
{head}
</head>
<body>
{body}
<script>
if ('serviceWorker' in navigator && location.protocol === 'https:' && window.self === window.top) {{
  window.addEventListener('load', () => navigator.serviceWorker.register('sw.js').catch(() => {{}}));
}}
</script>
</body>
</html>
"""
(D / "index.html").write_text(index, encoding="utf-8")

manifest = {
    "name": "DC Kablo Seçici",
    "short_name": "Kablo Seçici",
    "description": "DC kablo kesiti: ısınma, gerilim düşümü, tepe akım ve kısa devre kontrolü.",
    "lang": "tr",
    "start_url": "./",
    "scope": "./",
    "display": "standalone",
    "orientation": "portrait",
    "background_color": "#ECF0F1",
    "theme_color": "#25313A",
    "icons": [
        {"src": "icon-192.png", "sizes": "192x192", "type": "image/png", "purpose": "any"},
        {"src": "icon-512.png", "sizes": "512x512", "type": "image/png", "purpose": "any"},
        {"src": "icon-maskable-512.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable"},
    ],
}
(D / "manifest.webmanifest").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")

sw = f"""// DC Kablo Seçici — çevrimdışı önbellek (sürüm {ver})
const CACHE = 'kablo-{ver}';
const SHELL = ['./', 'index.html', 'manifest.webmanifest', 'icon-192.png', 'icon-512.png', 'icon-maskable-512.png'];
self.addEventListener('install', e => {{ e.waitUntil(caches.open(CACHE).then(c => c.addAll(SHELL)).then(() => self.skipWaiting())); }});
self.addEventListener('activate', e => {{ e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k !== CACHE).map(k => caches.delete(k)))).then(() => self.clients.claim())); }});
self.addEventListener('fetch', e => {{
  const u = new URL(e.request.url);
  if (e.request.method !== 'GET') return;
  const font = u.hostname === 'fonts.googleapis.com' || u.hostname === 'fonts.gstatic.com';
  if (u.origin !== location.origin && !font) return;
  e.respondWith(caches.match(e.request, {{ignoreSearch: !font}}).then(hit => hit || fetch(e.request).then(res => {{
    if (res.ok || res.type === 'opaque') {{ const cp = res.clone(); caches.open(CACHE).then(c => c.put(e.request, cp)); }}
    return res;
  }}).catch(() => caches.match('index.html'))));
}});
"""
(D / "sw.js").write_text(sw, encoding="utf-8")


def icon(size, maskable=False):
    s = size * 4  # süper örnekleme
    bg = (37, 49, 58)
    im = Image.new("RGB", (s, s), bg)
    d = ImageDraw.Draw(im)
    c = s / 2
    R = s * (0.30 if maskable else 0.40)       # dış yalıtım
    d.ellipse([c - R, c - R, c + R, c + R], fill=(11, 16, 19))
    r = R * 0.62                                 # bakır iletken
    d.ellipse([c - r, c - r, c + r, c + r], fill=(164, 70, 29))
    # teller: altıgen dizilim
    sr = r / 5.2
    rows = [(-4, 3), (-2, 4), (0, 5), (2, 4), (4, 3)]
    for ky, n in rows:
        y = c + ky * sr * 0.87
        for j in range(n):
            x = c + (j - (n - 1) / 2) * 2 * sr
            if (x - c) ** 2 + (y - c) ** 2 <= (r - sr * 0.6) ** 2:
                d.ellipse([x - sr * 0.92, y - sr * 0.92, x + sr * 0.92, y + sr * 0.92], fill=(217, 138, 92), outline=(138, 58, 23), width=max(1, s // 256))
    return im.resize((size, size), Image.LANCZOS)


icon(192).save(D / "icon-192.png")
icon(512).save(D / "icon-512.png")
icon(512, maskable=True).save(D / "icon-maskable-512.png")
print("index.html, manifest.webmanifest, sw.js, simgeler yazıldı. sürüm", ver)
