"""Embed puzzles.json into the web app -> index.html"""
import json
d = json.load(open("puzzles.json"))
data = {"rc": d["rc"], "puzzles": [
    {"number": p["number"], "tier": p["tier"], "desc": p["tier_desc"],
     "puzzle": "".join(map(str, p["puzzle"])), "solution": "".join(map(str, p["solution"]))}
    for p in d["puzzles"]]}
html = open("app_template.html").read().replace("/*PUZZLES*/", json.dumps(data, separators=(",", ":")))
open("index.html", "w").write(html)
print("wrote index.html", len(html), "bytes")
