
from pathlib import Path

import polars as pl
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from project_b.config.settings import load_settings


COLUMNS = [
    "unique_key",
    "created_date",
    "closed_date",
    "agency",
    "complaint_type",
    "descriptor",
    "status",
    "resolution_description",
    "incident_zip",
    "borough",
    "latitude",
    "longitude",
]


def download_data() -> Path:
    settings = load_settings()
    dataset = settings["dataset"]

    year = int(dataset["year"])
    sample_size = int(dataset["sample_size"])
    batch_size = int(dataset["batch_size"])

    if sample_size <= 0 or batch_size <= 0:
        raise ValueError("sample_size and batch_size must be positive")

    raw_dir = Path(settings["paths"]["raw"])
    raw_dir.mkdir(parents=True, exist_ok=True)
    output_path = raw_dir / f"nyc_311_{year}.parquet"

    retry = Retry(
        total=4,
        backoff_factor=2,
        status_forcelist=[429, 500, 502, 503, 504],
        allowed_methods=["GET"],
    )

    rows = []
    offset = 0

    with requests.Session() as session:
        session.mount("https://", HTTPAdapter(max_retries=retry))

        while offset < sample_size:
            limit = min(batch_size, sample_size - offset)

            params = {
                "$select": ",".join(COLUMNS),
                "$where": (
                    f"created_date >= '{year}-01-01T00:00:00' "
                    f"AND created_date < '{year + 1}-01-01T00:00:00'"
                ),
                "$order": "unique_key ASC",
                "$limit": limit,
                "$offset": offset,
            }

            response = session.get(
                dataset["endpoint"],
                params=params,
                timeout=120,
            )
            response.raise_for_status()
            batch = response.json()

            if not batch:
                break

            rows.extend(batch)
            offset += len(batch)
            print(f"Downloaded {offset:,}/{sample_size:,} records")

    if not rows:
        raise RuntimeError(f"No records returned for {year}")

    # Keep raw values as strings so profiling can detect type issues.
    schema = {column: pl.String for column in COLUMNS}
    normalized_rows = [
        {column: row.get(column) for column in COLUMNS}
        for row in rows
    ]
    df = pl.DataFrame(normalized_rows, schema=schema)

    # Replace the final file only after the write succeeds.
    temp_path = output_path.with_suffix(".parquet.tmp")
    df.write_parquet(temp_path, compression="zstd")
    temp_path.replace(output_path)

    print(f"Saved {df.height:,} rows and {df.width} columns")
    print(f"File: {output_path}")
    return output_path


if __name__ == "__main__":
    download_data()
