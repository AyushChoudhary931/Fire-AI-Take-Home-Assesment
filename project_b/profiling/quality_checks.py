
import json
from pathlib import Path

import polars as pl

from project_b.config.settings import load_settings


def run_quality_checks() -> dict:
    settings = load_settings()

    year = settings["dataset"]["year"]
    path = Path(settings["paths"]["raw"]) / f"nyc_311_{year}.parquet"

    df = pl.read_parquet(path)

    # Convert raw values without modifying the original dataset
    df = df.with_columns(
        pl.col("created_date")
        .str.to_datetime(strict=False)
        .alias("created_ts"),

        pl.col("closed_date")
        .str.to_datetime(strict=False)
        .alias("closed_ts"),

        pl.col("latitude")
        .cast(pl.Float64, strict=False)
        .alias("lat"),

        pl.col("longitude")
        .cast(pl.Float64, strict=False)
        .alias("lon"),
    )

    checks = {
        "duplicate_primary_keys": (
            df.height - df["unique_key"].n_unique()
        ),

        "invalid_created_dates": df.filter(
            pl.col("created_date").is_not_null()
            & pl.col("created_ts").is_null()
        ).height,

        "invalid_closed_dates": df.filter(
            pl.col("closed_date").is_not_null()
            & pl.col("closed_ts").is_null()
        ).height,

        "closed_before_created": df.filter(
            pl.col("closed_ts") < pl.col("created_ts")
        ).height,

        "missing_agency": df.filter(
            pl.col("agency").is_null()
            | (pl.col("agency").str.strip_chars() == "")
        ).height,

        "invalid_latitude": df.filter(
            (pl.col("lat") < -90)
            | (pl.col("lat") > 90)
        ).height,

        "invalid_longitude": df.filter(
            (pl.col("lon") < -180)
            | (pl.col("lon") > 180)
        ).height,

        "incomplete_coordinate_pair": df.filter(
            pl.col("latitude").is_null()
            != pl.col("longitude").is_null()
        ).height,

        "possible_swapped_coordinates": df.filter(
            (pl.col("lat") >= -80)
            & (pl.col("lat") <= -70)
            & (pl.col("lon") >= 40)
            & (pl.col("lon") <= 41)
        ).height,

        "invalid_zip_format": df.filter(
            pl.col("incident_zip").is_not_null()
            & ~pl.col("incident_zip").str.contains(r"^\d{5}$")
        ).height,

        "closed_status_without_closed_date": df.filter(
            (pl.col("status").str.to_lowercase() == "closed")
            & pl.col("closed_date").is_null()
        ).height,
    }

    print("\n========== DATA QUALITY REPORT ==========")

    for name, count in checks.items():
        percentage = count / df.height * 100 if df.height else 0

        print(
            f"{name:<40} "
            f"{count:>7,} ({percentage:.2f}%)"
        )

    report_dir = Path(settings["paths"]["reports"])
    report_dir.mkdir(parents=True, exist_ok=True)

    report = {
        "dataset": str(path),
        "total_records": df.height,
        "quality_checks": checks,
    }

    report_path = report_dir / "quality_report.json"

    with report_path.open("w", encoding="utf-8") as file:
        json.dump(report, file, indent=4)

    print(f"\nReport saved: {report_path}")

    return report


if __name__ == "__main__":
    run_quality_checks()
