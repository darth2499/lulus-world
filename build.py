#!/usr/bin/env python3
"""Build the installable, offline home-screen version of Lulu's World.

Reads poodle-fetch.html (the game) and writes docs/ (served by GitHub Pages):
  index.html            the game wrapped as a full page with iPhone app tags
  manifest.webmanifest  app name, icons, full-screen display
  sw.js                 offline cache; its version changes whenever the game changes,
                        which is what lets an online phone offer "tap to update"
Icons (icon-180/192/512.png) are expected to already be in docs/.
Run:  python3 build.py
"""
import hashlib, json, pathlib, re, shutil

root = pathlib.Path(__file__).parent
out = root / "docs"
src = (root / "poodle-fetch.html").read_text(encoding="utf-8")

split = src.index('<canvas id="game"')
head_part, body_part = src[:split], src[split:]
font_css = re.search(r'href="(https://fonts\.googleapis\.com/css2[^"]+)"', src).group(1).replace("&amp;", "&")

index = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover,user-scalable=no">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">
<meta name="apple-mobile-web-app-title" content="Lulu's World">
<meta name="theme-color" content="#CBDB8C">
<link rel="manifest" href="manifest.webmanifest">
<link rel="apple-touch-icon" sizes="180x180" href="icon-180.png">
<link rel="icon" type="image/png" sizes="192x192" href="icon-192.png">
{head_part.replace('<meta charset="utf-8">', '').strip()}
</head>
<body>
{body_part.strip()}
</body>
</html>
"""
(out / "index.html").write_text(index, encoding="utf-8")

manifest = {
    "name": "Lulu's World",
    "short_name": "Lulu's World",
    "start_url": "./",
    "scope": "./",
    "display": "standalone",
    "orientation": "portrait",
    "background_color": "#CBDB8C",
    "theme_color": "#CBDB8C",
    "icons": [
        {"src": "icon-192.png", "sizes": "192x192", "type": "image/png"},
        {"src": "icon-512.png", "sizes": "512x512", "type": "image/png", "purpose": "any maskable"},
    ],
}
(out / "manifest.webmanifest").write_text(json.dumps(manifest, indent=2), encoding="utf-8")

# Achievement jingle: copied next to the app (and precached) only when the file exists.
song_src = root / "audio" / "achievement_song.mp3"
song_rel = "audio/achievement_song.mp3"
if song_src.exists():
    (out / "audio").mkdir(exist_ok=True)
    shutil.copyfile(song_src, out / song_rel)
elif (out / song_rel).exists():
    (out / song_rel).unlink()

# Zoomies songs: every audio file in audio/songs/ is copied to docs/audio/songs/ and listed in an auto-generated songs.json.
# Titles come from audio/songs/titles.txt ("file name = Title / Artist"), else from the file name. An optional hand-written
# audio/songs/songs.json only adds overrides (title / artist / bpm / offset). The files themselves are cached by the app (page + service worker) after the shell.
SONG_EXT = {".mp3", ".m4a", ".aac", ".wav", ".ogg"}
songs_src = root / "audio" / "songs"
songs_out = out / "audio" / "songs"
def nice_title(stem):
    t = re.sub(r"[_\-]+", " ", stem).strip()
    return " ".join(w[:1].upper() + w[1:] for w in t.split()) or stem
def read_titles():
    d = {}
    f = songs_src / "titles.txt"
    if f.exists():
        for line in f.read_text(encoding="utf-8-sig").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            name, rest = line.split("=", 1)
            title, _, artist = rest.partition(" / ")
            d[name.strip().lower()] = (title.strip(), artist.strip())
    return d
def read_overrides():
    f = songs_src / "songs.json"
    if not f.exists():
        return {}
    try:
        data = json.loads(f.read_text(encoding="utf-8-sig"))
    except Exception as e:
        print("warning: audio/songs/songs.json ignored:", e)
        return {}
    if isinstance(data, dict):
        data = [dict(v, file=k) for k, v in data.items() if isinstance(v, dict)]
    return {str(o.get("file", "")).lower(): o for o in data if isinstance(o, dict)}
song_files = sorted((p for p in songs_src.iterdir() if p.is_file() and p.suffix.lower() in SONG_EXT), key=lambda p: p.name.lower()) if songs_src.is_dir() else []
songs = []
if song_files:
    titles, over = read_titles(), read_overrides()
    songs_out.mkdir(parents=True, exist_ok=True)
    for p in song_files:
        shutil.copyfile(p, songs_out / p.name)
        t = titles.get(p.name.lower())
        o = over.get(p.name.lower(), {})
        e = {"file": p.name, "title": nice_title(p.stem), "artist": "", "bpm": None, "offset": None, "size": p.stat().st_size}
        if t:
            e["title"], e["artist"] = t[0] or e["title"], t[1]
        for k in ("title", "artist", "bpm", "offset"):
            if o.get(k) not in (None, ""):
                e[k] = o[k]
        songs.append(e)
if songs_out.is_dir():
    keep = {p.name for p in song_files}
    for p in songs_out.iterdir():
        if p.is_file() and p.name != "songs.json" and p.name not in keep:
            p.unlink()
(out / "audio").mkdir(exist_ok=True)
songs_out.mkdir(parents=True, exist_ok=True)
(songs_out / "songs.json").write_text(json.dumps(songs, ensure_ascii=False, indent=2), encoding="utf-8")
songs_rel = "audio/songs/songs.json"

h = hashlib.sha256()
for name in ["index.html", "manifest.webmanifest", "icon-180.png", "icon-192.png", "icon-512.png"] + ([song_rel] if song_src.exists() else []) + [songs_rel]:
    h.update((out / name).read_bytes())
version = "lulus-fetch-" + h.hexdigest()[:10]

core_list = ["./", "./index.html", "./manifest.webmanifest", "./icon-180.png", "./icon-192.png", "./icon-512.png"]
if song_src.exists():
    core_list.append("./" + song_rel)
core_list.append("./" + songs_rel)  # the list is tiny and precached; the song files are cached afterwards, outside install (see SONGS_CACHE)
sw = """// Offline cache for Lulu's Fetch. Generated by build.py.
const VERSION = '__VERSION__';
const CORE = __CORE__;
const FONT_CSS = '__FONT_CSS__';
// Songs live in their own cache that survives app updates. The page asks for them after load (message below), so a slow or failed
// song download never blocks installing the app; once cached they play offline, and a song played online is cached by the fetch handler too.
const SONGS_CACHE = 'lulus-songs';
const SONG_FILES = __SONGS__;

