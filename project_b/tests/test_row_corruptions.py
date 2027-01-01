from datetime import datetime

import polars as pl
import pytest

from project_b.injector.row_corruptions import (
    LatLongSwapInjector,
    ClosedBeforeCreatedInjector,
)

from project_b.injector.ground_truth import CorruptionType


@pytest.fixture
def sample_df():

    return pl.DataFrame({
        "Unique Key": [101, 102, 103, 104],

        "Latitude": [
            40.71, 40.72, 40.73, 40.74
        ],

        "Longitude": [
            -74.00, -74.01, -74.02, -74.03
        ],

        "Created Date": [
            datetime(2023, 6, 10)
        ] * 4,

        "Closed Date": [
            datetime(2023, 6, 15)
        ] * 4,
    })


def test_lat_long_swap(sample_df):

    injector = LatLongSwapInjector(
        rate=0.5,
        seed=42,
    )

    result = injector.inject(sample_df)

    assert result.data.height == sample_df.height
    assert len(result.ground_truth) == 2

    for record in result.ground_truth:

        assert (
            record.corruption_type
            == CorruptionType.LAT_LONG_SWAP
        )

        assert (
            record.corrupted_values["Latitude"]
            == record.original_values["Longitude"]
        )

        assert (
            record.corrupted_values["Longitude"]
            == record.original_values["Latitude"]
        )


def test_closed_before_created(sample_df):

    injector = ClosedBeforeCreatedInjector(
        rate=0.5,
        seed=42,
    )

    result = injector.inject(sample_df)

    assert len(result.ground_truth) == 2

    invalid_rows = result.data.filter(
        pl.col("Closed Date") < pl.col("Created Date")
    )

    assert invalid_rows.height == 2


def test_original_dataframe_unchanged(sample_df):

    original = sample_df.clone()

    injector = LatLongSwapInjector(
        rate=1.0,
        seed=42,
    )

    injector.inject(sample_df)

    assert sample_df.equals(original)


def test_reproducibility(sample_df):

    first = LatLongSwapInjector(
        rate=0.5,
        seed=42,
    ).inject(sample_df)

    second = LatLongSwapInjector(
        rate=0.5,
        seed=42,
    ).inject(sample_df)

    assert first.data.equals(second.data)
    assert first.ground_truth == second.ground_truth


def test_missing_coordinate_columns():

    df = pl.DataFrame({
        "Unique Key": [1, 2],
    })

    injector = LatLongSwapInjector()

    with pytest.raises(ValueError):
        injector.inject(df)


def test_null_coordinates_are_skipped(sample_df):

    df = sample_df.with_columns(
        pl.lit(None, dtype=pl.Float64).alias("Latitude")
    )

    result = LatLongSwapInjector(
        rate=1.0,
    ).inject(df)

    assert len(result.ground_truth) == 0
    assert result.data.equals(df)


def test_existing_temporal_errors_are_skipped(sample_df):

    df = sample_df.with_columns(
        pl.lit(
            datetime(2023, 6, 1)
        ).alias("Closed Date")
    )

    result = ClosedBeforeCreatedInjector(
        rate=1.0,
    ).inject(df)

    assert len(result.ground_truth) == 0
    assert result.data.equals(df)