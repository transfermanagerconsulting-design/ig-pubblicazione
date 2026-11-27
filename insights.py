"""Legge visualizzazioni/like/commenti di tutti i reel e li salva come asset privato in ig-coda.
Repo pubblico: nei log non si stampa niente dei dati né il token."""
import json, os, subprocess, urllib.parse, urllib.request, urllib.error
V = "v23.0"; TOKEN = os.environ["IG_TOKEN"]
CODA = os.environ["GITHUB_REPOSITORY_OWNER"] + "/ig-coda"

def get(url):
    try:
        with urllib.request.urlopen(url, timeout=120) as r: return json.loads(r.read())
    except urllib.error.HTTPError as e:
        return {"error": e.read().decode()[:300].replace(TOKEN, "***")}

def api(path, **p):
    p["access_token"] = TOKEN
    return get(f"https://graph.instagram.com/{V}/{path}?" + urllib.parse.urlencode(p))

media, url = [], None
r = api("me/media", fields="id,caption,media_type,media_product_type,permalink,timestamp,like_count,comments_count", limit=100)
while True:
    if "error" in r: raise SystemExit("errore lettura media")
    media += r.get("data", [])
    nxt = r.get("paging", {}).get("next")
    if not nxt: break
    r = get(nxt)
reels = [m for m in media if m.get("media_product_type") == "REELS" or m.get("media_type") == "VIDEO"]
out, err = [], 0
for m in reels:
    ins = api(f"{m['id']}/insights", metric="views,reach,saved,shares,total_interactions")
    vals = {}
    if "error" in ins:
        err += 1
        ins = api(f"{m['id']}/insights", metric="views")
    for d in ins.get("data", []):
        vals[d["name"]] = (d.get("values") or [{}])[0].get("value", d.get("total_value", {}).get("value"))
    pl = m.get("permalink", "")
    out.append({"id": m["id"], "shortcode": pl.rstrip("/").split("/")[-1], "permalink": pl,
                "timestamp": m.get("timestamp"), "views": vals.get("views"), "reach": vals.get("reach"),
                "saved": vals.get("saved"), "shares": vals.get("shares"),
                "like_count": m.get("like_count"), "comments_count": m.get("comments_count"),
                "caption_inizio": (m.get("caption") or "")[:200]})
open("views_reel.json", "w").write(json.dumps(out, ensure_ascii=False, indent=1))
subprocess.run(["gh", "release", "upload", "video", "views_reel.json", "-R", CODA, "--clobber"], check=True)
print(f"OK: {len(out)} reel su {len(media)} media; insight ridotti su {err}")
