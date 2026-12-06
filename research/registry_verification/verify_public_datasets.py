"""Retrieve provider metadata only for public datasets. No private manuscript or data files."""
import concurrent.futures, datetime, hashlib, json, pathlib, urllib.request, urllib.parse, urllib.error
OUT=pathlib.Path("registry_receipts")
OUT.mkdir(exist_ok=True)
DOIS=["10.5281/zenodo.4544314","10.5281/zenodo.11096791","10.5281/zenodo.14851317","10.5281/zenodo.14632942","10.7795/720.20181105"]
def read(doi):
    url="https://api.datacite.org/dois/"+urllib.parse.quote(doi,safe="/")
    name=doi.replace("/","_")
    record={"doi":doi,"source":url,"checked_utc":datetime.datetime.now(datetime.timezone.utc).isoformat()}
    try:
        req=urllib.request.Request(url,headers={"User-Agent":"MechanicalMeasurementCertificates public dataset registry verification","Accept":"application/vnd.api+json"})
        with urllib.request.urlopen(req,timeout=20) as f:
            raw=f.read(2_000_000)
            record["http_status"]=f.status
            record["response_url"]=f.geturl()
        (OUT/(name+".json")).write_bytes(raw)
        record["sha256"]=hashlib.sha256(raw).hexdigest()
        a=json.loads(raw)["data"]["attributes"]
        assert a["doi"].casefold()==doi.casefold()
        record.update(status="REGISTRY_RECORD",titles=a.get("titles",[]),creators=[x.get("name") for x in a.get("creators",[])],publicationYear=a.get("publicationYear"),publisher=a.get("publisher"),version=a.get("version"),url=a.get("url"),rightsList=a.get("rightsList",[]),resourceType=a.get("types",{}),updated=a.get("updated"),state=a.get("state"))
    except Exception as e:
        record.update(status="HOLD",error=type(e).__name__+": "+str(e))
    return record
with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:
    rows=list(pool.map(read,DOIS))
(OUT/"SUMMARY.json").write_text(json.dumps(rows,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
print(json.dumps(rows,indent=2,ensure_ascii=False))
files=sorted(OUT.glob("*.json"))
(OUT/"SHA256SUMS.txt").write_text("".join(hashlib.sha256(p.read_bytes()).hexdigest()+"  "+p.name+"\n" for p in files))
