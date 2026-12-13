#!/usr/bin/env python3
"""Listing and build-sheet guards.
- Railway's readme publish strips <placeholders> and escapes >, so the listing has neither.
- Every OpenStatus image (upstream and ours) is on one commit, so a deploy never mixes builds.
Usage: python3 test/listing_test.py"""
import json
import pathlib
import re
import sys

root = pathlib.Path(__file__).resolve().parent.parent
readme = (root / "TEMPLATE_OVERVIEW.md").read_text()
tpl = json.loads((root / "template.json").read_text())
images = {n: s["source"]["image"] for n, s in tpl["services"].items()}
ref = re.search(r"OPENSTATUS_REF=([0-9a-f]{7})", (root / "images/tinybird-deploy/Dockerfile").read_text()).group(1)
dash = re.search(r"openstatus-dashboard:([0-9a-f]{7})", (root / "images/dashboard/Dockerfile").read_text()).group(1)
ci_tag = re.search(r"openstatus-railway-\$\{\{ matrix.image \}\}:(\S+)", (root / ".github/workflows/build.yml").read_text()).group(1)
fails = []
TARGET = "38afc8a"
PROBE = "9c7750a804e9dae9ad53b0a0e33c50a7a5b028118d0cad61a941bef499bcdffb"


def check(name, ok):
    print(("ok    " if ok else "FAIL  ") + name)
    if not ok:
        fails.append(name)


check("readme has no < (Railway strips placeholders)", "<" not in readme)
check("readme has no > (Railway escapes it)", ">" not in readme)
check("README guide matches the listing", readme.split("\n", 2)[2].strip() in (root / "README.md").read_text())
check("dashboard Dockerfile and tinybird-deploy ref agree", dash == ref)
check("CI tag is on that commit", ci_tag.startswith(ref + "-r"))
for n, img in images.items():
    if "openstatushq/openstatus-" in img:
        check(f"{n} upstream image on {ref}", img.endswith(":" + ref))
    elif "hmseeb/openstatus-railway-" in img:
        check(f"{n} own image on {ci_tag}", img.endswith(":" + ci_tag))
check("probes share one digest", len({i for n, i in images.items() if n.startswith("probe")}) == 1)
# The tested build: newest main commit tagged on all six upstream images, and the probe's :latest digest then.
check(f"OpenStatus pinned to {TARGET}", ref == TARGET)
check("probe pinned to the tested digest", all(i.endswith("@sha256:" + PROBE) for n, i in images.items() if n.startswith("probe")))
# Since ed30933 uptime-history is months of history (a number); a boolean true would read as 12.
limits = json.loads(re.search(r"LIMITS_JSON='(\{.*\})'", (root / "images/cron/os-admin").read_text()).group(1))
check("os-admin uptime-history is 24 months", limits["uptime-history"] == 24)
sys.exit(1 if fails else 0)
