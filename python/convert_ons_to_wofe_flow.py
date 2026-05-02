r"""
=====================================================================
 PURPOSE
=====================================================================
This script takes a big ONS commuting matrix (where every cell is
"how many commuters travel between two MSOAs") and reshapes it into
the format Tom's R population pipeline expects:
a CSV where every row is an Output Area (OA) at the home end, and
every column is an MSOA at the work end.

WHY THE RESHAPE IS NEEDED
- ONS publishes flows at MSOA->MSOA resolution
  (an MSOA has ~8000 people).
- The R pipeline (pop_profile.R, pop_expander.R, pop_plans.R) wants
  flows at OA->MSOA resolution
  (an OA has ~300 people - much finer).
- This script converts the first into the second by splitting each
  MSOA's flow evenly across the OAs that sit inside that MSOA.

INPUT
- The ONS matrix file (a ZIP or a raw CSV).
  Currently this is the "Travel to work estimates using assumed
  pre-coronavirus travel behaviours" file from ONS, 2021 reference
  matrix released June 2023, MSOA11 boundaries.

OUTPUT
- OD_OAhome_MSOAwork_withinWofEonly.csv
  (~3,500 rows, ~150 columns - one per WofE destination MSOA)

USAGE EXAMPLE
    python convert_ons_to_wofe_flow.py ^
        "C:\Users\ek23960\Downloads\ons_matrix.zip" ^
        -o OD_OAhome_MSOAwork_withinWofEonly.csv

WHERE THIS FITS IN THE PIPELINE
    [Stage 1: this script]   ONS matrix  ->  OA->MSOA flow CSV
    [Stage 2: R pop_profile] Census 2011 demographic CSVs per OA
    [Stage 3: R pop_expander] Turn counts into one row per agent
    [Stage 4: R pop_plans]   Add home/work XY + activity times
    [Stage 5: R write_pop_xml] Write MATSim population XML
=====================================================================
"""

import argparse
import os
import sys
import zipfile
import tempfile

import pandas as pd
import numpy as np

# ---------------------------------------------------------------
# WEST OF ENGLAND MSOA CODES
# ---------------------------------------------------------------
# Every MSOA in the UK has a unique code like "E02002985".
# This list tells the script "only care about these MSOAs - they're
# the ones that make up Bristol, Bath & NE Somerset, S Glos, and
# N Somerset (the WECA combined authority area)".
# Anything outside this list gets thrown away when filtering the
# big national matrix.
# ---------------------------------------------------------------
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

# ---------------------------------------------------------------
# ONS Open Geography Portal lookup URL
# ---------------------------------------------------------------
# This URL downloads the official "OA -> LSOA -> MSOA -> Local Authority"
# lookup table from ONS. Every Output Area in England & Wales appears
# once with its parent zones. We use it to find which OAs sit inside
# each MSOA, so we can split the MSOA-level flows down to OAs.
# Cached locally after first download to avoid repeat fetches.
# ---------------------------------------------------------------
OA_MSOA_LOOKUP_URL = (
    "https://open-geography-portalx-ons.hub.arcgis.com/api/download/v1/"
    "items/d382604321554ed49cc15dbc1edb3de3/csv?layers=0"
)


def load_ons_matrix(path: str) -> pd.DataFrame:
    """
    STEP 1: Read the ONS matrix file from disk into a pandas DataFrame.

    The ONS file can be either a .zip (containing a CSV inside) or
    a raw .csv. The CSV's first column holds the origin MSOA codes
    (used as the row index), the rest of the columns are destination
    MSOA codes, and every cell is the number of commuters from row
    to column.

    Returns a square-ish DataFrame: rows = origin MSOAs, columns =
    destination MSOAs.
    """
    if path.endswith(".zip"):
        # ONS often ships the matrix inside a ZIP - read the first CSV
        # entry without unpacking to disk.
        with zipfile.ZipFile(path) as zf:
            csv_names = [n for n in zf.namelist() if n.endswith(".csv")]
            if not csv_names:
                sys.exit("No CSV found inside the ZIP file.")
            print(f"Reading {csv_names[0]} from ZIP...")
            with zf.open(csv_names[0]) as f:
                # index_col=0 -> use the first column as row labels
                # (the origin MSOA codes).
                df = pd.read_csv(f, index_col=0)
    else:
        print(f"Reading {path}...")
        df = pd.read_csv(path, index_col=0)

    print(f"  ONS matrix: {df.shape[0]} origin MSOAs x {df.shape[1]} destination MSOAs")
    return df


