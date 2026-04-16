#!/usr/bin/env python
"""
Merge existing UMAP + energy-diff data with MMD per-concept statistics.
Produces trimmed JSON files for the web explorer (~2MB each instead of ~18MB).
"""

import json
import os
import sys

REPO_ROOT = os.path.join(os.path.dirname(__file__), "..")
DATA_DIR = os.path.join(REPO_ROOT, "data")
OUT_DIR = os.path.join(os.path.dirname(__file__), "data")
MMD_RESULTS = os.path.join(OUT_DIR, "results.json")

MODEL_SOURCES = {
    "SD15": "sample10k_SD15/diff_data_website_sample10k_SD15__enriched.json",
    "SD15_DPO": "sample10k_SD15_DPO/diff_data_website_sample10k_SD15_DPO__enriched.json",
    "SD21": "sample10k_SD21/diff_data_website_sample10k_SD21__enriched.json",
    "kandinsky": "sample10k_kandinsky/diff_data_website_sample10k_kandinsky__enriched.json",
    "pixart": "sample10k_pixart/diff_data_website_sample10k_pixart__enriched.json",
}


def build_mmd_lookup(mmd_results):
    """Build concept_id -> stats dict from MMD results for quick lookup."""
    lookup = {}
    for r in mmd_results:
        model = r["model"]
        lookup[model] = {"mmd": {}, "or": {}}
        for c in r["mmd_two_part"]["top_concepts"]:
            lookup[model]["mmd"][c["concept_id"]] = c
        for c in r["odds_ratio"]["top_concepts"]:
            lookup[model]["or"][c["concept_id"]] = c
    return lookup


def prepare_model(model_name, source_path, mmd_lookup, mmd_global):
    """Load enriched data, trim it, merge MMD stats, write output."""
    print(f"  Loading {source_path}...")
    with open(source_path) as f:
        raw = json.load(f)

    n = len(raw["umap_x"])
    mmd_concepts = mmd_lookup.get(model_name, {}).get("mmd", {})
    or_concepts = mmd_lookup.get(model_name, {}).get("or", {})

    mmd_contrib = [0.0] * n
    mmd_t_occ = [0.0] * n
    mmd_odds_ratio = [1.0] * n
    or_z2 = [0.0] * n
    or_delta_p = [0.0] * n

    for cid, stats in mmd_concepts.items():
        if cid < n:
            mmd_contrib[cid] = stats.get("contrib", 0)
            mmd_t_occ[cid] = stats.get("t_occ", 0)
            mmd_odds_ratio[cid] = stats.get("odds_ratio", 1)

    for cid, stats in or_concepts.items():
        if cid < n:
            or_z2[cid] = stats.get("z2", 0)
            or_delta_p[cid] = stats.get("delta_p", 0)
            if cid not in mmd_concepts:
                mmd_odds_ratio[cid] = stats.get("odds_ratio", 1)

    out = {
        "model": model_name,
        "set1": "original",
        "set2": "ai",
        "n": n,
        "p_global_mmd": mmd_global[model_name]["mmd"],
        "p_global_or": mmd_global[model_name]["or"],
        "umap_x": raw["umap_x"],
        "umap_y": raw["umap_y"],
        "energy_diff": raw["energy_diff"],
        "relative_energy_diff": raw["relative_energy_diff"],
        "nb_fire": raw.get("nb_fire", [0] * n),
        "top_original_image": raw.get("top_original_image", [""] * n),
        "top_ai_image": raw.get("top_ai_image", [""] * n),
        "mmd_contrib": mmd_contrib,
        "mmd_t_occ": mmd_t_occ,
        "mmd_odds_ratio": mmd_odds_ratio,
        "or_z2": or_z2,
        "or_delta_p": or_delta_p,
    }

    out_path = os.path.join(OUT_DIR, f"{model_name}.json")
    with open(out_path, "w") as f:
        json.dump(out, f)
    size_mb = os.path.getsize(out_path) / 1e6
    print(f"  Wrote {out_path} ({size_mb:.1f} MB)")


def main():
    with open(MMD_RESULTS) as f:
        mmd_results = json.load(f)

    mmd_lookup = build_mmd_lookup(mmd_results)
    mmd_global = {}
    for r in mmd_results:
        mmd_global[r["model"]] = {
            "mmd": r["mmd_two_part"]["p_global"],
            "or": r["odds_ratio"]["p_global"],
        }

    index_datasets = []

    for model_name, rel_path in MODEL_SOURCES.items():
        source_path = os.path.join(DATA_DIR, rel_path)
        if not os.path.exists(source_path):
            print(f"  [SKIP] {model_name}: {source_path} not found")
            continue
        print(f"Processing {model_name}...")
        prepare_model(model_name, source_path, mmd_lookup, mmd_global)
        index_datasets.append({
            "id": model_name,
            "label": model_name.replace("SD15_DPO", "SD 1.5 DPO")
                               .replace("SD15", "SD 1.5")
                               .replace("SD21", "SD 2.1")
                               .replace("kandinsky", "Kandinsky")
                               .replace("pixart", "PixArt"),
            "file": f"{model_name}.json",
        })

    index_path = os.path.join(OUT_DIR, "index.json")
    with open(index_path, "w") as f:
        json.dump({"datasets": index_datasets}, f, indent=2)
    print(f"Wrote {index_path}")
    print("Done!")


if __name__ == "__main__":
    main()
