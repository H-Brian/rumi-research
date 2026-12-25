"""Reconstruct the file selection using only pinned public inventories."""

import json
from urllib.request import urlopen

from fetch import fetch, refs, root


def rank(item):
    return item["size"], item["path"]


def inventory(repo, rev):
    url = f"https://huggingface.co/api/datasets/{repo}/revision/{rev}?blobs=true"
    with urlopen(url, timeout=90) as response:
        obj = json.load(response)
    assert (obj["id"], obj["sha"]) == (repo, rev)
    return {f["rfilename"]: f for f in obj["siblings"]}


def run():
    root.mkdir(exist_ok=True)
    sources = {(x["repo"], x["revision"]) for x in refs["files"]}
    assert len(sources) == 8
    reconstructed = []
    metadata = []
    for repo, rev in sorted(sources):
        listing = inventory(repo, rev)
        base = {"repo": repo, "revision": rev}
        if not repo.startswith("Onol/"):
            candidates = [
                {**base, "path": name, "size": f["size"], "sha256": f["lfs"]["sha256"]}
                for name, f in listing.items()
                if name.endswith(".mcap") and f["size"] < 600_000_000
            ]
            chosen = sorted(candidates, key=rank)[:3]
        else:
            docs = [d for d in refs["manifests"] if d["repo"] == repo]
            assert {d["path"] for d in docs} == {
                k for k in listing if k.endswith("nero_archive_manifest.json")
            }
            candidates = []
            for doc in docs:
                assert doc["revision"] == rev
                obj = json.loads(fetch(doc).read_bytes())
                files = obj["files"]
                for ep in obj["summary"]["episodes"]:
                    if ep["discarded"] or not ep["usable_for_training"]:
                        continue
                    prefix = f"{obj['prefix']}/raw/{ep['path']}/"
                    assert ".trash" not in prefix
                    (path,) = [
                        k for k in files if k.startswith(prefix) and k.endswith(".mcap")
                    ]
                    rec = {
                        **base,
                        "path": path,
                        "size": files[path]["size"],
                        "sha256": files[path]["sha256"],
                    }
                    name = prefix + "metadata.json"
                    metadata.append(
                        {
                            **base,
                            "path": name,
                            "sha256": files[name]["sha256"],
                            "recording": rec,
                        }
                    )
                    if rec["size"] <= 850_000_000:
                        candidates.append(rec)
            chosen = [min(candidates, key=rank)]
        print(
            repo,
            len(candidates),
            "eligible by size,",
            len(chosen),
            "selected",
            flush=True,
        )
        reconstructed.extend(chosen)

    def order(x):
        return x["repo"], x["path"]

    for actual, key in [(reconstructed, "files"), (metadata, "metadata")]:
        assert sorted(actual, key=order) == sorted(refs[key], key=order)
        print(len(actual), key, "matched")


if __name__ == "__main__":
    run()
