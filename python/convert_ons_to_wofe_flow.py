r"""
Convert ONS Travel-to-Work MSOA matrix to OA-home -> MSOA-work flow file
for Tom's matsim_wofe population generation pipeline.

Input:  ONS MSOA-to-MSOA commuting matrix (wide format, ~7201 x 7202)
Output: OA-to-MSOA flow CSV matching the format of
        csv/flow/OD_OAhome_MSOAwork_withinWofEonly.csv

Usage:
    python convert_ons_to_wofe_flow.py <ons_zip_or_csv> -o <output_csv>

Example:
    python convert_ons_to_wofe_flow.py ^
        "C:\Users\ek23960\Downloads\ons_matrix.zip" ^
        -o OD_OAhome_MSOAwork_withinWofEonly.csv
"""

import argparse
import os
import sys
import zipfile
import tempfile

import pandas as pd
import numpy as np

# West of England MSOA codes (from Tom's existing flow file)
WOFE_MSOAS = [
    "E02002985", "E02002986", "E02002987", "E02002988", "E02002989",
    "E02002990", "E02002991", "E02002992", "E02002993", "E02002994",
    "E02002995", "E02002996", "E02002997", "E02002998", "E02002999",
    "E02003000", "E02003001", "E02003002", "E02003003", "E02003004",
    "E02003005", "E02003006", "E02003007", "E02003008", "E02003009",
    "E02003010", "E02003011", "E02003012", "E02003013", "E02003014",
    "E02003015", "E02003016", "E02003017", "E02003018", "E02003019",
    "E02003020", "E02003021", "E02003022", "E02003023", "E02003024",
    "E02003025", "E02003026", "E02003027", "E02003028", "E02003029",
    "E02003030", "E02003031", "E02003032", "E02003033", "E02003034",
    "E02003036", "E02003037", "E02003038", "E02003039", "E02003040",
    "E02003041", "E02003043", "E02003044", "E02003045", "E02003046",
    "E02003047", "E02003048", "E02003049", "E02003050", "E02003051",
    "E02003052", "E02003053", "E02003054", "E02003055", "E02003056",
    "E02003057", "E02003058", "E02003059", "E02003060", "E02003061",
    "E02003062", "E02003063", "E02003064",
    "E02006887", "E02006888", "E02006889", "E02006890",  # newer Bristol MSOAs
    "E02003065", "E02003066", "E02003067", "E02003068", "E02003069",
    "E02003070", "E02003071", "E02003072", "E02003073", "E02003074",
    "E02003075", "E02003076", "E02003077", "E02003078", "E02003079",
    "E02003080", "E02003081", "E02003082", "E02003084", "E02003085",
    "E02003086", "E02003087", "E02003088", "E02003089",
    "E02006845", "E02006846",  # newer S.Glos MSOAs
    "E02003090", "E02003091", "E02003092", "E02003093", "E02003094",
    "E02003095", "E02003096", "E02003097", "E02003098", "E02003099",
    "E02003100", "E02003101", "E02003102", "E02003103", "E02003104",
    "E02003105", "E02003106", "E02003107", "E02003108", "E02003109",
    "E02003110", "E02003111", "E02003112", "E02003113", "E02003114",
    "E02003115", "E02003116", "E02003117", "E02003118", "E02003119",
    "E02003120", "E02003121",
]

# ONS Open Geography lookup URL
OA_MSOA_LOOKUP_URL = (
    "https://open-geography-portalx-ons.hub.arcgis.com/api/download/v1/"
    "items/d382604321554ed49cc15dbc1edb3de3/csv?layers=0"
)


def load_ons_matrix(path: str) -> pd.DataFrame:
    """Load ONS MSOA-to-MSOA matrix from ZIP or CSV."""
    if path.endswith(".zip"):
        with zipfile.ZipFile(path) as zf:
            csv_names = [n for n in zf.namelist() if n.endswith(".csv")]
            if not csv_names:
                sys.exit("No CSV found inside the ZIP file.")
            print(f"Reading {csv_names[0]} from ZIP...")
            with zf.open(csv_names[0]) as f:
                df = pd.read_csv(f, index_col=0)
    else:
        print(f"Reading {path}...")
        df = pd.read_csv(path, index_col=0)

    print(f"  ONS matrix: {df.shape[0]} origin MSOAs x {df.shape[1]} destination MSOAs")
    return df


def download_oa_msoa_lookup(cache_path: str = None) -> pd.DataFrame:
    """Download or load cached OA-to-MSOA lookup from ONS."""
    if cache_path and os.path.exists(cache_path):
        print(f"Loading cached OA-MSOA lookup from {cache_path}...")
        return pd.read_csv(cache_path)

    print("Downloading OA-to-MSOA lookup from ONS Open Geography Portal...")
    print("  (this is ~15 MB, may take a minute)")
    try:
        lookup = pd.read_csv(OA_MSOA_LOOKUP_URL)
    except Exception as e:
        print(f"\n  ERROR: Could not download lookup automatically: {e}")
        print("\n  Please download manually from:")
        print("  https://www.data.gov.uk/dataset/d54db05f-cee0-4436-98fc-6a2e2ea7ab41/")
        print("  Save as 'oa_msoa_lookup.csv' in the same folder and re-run with:")
        print("    --lookup oa_msoa_lookup.csv")
        sys.exit(1)

    if cache_path:
        lookup.to_csv(cache_path, index=False)
        print(f"  Cached lookup to {cache_path}")

    return lookup


