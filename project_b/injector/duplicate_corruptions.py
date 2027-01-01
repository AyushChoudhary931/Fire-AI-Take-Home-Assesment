import polars as pl

from project_b.injector.base import (
    BaseInjector,
    InjectionResult,
)

from project_b.injector.ground_truth import (
    CorruptionType,
    GroundTruthRecord,
)


class ExactDuplicateInjector(BaseInjector):

    corruption_type = CorruptionType.EXACT_DUPLICATE

    def inject(
        self,
        df: pl.DataFrame,
    ) -> InjectionResult:

        selected = self.sample_indices(df.height)

        if not selected:
            return InjectionResult(data=df.clone())

        duplicates = df[selected]
        ground_truth = []

        for idx in selected:

            row = df.row(idx, named=True)

            key = row.get("Unique Key")

            ground_truth.append(
                GroundTruthRecord(
                    injection_id=f"exact_duplicate_{idx}",
                    corruption_type=self.corruption_type,
                    unique_key=str(key) if key is not None else None,
                    affected_columns=df.columns,
                    original_values={
                        k: str(v) if v is not None else None
                        for k, v in row.items()
                    },
                    corrupted_values={
                        k: str(v) if v is not None else None
                        for k, v in row.items()
                    },
                    description="An identical copy of the original row was inserted.",
                )
            )

        return InjectionResult(
            data=pl.concat([df, duplicates]),
            ground_truth=ground_truth,
        )


class NearDuplicateInjector(BaseInjector):

    corruption_type = CorruptionType.NEAR_DUPLICATE

    def inject(
        self,
        df: pl.DataFrame,
    ) -> InjectionResult:

        if "Borough" not in df.columns:
            raise ValueError("Borough column is required.")

        eligible = (
            df.with_row_index("_row_idx")
            .filter(
                pl.col("Borough").is_not_null()
                & (pl.col("Borough").str.len_chars() > 0)
            )["_row_idx"]
            .to_list()
        )

        selected = [
            eligible[i]
            for i in self.sample_indices(len(eligible))
        ]

        if not selected:
            return InjectionResult(data=df.clone())

        duplicates = df[selected]
        ground_truth = []

        boroughs = duplicates["Borough"].to_list()

        for position, idx in enumerate(selected):

            row = df.row(idx, named=True)

            original = boroughs[position]
            corrupted = original.swapcase()

            if corrupted == original:
                corrupted = original + " "

            boroughs[position] = corrupted

            key = row.get("Unique Key")

            ground_truth.append(
                GroundTruthRecord(
                    injection_id=f"near_duplicate_{idx}",
                    corruption_type=self.corruption_type,
                    unique_key=str(key) if key is not None else None,
                    affected_columns=["Borough"],
                    original_values={"Borough": original},
                    corrupted_values={"Borough": corrupted},
                    description="Duplicate row inserted with modified borough casing.",
                )
            )

        duplicates = duplicates.with_columns(
            pl.Series("Borough", boroughs)
        )

        return InjectionResult(
            data=pl.concat([df, duplicates]),
            ground_truth=ground_truth,
        )