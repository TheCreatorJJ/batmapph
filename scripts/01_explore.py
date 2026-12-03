# %% Load
from pathlib import Path
import pandas as pd
import plotly.express as px

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw" / "occur.csv"
FIG = ROOT / "reports" / "figures"
FIG.mkdir(parents=True, exist_ok=True)

if not RAW.exists():
    raise FileNotFoundError(f"Could not find occurrence file at: {RAW}")


def load_occurrences(path: Path) -> pd.DataFrame:
    """Load delimited occurrence data, auto-detecting separator when needed."""
    try:
        frame = pd.read_csv(path, sep=None, engine="python", on_bad_lines="skip")
    except Exception:
        frame = pd.read_csv(path, sep=",", low_memory=False, on_bad_lines="skip")

    # Fallback if a tab-separated file was parsed as a single column
    if frame.shape[1] == 1 and "\t" in str(frame.columns[0]):
        frame = pd.read_csv(path, sep="\t", low_memory=False, on_bad_lines="skip")
    return frame


df = load_occurrences(RAW)
print("Shape:", df.shape)
print("Columns:", df.columns.tolist())


def has_col(name: str) -> bool:
    return name in df.columns


# %% Basic counts
print("\nUnique species:", df["species"].nunique(dropna=True) if has_col("species") else "n/a")

summary_cols = ["family", "basisOfRecord", "datasetName", "stateProvince", "iucnRedListCategory"]
for column in summary_cols:
    if has_col(column):
        print(f"\n--- {column} ---")
        print(df[column].value_counts(dropna=False).head(15))


# %% Missing data
print("\nShare of missing values (top 15):")
print(df.isna().mean().sort_values(ascending=False).head(15).round(3))


# %% Coordinates
if has_col("decimalLatitude") and has_col("decimalLongitude"):
    geo = df.dropna(subset=["decimalLatitude", "decimalLongitude"]).copy()
    geo["decimalLatitude"] = pd.to_numeric(geo["decimalLatitude"], errors="coerce")
    geo["decimalLongitude"] = pd.to_numeric(geo["decimalLongitude"], errors="coerce")
    geo = geo.dropna(subset=["decimalLatitude", "decimalLongitude"])

    print(
        f"\nRecords with valid coordinates: {len(geo)} of {len(df)} "
        f"({len(geo) / len(df):.1%})" if len(df) else "\nRecords: 0"
    )
    outside_ph = geo[
        (geo["decimalLatitude"] < 4)
        | (geo["decimalLatitude"] > 22)
        | (geo["decimalLongitude"] < 116)
        | (geo["decimalLongitude"] > 128)
    ]
    print("Points outside rough Philippine bounds:", len(outside_ph))
else:
    geo = df.iloc[0:0].copy()


# %% Years
if has_col("year"):
    years = pd.to_numeric(df["year"], errors="coerce")
    print("\nYear range:", years.min(), "to", years.max())
    print("Records with no year:", int(years.isna().sum()))

    yearly = years.dropna().astype(int).value_counts().sort_index()
    if not yearly.empty:
        fig_year = px.bar(
            x=yearly.index,
            y=yearly.values,
            labels={"x": "Year", "y": "Records"},
            title="Bat records by year",
        )
        fig_year.write_html(FIG / "records_by_year.html")


# %% Top species chart
if has_col("species"):
    top_species = df["species"].dropna().value_counts().head(20).sort_values()
    if not top_species.empty:
        fig_species = px.bar(
            x=top_species.values,
            y=top_species.index,
            orientation="h",
            labels={"x": "Records", "y": "Species"},
            title="Top 20 species by record count",
        )
        fig_species.write_html(FIG / "top_species.html")


# %% Map
MAX_MAP_POINTS = 25_000
if not geo.empty:
    plot_geo = geo
    map_title = "Philippine bat records"
    if len(geo) > MAX_MAP_POINTS:
        plot_geo = geo.sample(n=MAX_MAP_POINTS, random_state=42)
        map_title = f"Philippine bat records (sample of {MAX_MAP_POINTS:,})"

    fig_map = px.scatter_map(
        plot_geo,
        lat="decimalLatitude",
        lon="decimalLongitude",
        color="family" if has_col("family") else None,
        hover_name="species" if has_col("species") else None,
        zoom=4.5,
        title=map_title,
    )
    fig_map.write_html(FIG / "map.html")

print("\nSaved charts to", FIG)