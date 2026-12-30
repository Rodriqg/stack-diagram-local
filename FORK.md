# Local fork — offline icon library

Fork of [`caru-ini/stack-diagram`](https://github.com/caru-ini/stack-diagram)
(upstream commit `7165b892bfabc6541da626d64e2821d6e007f971`, MIT). Upstream code and
its LICENSE are kept; this file records what changed and why.

## Changes

1. **Local icon library, offline by default.** Upstream downloaded every logo at
   diagram time. `scripts/seed_library.py` (new) fills
   `~/.stack-diagram/library` once, and `fetch_icons.py` reads icons from there.
   With a seeded library the network is off by default: building a diagram makes
   no requests. `--allow-network` fetches a miss and saves it; `--offline`
   forbids that. `STACK_DIAGRAM_LIBRARY` moves the library.

   Blobs are keyed by `sha256(source URL)`, so any two seeded libraries are
   interchangeable, and the vendor name tables (AWS, GCP, Azure, Tencent,
   Alibaba, Databricks, svgl) are cached as JSON under `library/indexes/` —
   those tables, not the downloads, are the hard part of upstream's code and are
   reused unchanged.

2. **`scripts/share.py` deleted**, with Step 7 of `SKILL.md`. Upstream could post
   a rendered diagram, a display name and an optional GitHub login to a public
   gallery. Nothing in this fork sends anything anywhere.

3. **`name=URL` is restricted** to `https` and never a local or private address
   (no `file://`, no `localhost`, no RFC-1918 or cloud metadata host). Upstream
   passed any string straight to `urllib`.

4. **`description` of `SKILL.md` translated to Spanish**, same triggers.

## Not changed

Every drawing rule, the vendor name tables and aliases, `build.py`,
`render_png.py`, `assets/` and the geometry/TSX references are upstream's.

## Keep the library out of git

`library/` is personal. AWS, Google Cloud, Azure, Tencent and Databricks allow
their icon sets in your own diagrams but not redistribution, and it is tens of MB
of binaries. To share this skill, share this repo: the other person runs
`seed_library.py` and gets every logo, including for technologies you never used.
