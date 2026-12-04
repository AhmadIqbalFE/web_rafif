"""Server lokal untuk Waspada Bencana Bogor Tengah.

Jalankan:  python server.py
Lalu buka: http://localhost:8000

Selain menyajikan berkas statis, server ini menjadi perantara dua data online
(browser tidak bisa mengambilnya langsung karena pembatasan CORS):
  /api/bmkg?adm4=KODE   prakiraan cuaca terbuka BMKG per kelurahan
  /api/berita           judul berita terbaru dari Google News (belum diverifikasi)
Keduanya perlu internet dan di-cache 30 menit.
"""
import http.server
import json
import os
import re
import socketserver
import time
import urllib.parse
import urllib.request
import webbrowser
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime

PORT = int(os.environ.get("PORT", "8000"))
os.chdir(os.path.dirname(os.path.abspath(__file__)))

CACHE = {}
UA = {"User-Agent": "Mozilla/5.0 (WaspadaBencanaBogorTengah)"}


def ambil(url, ttl=1800):
    now = time.time()
    c = CACHE.get(url)
    if c and now - c[0] < ttl:
        return c[1]
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=15) as r:
        data = r.read()
    CACHE[url] = (now, data)
    return data


def bmkg(adm4):
    return json.loads(ambil("https://api.bmkg.go.id/publik/prakiraan-cuaca?adm4=" + adm4))


def berita():
    q = '"Bogor Tengah" (longsor OR banjir OR "pohon tumbang" OR "angin kencang" OR BPBD) when:30d'
    url = "https://news.google.com/rss/search?" + urllib.parse.urlencode(
        {"q": q, "hl": "id", "gl": "ID", "ceid": "ID:id"})
    root = ET.fromstring(ambil(url))
    items = []
    for it in root.iter("item"):
        judul = it.findtext("title") or ""
        if "bogor" not in judul.lower():
            continue
        src = it.find("source")
        try:
            tgl = parsedate_to_datetime(it.findtext("pubDate")).date().isoformat()
        except Exception:
            tgl = ""
        items.append({"title": judul, "link": it.findtext("link") or "",
                      "source": src.text if src is not None else "", "date": tgl})
    items.sort(key=lambda x: x["date"], reverse=True)
    return {"items": items[:10]}


class Handler(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header("Cache-Control", "no-cache")
        super().end_headers()

    def kirim(self, kode, obj):
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(kode)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        u = urllib.parse.urlparse(self.path)
        if u.path in ("/api/bmkg", "/api/berita"):
            try:
                if u.path == "/api/bmkg":
                    adm4 = urllib.parse.parse_qs(u.query).get("adm4", [""])[0]
                    if not re.fullmatch(r"\d{2}\.\d{2}\.\d{2}\.\d{4}", adm4):
                        return self.kirim(400, {"error": "kode adm4 tidak valid"})
                    return self.kirim(200, bmkg(adm4))
                return self.kirim(200, berita())
            except Exception as e:
                return self.kirim(502, {"error": "gagal mengambil data: %s" % type(e).__name__})
        return super().do_GET()


socketserver.TCPServer.allow_reuse_address = True
with socketserver.TCPServer(("127.0.0.1", PORT), Handler) as httpd:
    url = f"http://localhost:{PORT}"
    print(f"Waspada Bencana Bogor Tengah berjalan di {url}  (Ctrl+C untuk berhenti)")
    try:
        webbrowser.open(url)
    except Exception:
        pass
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nServer dihentikan.")
