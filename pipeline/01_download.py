"""Step 1: download every input layer from the public ArcGIS server that hosts the GLAHF layers.
Files that already exist are skipped, so it is safe to stop and rerun. About 500 MB in total."""
import project  # sets the working directory to the project root
import json, os, sys, time
from concurrent.futures import ThreadPoolExecutor
import requests

B = "https://services.arcgis.com/uHAHKfH1Z5ye1Oe0/arcgis/rest/services/"
FLOW = "High_Resolution_NHDPlus_Flowlines_for_the_Great_Lakes_Basin/FeatureServer/0"
TOPO = "NHD_Flowlines_Great_Lakes_Topology_v2/FeatureServer/0"
GEOM = dict(outSR=5070, returnGeometry="true", geometryPrecision=0)
ONLY_FIRST = int(sys.argv[sys.argv.index("--test") + 1]) if "--test" in sys.argv else None  # e.g. --test 2


def query(layer, **p):
    err = None
    for t in range(6):
        try:
            j = requests.post(B + layer + "/query", data=dict(f="json", **p), timeout=120).json()
            if "features" in j:
                return j
            raise RuntimeError(str(j)[:200])
        except Exception as e:
            err = e
            time.sleep(2 * 2 ** t)
    raise err


def save(path, obj):
    with open(path + ".tmp", "w") as f:
        json.dump(obj, f)
    os.replace(path + ".tmp", path)


def count(layer, where):
    return requests.post(B + layer + "/query", data=dict(f="json", where=where, returnCountOnly="true"), timeout=60).json()["count"]


def max_oid(layer):
    s = '[{"statisticType":"max","onStatisticField":"OBJECTID","outStatisticFieldName":"m"}]'
    return int(list(query(layer, where="1=1", outStatistics=s)["features"][0]["attributes"].values())[0])


# small layers: name, service, page size, options
LAYERS = [
    ("low", "Sea_Lamprey_Lowermost_Barriers/FeatureServer/0", 1000, dict(where="1=1", outFields="*", **GEOM)),
    ("dams", "Sea_Lamprey_Upstream_Barriers/FeatureServer/2", 1000, dict(where="1=1", outFields="*", **GEOM)),
    ("all", "Great_Lakes_All_Dams_Public/FeatureServer/0", 1000, dict(where="1=1", outFields="*", outSR=5070)),
    ("shore", "Great_Lakes_High_Resolution_Shorelines_1/FeatureServer/0", 1, dict(where="1=1", outFields="*", maxAllowableOffset=40, **GEOM)),
    ("isl", "Great_Lakes_High_Resolution_Islands/FeatureServer/0", 1000, dict(where="Shape__Area>150000", outFields="OBJECTID", maxAllowableOffset=40, **GEOM)),
    ("basin", "Great_Lakes_Basin/FeatureServer/0", 1, dict(where="1=1", outFields="OBJECTID", maxAllowableOffset=150, **GEOM)),
    ("states", "Great_Lakes_Basin_States_and_Province/FeatureServer/1", 2, dict(where="1=1", outFields="NAME", maxAllowableOffset=200, **GEOM)),
]
for name, layer, page, opts in LAYERS:
    path = f"data/layers/{name}.json"
    if os.path.exists(path):
        continue
    feats = []
    for off in range(0, count(layer, opts["where"]), page):
        feats += query(layer, resultOffset=off, resultRecordCount=page, **opts)["features"]
    save(path, feats)
    print(name, len(feats))


def flow_batch(a):  # stream lines and attributes, 2,000 at a time
    path = f"data/raw/{a}.json"
    if not os.path.exists(path):
        j = query(FLOW, where=f"OBJECTID>{a} AND OBJECTID<={a+2000}", outFields="OBJECTID,NHDPlusID,LengthKM,GNIS_Name,FType,FlowDir,InNetwork,VPUID",
                  returnGeometry="true", outSR=5070, maxAllowableOffset=15, geometryPrecision=1)
        if j.get("exceededTransferLimit"):
            raise RuntimeError(f"batch {a} was cut short by the server")
        save(path, j)


def topo_batch(a):  # network connections for the same streams
    path = f"data/topology/{a}.json"
    if not os.path.exists(path):
        j = query(TOPO, where=f"OBJECTID>{a} AND OBJECTID<={a+2000}", outFields="NHDPlusID,Permanent_Identifier,Divergence,FromNode,ToNode,GLHDID", returnGeometry="false")
        if j.get("exceededTransferLimit"):
            raise RuntimeError(f"batch {a} was cut short by the server")
        save(path, [[f["attributes"][k] for k in ("NHDPlusID", "Permanent_Identifier", "Divergence", "FromNode", "ToNode", "GLHDID")] for f in j["features"]])


for layer, job in ((FLOW, flow_batch), (TOPO, topo_batch)):
    starts = list(range(0, max_oid(layer), 2000))[:ONLY_FIRST]
    with ThreadPoolExecutor(6) as ex:
        list(ex.map(job, starts))
    print(layer.split("/")[0], len(starts), "batches ready")
