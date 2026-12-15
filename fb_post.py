"""Sola lettura: legge tutti i post della Pagina Facebook con commenti/reazioni/condivisioni
e li salva come asset privato in ig-coda. Repo pubblico: nei log non si stampa niente dei dati né il token."""
import json, os, subprocess, urllib.parse, urllib.request, urllib.error
V = "v23.0"; TOKEN = os.environ["FB_PAGE_TOKEN"]; PAGE = os.environ["FB_PAGE_ID"]
CODA = os.environ["GITHUB_REPOSITORY_OWNER"] + "/ig-coda"

def get(url):
    try:
        with urllib.request.urlopen(url, timeout=120) as r: return json.loads(r.read())
    except urllib.error.HTTPError as e:
        return {"error": e.read().decode()[:300].replace(TOKEN, "***")}

campi = ("id,message,created_time,permalink_url,full_picture,"
         "attachments{media_type,type,title,subattachments.limit(30){media_type}},"
         "comments.summary(true).limit(0),reactions.summary(true).limit(0),shares")
p = {"fields": campi, "limit": 50, "access_token": TOKEN}
r = get(f"https://graph.facebook.com/{V}/{PAGE}/posts?" + urllib.parse.urlencode(p))
out, pagine = [], 0
while True:
    if "error" in r:
        out.append({"errore": r["error"]}); break
    pagine += 1
    for x in r.get("data", []):
        att = (x.get("attachments") or {}).get("data", [])
        out.append({"id": x["id"], "data": x.get("created_time"), "link": x.get("permalink_url"),
                    "testo": x.get("message", ""), "foto": bool(x.get("full_picture")),
                    "allegati": [{"tipo": a.get("type"), "media": a.get("media_type"),
                                  "n_sub": len((a.get("subattachments") or {}).get("data", []))} for a in att],
                    "commenti": (x.get("comments") or {}).get("summary", {}).get("total_count", 0),
                    "reazioni": (x.get("reactions") or {}).get("summary", {}).get("total_count", 0),
                    "condivisioni": (x.get("shares") or {}).get("count", 0)})
    nxt = r.get("paging", {}).get("next")
    if not nxt: break
    r = get(nxt)
open("fb_post.json", "w").write(json.dumps(out, ensure_ascii=False, indent=1))
subprocess.run(["gh", "release", "upload", "video", "fb_post.json", "-R", CODA, "--clobber"], check=True)
print(f"OK: {len(out)} elementi in {pagine} pagine")
