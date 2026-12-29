"""Build the three-language reader with the bundled fictional cases. No network."""
import base64
import csv
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent
NAME = "Samadi-Search-Repair.html"


def screen():
    def read(name):
        return (HERE / name).read_text(encoding="utf-8")

    def text(data):
        return json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", r"\u003c")

    def digest(s):
        return base64.b64encode(sha256(s.encode()).digest()).decode()

    words = {lang: {} for lang in ("en", "fa", "ar")}
    for line in read("words.txt").splitlines():
        key, *local = line.split("|")
        for lang, value in zip(words, local, strict=True):
            if key in words[lang] or not value.strip() or sorted(re.findall(r"\{\d\}", value)) != sorted(re.findall(r"\{\d\}", local[0])):
                raise ValueError(f"Check {key} in {lang}")
            words[lang][key] = value
    samples = {}
    for name in ("manifest", "before", "after", "dropoff", "card"):
        data = (PROJECT / "sample" / (name + ".csv")).read_text(encoding="utf-8")
        if len(list(csv.reader(data.splitlines()))) != 145:
            raise ValueError(f"Review {name} example")
        samples[name] = data
    code = read("check.js").replace("@COPY@", text(words)).replace("@SAMPLES@", text(samples))
    style = read("style.css")
    keys = ("manifest", "original", "edit", "candidate")
    fields = "".join(
        f'<div><label for="{key}" data-copy="{key}"></label>'
        f'<textarea id="{key}" rows="5" spellcheck="false" dir="ltr" autocomplete="off"'
        ' autocapitalize="off" aria-describedby="format"></textarea></div>' for key in keys)
    totals = "".join(f'<div><span data-copy="{key}"></span><strong dir="ltr" id="count{j}"></strong></div>'
                     for j, key in enumerate(keys[1:]))
    html = read("interface.in")
    for marker, body in {"JS": digest(code), "CSS": digest(style), "AREAS": fields, "TOTALS": totals,
                         "STYLE": style, "CODE": code}.items():
        if html.count("@" + marker + "@") != 1:
            raise ValueError(marker)
        html = html.replace("@" + marker + "@", body)
    return html.encode("utf-8")


if __name__ == "__main__":
    dest = HERE / NAME
    if sys.argv[1:] == ["--write"]:
        with dest.open("xb") as file:
            file.write(screen())
    elif sys.argv[1:] != [] or dest.read_bytes() != screen():
        sys.exit("Compare the tracked reader with the bundled inputs. Use --write only for a new file.")
    print("Verified", NAME)
