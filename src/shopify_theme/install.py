#!/usr/bin/env python3
"""Installs src/shopify_theme/obiimy-polish.css into the live Shopify theme (16.12.2026, «чуть улучши дизайн шопифая»): the asset
assets/obiimy-polish.css and one line in layout/theme.liquid right after base.css. Idempotent; the layout is backed up to
data/horoshop/backups/ before the first change. `python3 src/shopify_theme/install.py remove` takes the line out again
(the asset stays, unused). Needs the Shopify variables of the editor service (see README)."""
import pathlib, sys, time
HERE = pathlib.Path(__file__).resolve().parent; ROOT = HERE.parent.parent
sys.path.insert(0, str(ROOT / "shopify")); import shop
ASSET = "obiimy-polish.css"; LINE = "{{ '%s' | asset_url | stylesheet_tag }}" % ASSET
ANCHOR = "{{ 'base.css' | asset_url | stylesheet_tag }}"

def main(remove=False):
    theme = next(t for t in shop.gql("{ themes(first: 20) { nodes { id name role } } }")["themes"]["nodes"] if t["role"] == "MAIN")
    lay = shop.gql('query($id: ID!) { theme(id: $id) { files(filenames: ["layout/theme.liquid"]) { nodes { body { ... on OnlineStoreThemeFileBodyText { content } } } } } }', {"id": theme["id"]})["theme"]["files"]["nodes"][0]["body"]["content"]
    files = [] if remove else [{"filename": "assets/" + ASSET, "body": {"type": "TEXT", "value": (HERE / ASSET).read_text(encoding="utf-8")}}]
    new = lay
    if remove: new = lay.replace("\n    " + LINE, "").replace(LINE, "")
    elif LINE not in lay:
        if ANCHOR not in lay: raise SystemExit("layout/theme.liquid has no base.css line: nothing changed")
        new = lay.replace(ANCHOR, ANCHOR + "\n    " + LINE, 1)
    if new != lay:
        bk = ROOT / "data" / "horoshop" / "backups"; bk.mkdir(parents=True, exist_ok=True); (bk / ("theme.liquid-%s" % time.strftime("%Y%m%d-%H%M%S"))).write_text(lay, encoding="utf-8")
        files.append({"filename": "layout/theme.liquid", "body": {"type": "TEXT", "value": new}})
    if not files: print("nothing to change"); return
    r = shop.gql("mutation($id: ID!, $f: [OnlineStoreThemeFilesUpsertFileInput!]!) { themeFilesUpsert(themeId: $id, files: $f) { upsertedThemeFiles { filename } userErrors { field message } } }", {"id": theme["id"], "f": files})["themeFilesUpsert"]
    if r["userErrors"]: raise SystemExit("; ".join(e["message"] for e in r["userErrors"]))
    print(theme["name"], "written:", [f["filename"] for f in r["upsertedThemeFiles"]])

if __name__ == "__main__":
    main(remove=sys.argv[1:2] == ["remove"])
