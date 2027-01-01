import polars as pl
import pytest

from project_b.injector.schema_corruptions import (
    RenameColumnInjector,
    DropColumnInjector,
    TypeChangeInjector,
    DateFormatInjector,
)


@pytest.fixture
def sample_df():
    return pl.DataFrame({
        "unique_key": ["101", "102", "103"],
        "agency": ["NYPD", "DOT", "DEP"],
        "latitude": ["40.7128", "40.7306", "40.7580"],
        "created_date": [
            "2023-01-01T10:00:00",
            "2023-02-01T11:00:00",
            "2023-03-01T12:00:00",
        ],
    })


def test_rename_column(sample_df):
    result = RenameColumnInjector().inject(sample_df)

    assert "agency_name" in result.data.columns
    assert "agency" not in result.data.columns
    assert "agency" in sample_df.columns
    assert len(result.ground_truth) == 1


def test_drop_column(sample_df):
    result = DropColumnInjector().inject(sample_df)

    assert "agency" not in result.data.columns
    assert "agency" in sample_df.columns


def test_type_change(sample_df):
    result = TypeChangeInjector().inject(sample_df)

    assert result.data.schema["latitude"] == pl.Int64


def test_date_format(sample_df):
    result = DateFormatInjector().inject(sample_df)

    assert result.data["created_date"][0] == "01/01/2023 10:00:00"