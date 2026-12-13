#!/usr/bin/env python3
"""Fill the local icon library once, so fetch_icons.py builds diagrams with no network.

Usage:
  python3 seed_library.py [--only SOURCE[,SOURCE...]] [--refresh] [--list]

Sources: svgl, devicon, gilbarbara, lucide, k8s, cncf, aws, gcp, azure, tencent,
alibaba, databricks. Default: all of them.

Where it writes (override with STACK_DIAGRAM_LIBRARY):
  ~/.stack-diagram/library/blobs/    one file per icon, named sha256(source URL)
  ~/.stack-diagram/library/indexes/  the name -> icon tables (aws.json, svgl.json...)
  ~/.stack-diagram/library/manifest.json

Because a blob is keyed by the URL fetch_icons.py would request, a seeded library
answers every lookup offline, and two seeded libraries are interchangeable.

It is resumable: an icon already in the library is skipped, so re-running costs
almost nothing. --refresh rebuilds the name tables too (new products, rebrandings).

The big catalogs come as one tar.gz each instead of thousands of requests, and the
vendor packages as the single zip each vendor publishes. Archive members are read in
memory and written only to blob paths this script computes, never to a path the
archive names.

The icons stay in your library for your own diagrams. Vendor icon sets (AWS, Google
Cloud, Azure, Tencent, Databricks) allow that use but not redistribution: keep the
library out of git and out of a zip for someone else — send them this script instead.
"""
import io, json, pathlib, re, sys, tarfile, time, urllib.error

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import fetch_icons as fi

fi.ALLOW_NETWORK = True          # seeding is the one job that must reach the network

CODELOAD = "https://codeload.github.com/{repo}/tar.gz/refs/heads/{branch}"


def collect_urls(obj):
    """Every https URL inside an index, whatever shape its values have."""
    if isinstance(obj, str):
        if obj.startswith("https://"):
            yield obj
    elif isinstance(obj, dict):
        for v in obj.values():
            yield from collect_urls(v)
    elif isinstance(obj, (list, tuple, set)):
        for v in obj:
            yield from collect_urls(v)


def fetch_urls(urls, label, stats):
    """Save each URL's bytes in the library, skipping what is already there."""
    urls = list(dict.fromkeys(u for u in urls if u))
    done = fail = skip = 0
    for i, url in enumerate(urls, 1):
        if fi.blob_get(url) is not None:
            skip += 1
            continue
        try:
            fi.read(url)                      # read() saves it in the library
            done += 1
        except (urllib.error.URLError, urllib.error.HTTPError, OSError, KeyError):
            fail += 1
        if i % 50 == 0 or i == len(urls):
            print(f"  {label}: {i}/{len(urls)}  new {done}  had {skip}  missing {fail}", flush=True)
    stats[label] = {"urls": len(urls), "fetched": done, "already": skip, "missing": fail}
    return stats[label]


def tarball(url, want, timeout=300):
    """(member path without its top folder, bytes) for the members want() accepts."""
    data = fi.get(url, timeout=timeout)
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as tf:
        for m in tf.getmembers():
            if not m.isfile():
                continue
            rel = m.name.split("/", 1)[1] if "/" in m.name else m.name
            if want(rel):
                f = tf.extractfile(m)
                if f is not None:
                    yield rel, f.read()


def from_tarball(label, repo_urls, want, url_of, stats):
    """Seed a whole catalog from one archive. repo_urls are tried in order."""
    last = None
    for src in repo_urls:
        try:
            n = 0
            for rel, b in tarball(src, want):
                if len(b) >= 50:
                    fi.blob_put(url_of(rel), b)
                    n += 1
            if n:
                print(f"  {label}: {n} icons from {src.split('/')[-3]}", flush=True)
                stats[label] = {"urls": n, "fetched": n, "already": 0, "missing": 0}
                return stats[label]
            last = "the archive held no matching icon"
        except (urllib.error.URLError, urllib.error.HTTPError, OSError, tarfile.TarError) as e:
            last = e
    print(f"  {label}: FAILED ({last})")
    stats[label] = {"urls": 0, "fetched": 0, "already": 0, "missing": 0, "error": str(last)}
    return stats[label]


# ---- one seeder per source -------------------------------------------------

def seed_svgl(stats):
    return fetch_urls(collect_urls(fi.svgl_index()), "svgl", stats)


def seed_devicon(stats):
    base = "https://raw.githubusercontent.com/devicons/devicon/master/"
    return from_tarball(
        "devicon", [CODELOAD.format(repo="devicons/devicon", branch="master")],
        lambda r: r.startswith("icons/") and r.endswith("-original.svg"),
        lambda rel: base + rel, stats)


def seed_gilbarbara(stats):
    base = "https://cdn.jsdelivr.net/gh/gilbarbara/logos/"
    return from_tarball(
        "gilbarbara", [CODELOAD.format(repo="gilbarbara/logos", branch=b) for b in ("main", "master")],
        lambda r: r.startswith("logos/") and r.endswith(".svg"),
        lambda rel: base + rel, stats)


