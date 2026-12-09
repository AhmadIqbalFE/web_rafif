// Vercel Serverless Function: /api/berita
const dec = (s) =>
  s.replace(/<!\[CDATA\[([\s\S]*?)\]\]>/g, "$1")
   .replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&quot;/g, '"')
   .replace(/&#39;/g, "'").replace(/&amp;/g, "&").trim();
const tag = (x, t) => { const m = x.match(new RegExp("<" + t + "[^>]*>([\\s\\S]*?)</" + t + ">")); return m ? dec(m[1]) : ""; };

module.exports = async (req, res) => {
  try {
    const q = '"Bogor Tengah" (longsor OR banjir OR "pohon tumbang" OR "angin kencang" OR BPBD) when:30d';
    const url = "https://news.google.com/rss/search?" + new URLSearchParams({ q, hl: "id", gl: "ID", ceid: "ID:id" });
    const r = await fetch(url, { headers: { "User-Agent": "Mozilla/5.0 (WaspadaBencanaBogorTengah)" }, signal: AbortSignal.timeout(15000) });
    if (!r.ok) return res.status(502).json({ error: "Google News status " + r.status });
    const xml = await r.text();
    const items = [];
    for (const m of xml.matchAll(/<item>([\s\S]*?)<\/item>/g)) {
      const x = m[1], title = tag(x, "title");
      if (!title.toLowerCase().includes("bogor")) continue;
      let date = ""; try { date = new Date(tag(x, "pubDate")).toISOString().slice(0, 10); } catch (e) {}
      items.push({ title, link: tag(x, "link"), source: tag(x, "source"), date });
    }
    items.sort((a, b) => (a.date < b.date ? 1 : -1));
    res.setHeader("Cache-Control", "s-maxage=1800, stale-while-revalidate=600");
    return res.status(200).json({ items: items.slice(0, 10) });
  } catch (e) {
    return res.status(502).json({ error: "gagal mengambil data: " + (e && e.name ? e.name : "Error") });
  }
};