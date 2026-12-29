#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Regenere data.json pour la carte L'Heure H.

Sources :
  - flux public ShadowBroker (sans cle) : agressions, affrontements,
    serveurs malveillants, pannes internet, failles CISA ;
  - CSV "Publier sur le Web" de la feuille Google (optionnel) : cyberattaques
    et incidents L'Heure H. Si les URL CSV ne sont pas fournies ou sont
    injoignables, on garde les valeurs deja presentes dans data.json.

Stdlib uniquement. Concu pour tourner dans une GitHub Action.
"""
import json, re, csv, io, os, unicodedata, datetime, urllib.request

SB_BASE = os.environ.get("SHADOWBROKER_PUBLIC_URL",
                         "https://bigbodycobain.github.io/shadowbroker-live-data")
# Laisser vide tant que la feuille n'est pas "publiee sur le Web".
CYBER_CSV_URL     = os.environ.get("CYBER_CSV_URL") or "https://docs.google.com/spreadsheets/d/e/2PACX-1vTkzRR6mIsiHvBLXVT60jTSdA-eGEW_s_rFp1mrM4psbSnVUnYqXVyyU0GWZF5g57HhxEIHoru55cd8/pub?gid=1952066509&single=true&output=csv"
INCIDENTS_CSV_URL = os.environ.get("INCIDENTS_CSV_URL") or "https://docs.google.com/spreadsheets/d/e/2PACX-1vTkzRR6mIsiHvBLXVT60jTSdA-eGEW_s_rFp1mrM4psbSnVUnYqXVyyU0GWZF5g57HhxEIHoru55cd8/pub?gid=233109829&single=true&output=csv"

HERE = os.path.dirname(os.path.abspath(__file__))
OUT  = os.path.join(HERE, "data.json")

def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "lheureh-carte/1.0"})
    with urllib.request.urlopen(req, timeout=45) as r:
        return r.read().decode("utf-8", "replace")

def fetch_json(url):
    return json.loads(fetch(url))

# --- Flux ShadowBroker ---------------------------------------------------
class Feed:
    def __init__(self, base):
        self.base = base.rstrip("/"); self._m = None; self._b = {}
    def manifest(self):
        if self._m is None:
            self._m = fetch_json(self.base + "/manifest.json")
        return self._m
    def layer(self, name):
        m = self.manifest()
        k = (m.get("keys") or {}).get(name)
        if k and k.get("f"):
            return fetch_json(self.base + "/" + k["f"])
        for bname, ref in (m.get("bundles") or {}).items():
            if bname not in self._b:
                self._b[bname] = fetch_json(self.base + "/" + ref["f"])
            if name in self._b[bname]:
                return self._b[bname][name]
        return None

VIOLKW = re.compile(r"\b(shoot|shot|gun|gunman|gunmen|firearm|stab|knif|machete|murder|"
                    r"kill|homicide|slain|assault|rape|kidnap|hostage|rampage|massacre|"
                    r"execut|dismember|arrest|charged|suspect|victim|wounded|injured|attack)\w*", re.I)
CONFKW = re.compile(r"\b(clash|fight|battle|strike|airstrike|air strike|shell|bomb|blast|"
                    r"explos|missile|drone|troop|soldier|militant|rebel|insurgent|offensive|"
                    r"ambush|raid|gunfire|firefight|war|forces|militar|assault|siege|border)\w*", re.I)

def tidy(t):
    return re.sub(r"\s+", " ", (t or "")).strip()[:95]

def build_gdelt(feed, codes, kw, limit_h=6):
    res = []
    for f in (feed.layer("gdelt") or []):
        p = f.get("properties", {})
        if str(p.get("event_code", ""))[:2] not in codes:
            continue
        coords = (f.get("geometry") or {}).get("coordinates") or [None, None]
        lng, lat = coords[0], coords[1]
        if lat is None or lng is None:
            continue
        titles = p.get("_headlines_list") or []
        urls   = p.get("_urls_list") or []
        hs, seen = [], set()
        for t, u in zip(titles, urls):
            if t and kw.search(t) and t.lower() not in seen:
                seen.add(t.lower()); hs.append({"t": tidy(t), "u": u})
            if len(hs) >= limit_h:
                break
        if not hs:
            continue
        res.append({"n": p.get("name", ""), "lat": round(lat, 3), "lng": round(lng, 3),
                    "d": p.get("event_date", ""), "a": p.get("count", 0),
                    "code": str(p.get("event_code", "")), "h": hs})
    res.sort(key=lambda x: -x["a"])
    return res

# --- Geocodage simple ----------------------------------------------------
def norm(s):
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z]+", " ", s).strip()

GAZ = {
    # Quebec / Canada
    "montreal": (45.50, -73.57), "quebec": (46.81, -71.21), "quebec city": (46.81, -71.21),
    "laval": (45.57, -73.72), "gatineau": (45.48, -75.70), "sherbrooke": (45.40, -71.89),
    "trois rivieres": (46.34, -72.54), "saguenay": (48.43, -71.07), "levis": (46.80, -71.18),
    "longueuil": (45.53, -73.52), "terrebonne": (45.70, -73.65), "drummondville": (45.88, -72.48),
    "saint jerome": (45.78, -74.00), "granby": (45.40, -72.73), "rimouski": (48.45, -68.53),
    "rouyn noranda": (48.24, -79.02), "val d or": (48.10, -77.80), "sept iles": (50.21, -66.38),
    "sainte sophie de levrard": (46.28, -72.19), "kamloops": (50.68, -120.34),
    "edmonton": (53.55, -113.49), "calgary": (51.05, -114.07), "vancouver": (49.28, -123.12),
    "victoria": (48.43, -123.37), "toronto": (43.65, -79.38), "ottawa": (45.42, -75.70),
    "winnipeg": (49.90, -97.14), "regina": (50.45, -104.62), "saskatoon": (52.13, -106.67),
    "halifax": (44.65, -63.58), "moncton": (46.09, -64.78), "fredericton": (45.96, -66.64),
    "st john s": (47.56, -52.71), "charlottetown": (46.24, -63.13), "whitehorse": (60.72, -135.06),
    "yellowknife": (62.45, -114.37), "iqaluit": (63.75, -68.52),
    # Provinces / regions
    "quebec province": (52.00, -72.00), "ontario": (50.00, -85.00),
    "colombie britannique": (54.00, -125.00), "british columbia": (54.00, -125.00),
    "alberta": (54.00, -115.00), "manitoba": (55.00, -97.00), "saskatchewan": (54.00, -106.00),
    "nouvelle ecosse": (45.00, -63.00), "nouveau brunswick": (46.50, -66.00),
    "terre neuve": (49.00, -56.00), "ile du prince edouard": (46.40, -63.20),
    # Pays frequents
    "canada": (45.42, -75.70), "etats unis": (39.83, -98.58), "united states": (39.83, -98.58),
    "usa": (39.83, -98.58), "france": (46.60, 2.35), "royaume uni": (54.00, -2.00),
    "united kingdom": (54.00, -2.00), "russie": (61.52, 105.32), "ukraine": (48.38, 31.17),
    "chine": (35.86, 104.20), "israel": (31.05, 34.85), "iran": (32.43, 53.69),
}

def geocode(place):
    n = norm(place)
    if not n:
        return None
    if n in GAZ:
        return GAZ[n]
    # premier segment avant une virgule, puis mots-cles
    first = norm(place.split(",")[0])
    if first in GAZ:
        return GAZ[first]
    for key in GAZ:
        if key and key in n:
            return GAZ[key]
    return None

CYBER_KW = re.compile(r"cyber|ran[cC]ongiciel|ransomware|piratage|pirat|hacker|hacking|"
                      r"fuite de donn|vol de donn|br[eE]che|data breach|malware|"
                      r"logiciel malveillant|hame[cC]onnage|phishing|ddos", re.I)

def read_csv(url):
    txt = fetch(url)
    return list(csv.DictReader(io.StringIO(txt)))

def col(row, *names):
    for n in names:
        for k, v in row.items():
            if k and norm(k) == norm(n):
                return (v or "").strip()
    return ""

def build_cyber(url):
    rows = read_csv(url)
    groups = {}
    for r in rows:
        titre = col(r, "Titre")
        cat   = col(r, "Categorie", "Catégorie")
        if not titre or not CYBER_KW.search(titre + " " + cat):
            continue
        reg = col(r, "Region", "Région") or "Canada"
        g = groups.setdefault(reg, [])
        g.append({"t": titre, "s": col(r, "Source"),
                  "u": col(r, "URL article", "URL"),
                  "d": col(r, "Publication ISO", "Date de publication")})
    out = []
    for reg, items in groups.items():
        c = geocode(reg)
        if not c:
            continue
        items.sort(key=lambda x: x["d"], reverse=True)
        out.append({"n": re.sub(r"^Ville,\s*", "", reg), "lat": c[0], "lng": c[1],
                    "t": items[0]["t"], "items": items[:6]})
    return out

def build_inc(url):
    rows = read_csv(url)
    out = []
    for r in rows:
        titre = col(r, "Titre")
        if not titre:
            continue
        lieu = col(r, "Lieu")
        try:
            lat = float(col(r, "Latitude")); lng = float(col(r, "Longitude"))
        except ValueError:
            c = geocode(lieu)
            if not c:
                continue
            lat, lng = c
        sevtxt = norm(col(r, "Severite", "Sévérité"))
        sev = 4 if "critique" in sevtxt else 3 if ("eleve" in sevtxt or "majeur" in sevtxt) else 2
        nm = titre if not lieu else "%s \u2014 %s" % (titre, lieu.split(",")[0].strip())
        out.append({"n": nm[:80], "type": col(r, "Type") or "Autre", "sev": sev,
                    "st": col(r, "Statut") or "Ouvert", "lat": round(lat, 3), "lng": round(lng, 3)})
    return out

def main():
    prev = {}
    if os.path.exists(OUT):
        try:
            prev = json.load(open(OUT, encoding="utf-8"))
        except Exception:
            prev = {}
    feed = Feed(SB_BASE)
    out = {"snapshot": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}

    out["viol"] = build_gdelt(feed, {"18", "20"}, VIOLKW)
    out["conf"] = build_gdelt(feed, {"19"}, CONFKW)

    mal = (feed.layer("malware_threats") or {}).get("threats", [])
    out["mal"] = [{"lat": round(t["lat"], 3), "lng": round(t["lng"], 3),
                   "f": t.get("malware", ""), "c": t.get("country", ""), "s": t.get("status", "")}
                  for t in mal if t.get("lat") is not None]

    outg = feed.layer("internet_outages") or []
    out["out"] = [{"r": o.get("region_name", ""),
                   "c": o.get("country_name") or o.get("country_code", ""),
                   "lv": o.get("level", ""), "sv": o.get("severity", 0),
                   "lat": round(o["lat"], 3), "lng": round(o["lng"], 3)}
                  for o in outg if o.get("lat") is not None]

    kev = (feed.layer("cyber_threats") or {}).get("threats", [])
    out["kev"] = [{"id": k.get("id"), "n": k.get("name"), "v": k.get("vendor", ""),
                   "p": k.get("product", ""), "d": k.get("date", "")} for k in kev][:10]

    # Couches issues de la feuille : CSV si configure, sinon on garde l'existant.
    for key, url, fn in (("cy", CYBER_CSV_URL, build_cyber), ("inc", INCIDENTS_CSV_URL, build_inc)):
        val = None
        if url:
            try:
                val = fn(url)
            except Exception as e:
                print("avertissement %s: %s" % (key, e))
        if not val:
            val = prev.get(key, [])
        out[key] = val

    json.dump(out, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print("ecrit", OUT, "snapshot", out["snapshot"])
    for k in ("viol", "conf", "mal", "out", "kev", "inc", "cy"):
        print("  %-5s %d" % (k, len(out[k])))

if __name__ == "__main__":
    main()