def download_oa_msoa_lookup(cache_path: str = None) -> pd.DataFrame:
    """
    STEP 2: Get the OA -> MSOA lookup table from ONS.

    First time this runs it downloads ~15 MB from the ONS Open
    Geography Portal and caches it locally. On subsequent runs it
    just reads the cache. Each row in the lookup is one OA with
    columns telling you which LSOA, MSOA, and Local Authority it
    belongs to.
    """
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
    """
    HELPER: Different ONS lookup releases use slightly different
    column names ("OA11CD", "OA21CD", "oa_2011_cd" etc.). This
    function looks at what columns exist and picks the right two -
    one for the OA code, one for the MSOA code - so the rest of
    the script doesn't have to care about which version we got.
    """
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
    """
    MAIN PIPELINE - takes the ONS national MSOA matrix and turns it
    into the WECA OA-level flow file. Runs in 7 numbered sub-steps.
    """

    # ---- Sub-step 1 -------------------------------------------------
    # Read the big ONS matrix off disk into memory.
    ons = load_ons_matrix(ons_path)

    # ---- Sub-step 2 -------------------------------------------------
    # The ONS matrix covers all of England & Wales (~7,000 MSOAs).
    # We only care about the ~150 MSOAs in WECA, so figure out which
    # of our WOFE_MSOAS list actually appear in the ONS data.
    # (Some may be missing if the file uses slightly different
    # boundary versions, e.g. newer MSOAs created after 2011.)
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

    # ---- Sub-step 3 -------------------------------------------------
    # Slice the big national matrix down to just WECA.
    # `wofe_matrix` is now ~150 x 150 instead of ~7000 x 7000.
    wofe_matrix = ons.loc[available_orig, available_dest].copy()
    print(f"  WofE sub-matrix: {wofe_matrix.shape[0]} x {wofe_matrix.shape[1]}")

    # ---- Sub-step 4 -------------------------------------------------
    # Load the OA -> MSOA lookup so we know which Output Areas live
    # inside each MSOA. After this, `wofe_lookup` has one row per OA
    # in WECA with its parent MSOA code.
    cache = lookup_path or os.path.join(os.path.dirname(output_path) or ".", "oa_msoa_lookup_cache.csv")
    lookup = download_oa_msoa_lookup(cache if not lookup_path else lookup_path)
    oa_col, msoa_col = find_lookup_columns(lookup)
    print(f"  Using columns: OA={oa_col}, MSOA={msoa_col}")

    # Keep only OAs whose parent MSOA is in WECA
    wofe_lookup = lookup[lookup[msoa_col].isin(available_orig)][[oa_col, msoa_col]].copy()
    wofe_lookup = wofe_lookup.drop_duplicates()
    print(f"  Found {len(wofe_lookup)} Output Areas in WofE MSOAs")

    if len(wofe_lookup) == 0:
        sys.exit("No OAs found for WofE MSOAs. Check the lookup file format.")

    # ---- Sub-step 5 -------------------------------------------------
    # For each MSOA, count how many OAs sit inside it.
    # Example: MSOA E02002985 -> contains 5 OAs.
    # We need this so when we split flows we divide by the right
    # number of pieces.
    oa_counts = wofe_lookup.groupby(msoa_col)[oa_col].count().rename("n_oas")

    # ---- Sub-step 6 -------------------------------------------------
    # THE ACTUAL DOWNSCALING.
    # For every OA in WECA:
    #   1. Find its parent MSOA's row in the matrix
    #      (e.g. "100 commuters from MSOA A to MSOA B")
    #   2. Divide that row by the number of OAs inside its parent
    #      MSOA (so each OA inherits a fair share)
    #   3. Round to integers
    # The assumption is that flows are evenly distributed among the
    # OAs inside an MSOA - which is rough, but the best you can do
    # without finer-grained data.
    rows = []
    for _, row in wofe_lookup.iterrows():
        oa = row[oa_col]
        msoa = row[msoa_col]
        n_oas = oa_counts[msoa]

        if msoa in wofe_matrix.index:
            msoa_flows = wofe_matrix.loc[msoa]            # this MSOA's flow row
            oa_flows = np.round(msoa_flows / n_oas).astype(int)  # split evenly
            oa_row = {"OA": oa}
            for dest_msoa in available_dest:
                oa_row[dest_msoa] = oa_flows[dest_msoa]
            rows.append(oa_row)

    result = pd.DataFrame(rows)
    result = result.sort_values("OA").reset_index(drop=True)

    # ---- Sub-step 7 -------------------------------------------------
    # Save the result. The output is what the R pipeline reads:
    # OD_OAhome_MSOAwork_withinWofEonly.csv
    result.to_csv(output_path, index=False)
    print(f"\nDone! Saved {len(result)} OA rows x {len(available_dest)} destination MSOAs")
    print(f"Output: {output_path}")

    # Print quick stats so we can sanity-check the output didn't
    # come out empty or zero-filled.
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
