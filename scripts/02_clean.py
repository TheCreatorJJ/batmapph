from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw" / "occur.csv"
OUT = ROOT / "data" / "processed"
OUT.mkdir(parents=True, exist_ok=True)

if not RAW.exists():
    raise FileNotFoundError(f"Could not find raw input file: {RAW}")


def load_occurrences(path: Path) -> pd.DataFrame:
    try:
        frame = pd.read_csv(path, sep=None, engine="python", on_bad_lines="skip")
    except Exception:
        frame = pd.read_csv(path, sep=",", low_memory=False, on_bad_lines="skip")

    if frame.shape[1] == 1 and "\t" in str(frame.columns[0]):
        frame = pd.read_csv(path, sep="\t", low_memory=False, on_bad_lines="skip")
    return frame


df = load_occurrences(RAW)
n0 = len(df)
log = [("start", n0)]

empty = df.columns[df.isna().all()].tolist()
df = df.drop(columns=empty)

status = df["occurrenceStatus"].astype("string").str.upper()
df = df[status.isin(["PRESENT", "DETECTED"]) | status.isna()]
log.append(("status present/detected", len(df)))

df = df.dropna(subset=["decimalLatitude", "decimalLongitude", "species"])
log.append(("has coords + species", len(df)))

df = df.drop_duplicates(subset=["gbifID"])
log.append(("dedupe by gbifID", len(df)))

df["stateProvince"] = (
    df["stateProvince"]
    .fillna("Unknown")
    .replace({"Cotabato (North Cotabato)": "Cotabato"})
)
df["year"] = pd.to_numeric(df["year"], errors="coerce").astype("Int64")

keep = [
    "gbifID",
    "family",
    "genus",
    "species",
    "scientificName",
    "stateProvince",
    "decimalLatitude",
    "decimalLongitude",
    "year",
    "basisOfRecord",
    "datasetKey",
]
df = df[[c for c in keep if c in df.columns]]

df.to_csv(OUT / "bats_clean.csv", index=False)

print("\nStep log:")
for step, n in log:
    print(f"  {step}: {n}")
print(f"\nRows: {n0} -> {len(df)}")
print("Species:", df["species"].nunique())
print("Datasets:", df["datasetKey"].nunique())
print("\nFewest records:")
print(df["species"].value_counts().tail(10))
print(
    "\nExact repeats (species+point+year):",
    df.duplicated(subset=["species", "decimalLatitude", "decimalLongitude", "year"]).sum(),
)