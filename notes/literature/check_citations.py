"""Check the citations of a Markdown file: arXiv numbers against the arXiv API and DOIs against Crossref.

usage: check_citations.py FILE.md [OTHER_LINKS.json]
Prints title, authors and year for each, or MISSING. A DOI with brackets is cut at the bracket and then reported as missing.
"""
import json, re, sys, time, urllib.request, urllib.parse, xml.etree.ElementTree as ET
text = open(sys.argv[1]).read()
links = re.findall(r"\[([^\]]+)\]\((https?://[^)\s]+)\)", text)
UA = {"User-Agent": "link-check/1.0"}
def get(url, timeout=25):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.status, r.read(400000)
arx = sorted({m.group(1) for _, u in links for m in [re.search(r"arxiv\.org/abs/([\w./-]+)", u)] if m})
out = []
for i in range(0, len(arx), 20):
    ids = ",".join(arx[i:i + 20])
    st, body = get("http://export.arxiv.org/api/query?max_results=40&id_list=" + ids)
    root = ET.fromstring(body); ns = {"a": "http://www.w3.org/2005/Atom"}
    found = {}
    for e in root.findall("a:entry", ns):
        idurl = e.find("a:id", ns).text; k = re.sub(r"v\d+$", "", idurl.split("/abs/")[-1])
        found[k] = (" ".join(e.find("a:title", ns).text.split()), [a.find("a:name", ns).text for a in e.findall("a:author", ns)], e.find("a:published", ns).text[:10])
    for k in arx[i:i + 20]:
        out.append(("arXiv", k, found.get(k)))
    time.sleep(3)
dois = sorted({m.group(1) for _, u in links for m in [re.search(r"doi\.org/(10\.[^)\s]+)", u)] if m})
for d in dois:
    try:
        st, body = get("https://api.crossref.org/works/" + urllib.parse.quote(d))
        m = json.loads(body)["message"]
        out.append(("doi", d, ((m.get("title") or ["?"])[0], [a.get("family", "?") for a in m.get("author", [])][:6], str((m.get("issued", {}).get("date-parts") or [[None]])[0][0]))))
    except Exception as ex:
        out.append(("doi", d, None if "404" in str(ex) else ("ERROR " + str(ex)[:60], [], "")))
    time.sleep(0.3)
labels = {}
for lab, u in links:
    labels.setdefault(u, lab)
for kind, k, v in out:
    lab = next((l for u, l in ((u, l) for l, u in links) if k in u), "")
    if v is None: print(f"MISSING {kind} {k} | cited as: {lab}")
    else: print(f"{kind} {k} | cited as: {lab[:50]} | {v[2]} | {', '.join(v[1][:4])} | {v[0][:110]}")
others = sorted({u for _, u in links if "arxiv.org/abs" not in u and "doi.org/" not in u})
print(len(arx), "arXiv,", len(dois), "DOIs,", len(others), "other links")
if len(sys.argv) > 2:
    json.dump(others, open(sys.argv[2], "w"))  # the other links, for a separate check
