
import json
from pathlib import Path

import polars as pl

from project_b.config.settings import load_settings


def profile_dataset() -> dict:
    settings = load_settings()

    year = settings["dataset"]["year"]

    file_path = (
        Path(settings["paths"]["raw"])
        / f"nyc_311_{year}.parquet"
    )

    if not file_path.exists():
        raise FileNotFoundError(
            f"Dataset not found: {file_path}"
        )

    df = pl.read_parquet(file_path)

    print("\n========== DATASET OVERVIEW ==========")
    print(f"Total rows: {df.height:,}")
    print(f"Total columns: {df.width}")
    print(f"Duplicate rows: {df.is_duplicated().sum():,}")

    column_profile = []

    for column in df.columns:
        null_count = df[column].null_count()
        unique_count = df[column].n_unique()

        null_percentage = (
            null_count / df.height
        ) * 100 if df.height else 0

        profile = {
            "column": column,
            "dtype": str(df[column].dtype),
            "null_count": null_count,
            "null_percentage": round(null_percentage, 2),
            "unique_count": unique_count,
        }

        column_profile.append(profile)

    profile_df = pl.DataFrame(column_profile)

    print("\n========== COLUMN PROFILE ==========")
    print(profile_df)

    report = {
        "dataset": str(file_path),
        "total_rows": df.height,
        "total_columns": df.width,
        "duplicate_rows": int(df.is_duplicated().sum()),
        "columns": column_profile,
    }

    report_dir = Path(settings["paths"]["reports"])
    report_dir.mkdir(parents=True, exist_ok=True)

    report_path = report_dir / "initial_profile.json"

    with report_path.open("w", encoding="utf-8") as file:
        json.dump(report, file, indent=4)

    print(f"\nReport saved: {report_path}")

    return report


if __name__ == "__main__":
    profile_dataset()