def seed_lucide(stats):
    try:
        meta = json.loads(fi.get("https://registry.npmjs.org/lucide-static/latest", timeout=60))
        tgz = meta["dist"]["tarball"]
    except (OSError, ValueError, KeyError) as e:
        print(f"  lucide: FAILED (no package metadata: {e})")
        stats["lucide"] = {"urls": 0, "fetched": 0, "already": 0, "missing": 0, "error": str(e)}
        return stats["lucide"]
    base = "https://cdn.jsdelivr.net/npm/lucide-static/"
    return from_tarball(
        "lucide", [tgz],
        lambda r: r.startswith("icons/") and r.endswith(".svg"),
        lambda rel: base + rel, stats)


def seed_k8s(stats):
    return fetch_urls([fi.K8S_ICON_BASE + rel for rel in fi.k8s_index().values()], "k8s", stats)


def seed_cncf(stats):
    urls = []
    for proj, base in fi.CNCF_PROJECTS.values():
        urls.append(f"{fi.CNCF_ICON_BASE}{proj}/icon/color/{base}-color.svg")
        urls.append(f"{fi.CNCF_ICON_BASE}{proj}/icon/white/{base}-white.svg")
    return fetch_urls(urls, "cncf", stats)


def seed_package(name, index_fn):
    """A vendor package: the zip downloads once, then every member is free."""
    def seeder(stats):
        return fetch_urls(collect_urls(index_fn()), name, stats)
    return seeder


def seed_alibaba(stats):
    index = fi.alibaba_index()      # the API answers with every icon's markup at once
    ids = {i for hits in index.values() if isinstance(hits, dict) for i in hits}
    return fetch_urls([f"{fi.ALIBABA_ICONS_API}#{i}" for i in sorted(ids)], "alibaba", stats)


SEEDERS = {
    "svgl": seed_svgl, "devicon": seed_devicon, "gilbarbara": seed_gilbarbara,
    "lucide": seed_lucide, "k8s": seed_k8s, "cncf": seed_cncf,
    "aws": seed_package("aws", lambda: fi.aws_index()),
    "gcp": seed_package("gcp", lambda: fi.gcp_index()),
    "azure": seed_package("azure", lambda: fi.azure_index()),
    "tencent": seed_package("tencent", lambda: fi.tencent_index()),
    "databricks": seed_package("databricks", lambda: fi.databricks_index()),
    "alibaba": seed_alibaba,
}
INDEX_OF = {"svgl": "svgl", "aws": "aws", "gcp": "gcp", "azure": "azure",
            "tencent": "tencent", "alibaba": "alibaba", "databricks": "databricks"}


def library_size():
    n = total = 0
    if fi.BLOBS.is_dir():
        for f in fi.BLOBS.rglob("*"):
            if f.is_file():
                n += 1
                total += f.stat().st_size
    return n, total


def main():
    argv = sys.argv[1:]
    if "--list" in argv:
        print("sources:", ", ".join(SEEDERS))
        return
    refresh = "--refresh" in argv
    if refresh:
        argv.remove("--refresh")
    only = None
    if "--only" in argv:
        i = argv.index("--only")
        only = [s.strip() for s in argv[i + 1:i + 2][0].split(",")] if argv[i + 1:i + 2] else []
        del argv[i:i + 2]
    if argv:
        print(__doc__); sys.exit(1)

    chosen = list(SEEDERS) if not only else only
    unknown = [s for s in chosen if s not in SEEDERS]
    if unknown:
        sys.exit(f"unknown source(s): {', '.join(unknown)}\nknown: {', '.join(SEEDERS)}")

    fi.BLOBS.mkdir(parents=True, exist_ok=True)
    fi.INDEXES.mkdir(parents=True, exist_ok=True)
    if refresh:
        for s in chosen:
            f = fi.INDEXES / f"{INDEX_OF.get(s, s)}.json"
            if f.is_file():
                f.unlink()
                print(f"index rebuilt: {f.name}")

    print(f"library: {fi.LIBRARY}")
    started, stats = time.time(), {}
    for s in chosen:
        print(f"[{s}]", flush=True)
        t0 = time.time()
        try:
            SEEDERS[s](stats)
        except KeyboardInterrupt:
            raise
        except BaseException as e:                       # one bad source must not stop the rest
            print(f"  {s}: FAILED ({type(e).__name__}: {e})")
            stats[s] = {"error": f"{type(e).__name__}: {e}"}
        print(f"  {s}: {time.time() - t0:.0f}s", flush=True)

    files, total = library_size()
    manifest = {"seeded": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                "library": str(fi.LIBRARY), "blobs": files, "bytes": total, "sources": stats}
    (fi.LIBRARY / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"\n{files} icons, {total / (1 << 20):.1f} MB in {fi.LIBRARY}")
    print(f"took {time.time() - started:.0f}s — fetch_icons.py now runs offline")
    broken = [s for s, v in stats.items() if v.get("error") or v.get("missing")]
    if broken:
        print("check: " + ", ".join(f"{s}({stats[s].get('error') or str(stats[s]['missing']) + ' missing'})"
                                   for s in broken))


if __name__ == "__main__":
    main()
