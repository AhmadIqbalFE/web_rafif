// Vercel Serverless Function: /api/bmkg?adm4=KODE
module.exports = async (req, res) => {
  const adm4 = String((req.query && req.query.adm4) || "");
  if (!/^\d{2}\.\d{2}\.\d{2}\.\d{4}$/.test(adm4)) {
    return res.status(400).json({ error: "kode adm4 tidak valid" });
  }
  try {
    const r = await fetch(
      "https://api.bmkg.go.id/publik/prakiraan-cuaca?adm4=" + encodeURIComponent(adm4),
      {
        headers: { "User-Agent": "Mozilla/5.0 (WaspadaBencanaBogorTengah)", Accept: "application/json" },
        signal: AbortSignal.timeout(15000),
      }
    );
    if (!r.ok) return res.status(502).json({ error: "BMKG mengembalikan status " + r.status });
    const j = await r.json();
    res.setHeader("Cache-Control", "s-maxage=1800, stale-while-revalidate=600");
    return res.status(200).json(j);
  } catch (e) {
    return res.status(502).json({ error: "gagal mengambil data: " + (e && e.name ? e.name : "Error") });
  }
};