
from uuid import uuid4

import polars as pl

from project_b.injector.base import BaseInjector, InjectionResult
from project_b.injector.ground_truth import (
    CorruptionType,
    GroundTruthRecord,
)


class RenameColumnInjector(BaseInjector):
    corruption_type = CorruptionType.RENAMED_COLUMN

    def inject(self, df: pl.DataFrame) -> InjectionResult:
        old_name = "agency"
        new_name = "agency_name"

        if old_name not in df.columns:
            raise ValueError(f"Missing column: {old_name}")

        if new_name in df.columns:
            raise ValueError(f"Column already exists: {new_name}")

        corrupted = df.rename({old_name: new_name})

        truth = GroundTruthRecord(
            injection_id=str(uuid4()),
            corruption_type=self.corruption_type,
            affected_columns=[old_name, new_name],
            original_values={"column": old_name},
            corrupted_values={"column": new_name},
            description=f"Renamed {old_name} to {new_name}",
        )

        return InjectionResult(
            data=corrupted,
            ground_truth=[truth],
        )


class DropColumnInjector(BaseInjector):
    corruption_type = CorruptionType.DROPPED_COLUMN

    def inject(self, df: pl.DataFrame) -> InjectionResult:
        column = "agency"

        if column not in df.columns:
            raise ValueError(f"Missing column: {column}")

        corrupted = df.drop(column)

        truth = GroundTruthRecord(
            injection_id=str(uuid4()),
            corruption_type=self.corruption_type,
            affected_columns=[column],
            original_values={"column": column},
            corrupted_values={"column": None},
            description=f"Removed required column {column}",
        )

        return InjectionResult(
            data=corrupted,
            ground_truth=[truth],
        )


class TypeChangeInjector(BaseInjector):
    corruption_type = CorruptionType.TYPE_CHANGE

    def inject(self, df: pl.DataFrame) -> InjectionResult:
        column = "latitude"
        original_type = str(df.schema[column])

        corrupted = df.with_columns(
            pl.col(column)
            .cast(pl.Float64, strict=False)
            .cast(pl.Int64, strict=False)
        )

        truth = GroundTruthRecord(
            injection_id=str(uuid4()),
            corruption_type=self.corruption_type,
            affected_columns=[column],
            original_values={"dtype": original_type},
            corrupted_values={
                "dtype": str(corrupted.schema[column])
            },
            description="Changed latitude to integer",
        )

        return InjectionResult(
            data=corrupted,
            ground_truth=[truth],
        )


class DateFormatInjector(BaseInjector):
    corruption_type = CorruptionType.DATE_FORMAT_SWITCH

    def inject(self, df: pl.DataFrame) -> InjectionResult:
        column = "created_date"

        corrupted = df.with_columns(
            pl.col(column)
            .str.to_datetime(strict=False)
            .dt.strftime("%d/%m/%Y %H:%M:%S")
        )

        truth = GroundTruthRecord(
            injection_id=str(uuid4()),
            corruption_type=self.corruption_type,
            affected_columns=[column],
            original_values={"format": "ISO datetime"},
            corrupted_values={
                "format": "DD/MM/YYYY HH:MM:SS"
            },
            description="Changed created_date format",
        )

        return InjectionResult(
            data=corrupted,
            ground_truth=[truth],
        )
