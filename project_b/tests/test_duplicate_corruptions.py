import polars as pl
import pytest

from project_b.injector.duplicate_corruptions import (
    ExactDuplicateInjector,
    NearDuplicateInjector,
)

from project_b.injector.ground_truth import CorruptionType


@pytest.fixture
def sample_df():

    return pl.DataFrame({
        "Unique Key": [101, 102, 103, 104],
        "Agency": ["NYPD", "DOT", "NYPD", "DEP"],
        "Borough": ["QUEENS", "BROOKLYN", "BRONX", "MANHATTAN"],
    })


def test_exact_duplicates(sample_df):

    result = ExactDuplicateInjector(
        rate=0.5,
        seed=42,
    ).inject(sample_df)

    assert result.data.height == 6
    assert len(result.ground_truth) == 2

    assert result.data.head(4).equals(sample_df)

    for record in result.ground_truth:
        assert record.corruption_type == CorruptionType.EXACT_DUPLICATE
        assert record.original_values == record.corrupted_values


def test_near_duplicates(sample_df):

    result = NearDuplicateInjector(
        rate=0.5,
        seed=42,
    ).inject(sample_df)

    assert result.data.height == 6
    assert len(result.ground_truth) == 2

    assert result.data.head(4).equals(sample_df)

    for record in result.ground_truth:
        assert record.corruption_type == CorruptionType.NEAR_DUPLICATE
        assert record.original_values != record.corrupted_values


def test_exact_duplicate_reproducibility(sample_df):

    first = ExactDuplicateInjector(
        rate=0.5, seed=42
    ).inject(sample_df)

    second = ExactDuplicateInjector(
        rate=0.5, seed=42
    ).inject(sample_df)

    assert first.data.equals(second.data)
    assert first.ground_truth == second.ground_truth


def test_near_duplicate_reproducibility(sample_df):

    first = NearDuplicateInjector(
        rate=0.5, seed=42
    ).inject(sample_df)

    second = NearDuplicateInjector(
        rate=0.5, seed=42
    ).inject(sample_df)

    assert first.data.equals(second.data)
    assert first.ground_truth == second.ground_truth


def test_empty_dataframe(sample_df):

    empty = sample_df.head(0)

    for injector in [
        ExactDuplicateInjector(),
        NearDuplicateInjector(),
    ]:

        result = injector.inject(empty)

        assert result.data.height == 0
        assert len(result.ground_truth) == 0


def test_missing_borough_column():

    df = pl.DataFrame({"Unique Key": [101, 102]})

    with pytest.raises(ValueError):
        NearDuplicateInjector().inject(df)


def test_null_borough_skipped(sample_df):

    df = sample_df.with_columns(
        pl.lit(None, dtype=pl.String).alias("Borough")
    )

    result = NearDuplicateInjector(rate=1.0).inject(df)

    assert result.data.equals(df)
    assert len(result.ground_truth) == 0