def find_lookup_columns(lookup: pd.DataFrame) -> tuple:
    """Find the OA and MSOA column names in the lookup (handles different versions)."""
    cols = lookup.columns.tolist()

    oa_col = None
    msoa_col = None
    for c in cols:
        cl = c.lower()
        if "oa11cd" in cl and "lsoa" not in cl and "msoa" not in cl:
            oa_col = c
        elif "msoa11cd" in cl:
            msoa_col = c

    if not oa_col or not msoa_col:
        # fallback: try positional
        for c in cols:
            if c.startswith("E00") or (oa_col is None and "OA" in c.upper()):
                oa_col = c
                break
        for c in cols:
            if "MSOA" in c.upper() and "CD" in c.upper() and "NM" not in c.upper():
                msoa_col = c
                break

    if not oa_col or not msoa_col:
        print(f"  Available columns: {cols[:10]}...")
        sys.exit(f"Could not identify OA and MSOA columns in lookup. Columns: {cols}")

    return oa_col, msoa_col


def convert(ons_path: str, output_path: str, lookup_path: str = None):
    """Main conversion: ONS MSOA matrix -> OA-home to MSOA-work flow file."""

    # 1. Load ONS matrix
    ons = load_ons_matrix(ons_path)

    # 2. Check which WofE MSOAs exist in the ONS matrix
    available_dest = [m for m in WOFE_MSOAS if m in ons.columns]
    available_orig = [m for m in WOFE_MSOAS if m in ons.index]
    missing_dest = set(WOFE_MSOAS) - set(available_dest)
    missing_orig = set(WOFE_MSOAS) - set(available_orig)

    if missing_dest:
        print(f"\n  Note: {len(missing_dest)} WofE MSOAs not found as destinations in ONS data:")
        print(f"    {sorted(missing_dest)}")
        print("  These are likely newer MSOAs (post-2011 boundary changes).")
        print("  They will be excluded from the output.\n")

    if missing_orig:
        print(f"  Note: {len(missing_orig)} WofE MSOAs not found as origins in ONS data.")

    print(f"  Matched {len(available_orig)} origin MSOAs, {len(available_dest)} destination MSOAs")

    # 3. Filter to WofE origins and destinations
    wofe_matrix = ons.loc[available_orig, available_dest].copy()
    print(f"  WofE sub-matrix: {wofe_matrix.shape[0]} x {wofe_matrix.shape[1]}")

    # 4. Load OA-to-MSOA lookup
    cache = lookup_path or os.path.join(os.path.dirname(output_path) or ".", "oa_msoa_lookup_cache.csv")
    lookup = download_oa_msoa_lookup(cache if not lookup_path else lookup_path)
    oa_col, msoa_col = find_lookup_columns(lookup)
    print(f"  Using columns: OA={oa_col}, MSOA={msoa_col}")

    # Filter lookup to WofE MSOAs only
    wofe_lookup = lookup[lookup[msoa_col].isin(available_orig)][[oa_col, msoa_col]].copy()
    wofe_lookup = wofe_lookup.drop_duplicates()
    print(f"  Found {len(wofe_lookup)} Output Areas in WofE MSOAs")

    if len(wofe_lookup) == 0:
        sys.exit("No OAs found for WofE MSOAs. Check the lookup file format.")

    # 5. Count OAs per MSOA (for proportional distribution)
    oa_counts = wofe_lookup.groupby(msoa_col)[oa_col].count().rename("n_oas")

    # 6. Distribute MSOA flows to OA level
    # For each OA, its flow to each destination MSOA = parent MSOA's flow / number of OAs in that MSOA
    rows = []
    for _, row in wofe_lookup.iterrows():
        oa = row[oa_col]
        msoa = row[msoa_col]
        n_oas = oa_counts[msoa]

        if msoa in wofe_matrix.index:
            msoa_flows = wofe_matrix.loc[msoa]
            oa_flows = np.round(msoa_flows / n_oas).astype(int)
            oa_row = {"OA": oa}
            for dest_msoa in available_dest:
                oa_row[dest_msoa] = oa_flows[dest_msoa]
            rows.append(oa_row)

    result = pd.DataFrame(rows)
    result = result.sort_values("OA").reset_index(drop=True)

    # 7. Save
    result.to_csv(output_path, index=False)
    print(f"\nDone! Saved {len(result)} OA rows x {len(available_dest)} destination MSOAs")
    print(f"Output: {output_path}")

    # Summary stats
    total_flows = result[available_dest].sum().sum()
    nonzero_cells = (result[available_dest] > 0).sum().sum()
    print(f"  Total commuter flows: {total_flows:,.0f}")
    print(f"  Non-zero OD pairs: {nonzero_cells:,}")


def main():
    parser = argparse.ArgumentParser(
        description="Convert ONS MSOA travel-to-work matrix to OA-level WofE flow file"
    )
    parser.add_argument(
        "ons_file",
        help="Path to ONS MSOA matrix (ZIP or CSV)",
    )
    parser.add_argument(
        "-o", "--output",
        default="OD_OAhome_MSOAwork_withinWofEonly.csv",
        help="Output CSV path (default: OD_OAhome_MSOAwork_withinWofEonly.csv)",
    )
    parser.add_argument(
        "--lookup",
        default=None,
        help="Path to OA-to-MSOA lookup CSV (downloaded automatically if not provided)",
    )
    args = parser.parse_args()

    convert(args.ons_file, args.output, args.lookup)


if __name__ == "__main__":
    main()