async function cacheFonts(cache) {
  try {
    const res = await fetch(FONT_CSS);
    if (!res.ok) return;
    const css = await res.clone().text();
    await cache.put(FONT_CSS, res);
    const urls = [...css.matchAll(/url\\((https:[^)]+)\\)/g)].map(m => m[1]);
    await Promise.all(urls.map(u => fetch(u).then(r => r.ok && cache.put(u, r))));
  } catch (e) { /* fonts are optional; the game falls back to system fonts */ }
}

self.addEventListener('install', e => {
  // No skipWaiting here: a new version waits until the player taps "update".
  e.waitUntil(caches.open(VERSION).then(c =>
    c.addAll(CORE.map(u => new Request(u, { cache: 'reload' }))).then(() => cacheFonts(c))));
});

self.addEventListener('activate', e => {
  e.waitUntil(
    caches.keys()
      .then(keys => Promise.all(keys.filter(k => k !== VERSION && k !== SONGS_CACHE).map(k => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener('message', e => {
  if (e.data === 'skipWaiting') self.skipWaiting();
  if (e.data === 'cacheSongs') e.waitUntil(caches.open(SONGS_CACHE).then(async c => {
    for (const f of SONG_FILES) {
      const u = './audio/songs/' + encodeURIComponent(f);
      try { if (await c.match(u)) continue; const r = await fetch(u, { cache: 'reload' }); if (r.ok) await c.put(u, r); } catch (err) { /* offline or slow: try again next launch */ }
    }
  }));
});

function netWithTimeout(req, ms) {
  return Promise.race([
    fetch(req),
    new Promise((_, rej) => setTimeout(() => rej(new Error('timeout')), ms))
  ]);
}

self.addEventListener('fetch', e => {
  const req = e.request;
  if (req.method !== 'GET') return;
  if (new URL(req.url).searchParams.has('bypass')) return; // straight to the network, uncached
  if (req.mode === 'navigate') {
    e.respondWith(
      caches.match('./index.html').then(hit => hit || netWithTimeout(req, 4000)
        .catch(() => caches.match('./index.html'))
        .then(r => r || new Response('', { status: 504, statusText: 'offline' })))
    );
    return;
  }
  e.respondWith(
    caches.match(req, { ignoreSearch: true }).then(hit => hit || netWithTimeout(req, 4000).then(res => {
      if (res && (res.ok || res.type === 'opaque')) {
        const copy = res.clone();
        caches.open(VERSION).then(c => c.put(req, copy));
      }
      return res;
    })).catch(() => new Response('', { status: 504, statusText: 'offline' }))
  );
});
""".replace("__VERSION__", version).replace("__FONT_CSS__", font_css).replace("__CORE__", json.dumps(core_list).replace('"', "'")).replace("__SONGS__", json.dumps([e["file"] for e in songs]))
(out / "sw.js").write_text(sw, encoding="utf-8")
# iOS looks for these exact names when a page has no icon tag, at the site root and next to the app.
for folder in (out, root):
    for name in ("apple-touch-icon.png", "apple-touch-icon-precomposed.png"):
        shutil.copyfile(out / "icon-180.png", folder / name)
# Opening the bare server address goes straight to the installable app.
(root / "index.html").write_text("""<!doctype html><meta charset="utf-8"><title>Lulu's World</title>
<link rel="apple-touch-icon" href="docs/icon-180.png">
<meta http-equiv="refresh" content="0; url=docs/">
<a href="docs/">Open Lulu's World</a>
""", encoding="utf-8")
print("built", out, version)
