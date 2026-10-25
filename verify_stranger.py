#!/usr/bin/env python3
"""Post-deploy checks for a template deploy: schema jobs finished, probes reach the
ingest server, probe regions applied. Usage: verify_stranger.py <projectId>"""
import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path("~/.claude/skills/create-template-for-railway/scripts").expanduser()))
import rw  # noqa: E402

P = sys.argv[1]
p = rw.gql("""query($id:String!){project(id:$id){environments{edges{node{id}}}
  services{edges{node{id name deployments(first:1){edges{node{id}}}}}}}}""", {"id": P})["project"]
env = p["environments"]["edges"][0]["node"]["id"]


def logs(d, f):
    return [x["message"][:160] for x in rw.gql("query($d:String!,$f:String!){deploymentLogs(deploymentId:$d,limit:5,filter:$f){message}}",
                                                {"d": d, "f": f})["deploymentLogs"]]


for e in p["services"]["edges"]:
    n = e["node"]
    d = n["deployments"]["edges"][0]["node"]["id"]
    if n["name"] == "tinybird-deploy":
        for _ in range(30):
            ok = logs(d, "Verification")
            if ok:
                break
            time.sleep(20)
        print("tinybird-deploy:", ok, "retries:", len(logs(d, "tb deploy failed")))
    elif n["name"] == "db-migrate":
        print("db-migrate:", logs(d, "Migrated"))
    elif n["name"].startswith("probe"):
        try:
            si = rw.gql("query($s:String!,$e:String!){serviceInstance(serviceId:$s,environmentId:$e){region}}",
                        {"s": n["id"], "e": env})["serviceInstance"]
        except Exception as ex:  # field shape varies; regions are also visible as latency spread
            si = {"region": f"? {ex}"[:60]}
        print(n["name"], si.get("region"), logs(d, "dial tcp :8080") or "ingest host ok")
