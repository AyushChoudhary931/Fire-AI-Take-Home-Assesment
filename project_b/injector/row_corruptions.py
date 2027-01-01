from datetime import timedelta

import polars as pl

from project_b.injector.base import (
    BaseInjector,
    InjectionResult,
)

from project_b.injector.ground_truth import (
    CorruptionType,
    GroundTruthRecord,
)


class LatLongSwapInjector(BaseInjector):

    corruption_type = CorruptionType.LAT_LONG_SWAP

    def inject(
        self,
        df: pl.DataFrame,
    ) -> InjectionResult:

        required_columns = {
            "Latitude",
            "Longitude",
        }

        if not required_columns.issubset(df.columns):
            raise ValueError(
                "Latitude and Longitude columns are required."
            )

        result = df.clone()
        ground_truth = []

        eligible = df.with_row_index("_row_idx").filter(
            pl.col("Latitude").is_not_null()
            & pl.col("Longitude").is_not_null()
        )

        eligible_indices = eligible["_row_idx"].to_list()

        sampled = self.sample_indices(
            len(eligible_indices)
        )

        selected = [
            eligible_indices[i] for i in sampled
        ]

        latitudes = df["Latitude"].to_list()
        longitudes = df["Longitude"].to_list()

        keys = (
            df["Unique Key"].to_list()
            if "Unique Key" in df.columns
            else [None] * df.height
        )

        for idx in selected:

            original_lat = latitudes[idx]
            original_lon = longitudes[idx]

            latitudes[idx] = original_lon
            longitudes[idx] = original_lat

            ground_truth.append(
                GroundTruthRecord(
                    injection_id=f"lat_long_swap_{idx}",
                    corruption_type=self.corruption_type,
                    unique_key=(
                        str(keys[idx])
                        if keys[idx] is not None
                        else None
                    ),
                    affected_columns=[
                        "Latitude",
                        "Longitude",
                    ],
                    original_values={
                        "Latitude": str(original_lat),
                        "Longitude": str(original_lon),
                    },
                    corrupted_values={
                        "Latitude": str(original_lon),
                        "Longitude": str(original_lat),
                    },
                    description="Latitude and longitude swapped.",
                )
            )

        result = result.with_columns(
            pl.Series(
                "Latitude",
                latitudes,
                dtype=df.schema["Latitude"],
            ),
            pl.Series(
                "Longitude",
                longitudes,
                dtype=df.schema["Longitude"],
            ),
        )

        return InjectionResult(
            data=result,
            ground_truth=ground_truth,
        )


class ClosedBeforeCreatedInjector(BaseInjector):

    corruption_type = CorruptionType.CLOSED_BEFORE_CREATED

    def inject(
        self,
        df: pl.DataFrame,
    ) -> InjectionResult:

        required_columns = {
            "Created Date",
            "Closed Date",
        }

        if not required_columns.issubset(df.columns):
            raise ValueError(
                "Created Date and Closed Date columns are required."
            )

        result = df.clone()
        ground_truth = []

        created = df["Created Date"].to_list()
        closed = df["Closed Date"].to_list()

        keys = (
            df["Unique Key"].to_list()
            if "Unique Key" in df.columns
            else [None] * df.height
        )

        eligible_indices = [
            i
            for i in range(df.height)
            if created[i] is not None
            and closed[i] is not None
            and closed[i] >= created[i]
        ]

        sampled = self.sample_indices(
            len(eligible_indices)
        )

        selected = [
            eligible_indices[i] for i in sampled
        ]

        for idx in selected:

            original_closed = closed[idx]

            corrupted_closed = (
                created[idx] - timedelta(days=2)
            )

            closed[idx] = corrupted_closed

            ground_truth.append(
                GroundTruthRecord(
                    injection_id=f"closed_before_created_{idx}",
                    corruption_type=self.corruption_type,
                    unique_key=(
                        str(keys[idx])
                        if keys[idx] is not None
                        else None
                    ),
                    affected_columns=["Closed Date"],
                    original_values={
                        "Closed Date": str(original_closed),
                    },
                    corrupted_values={
                        "Closed Date": str(corrupted_closed),
                    },
                    description=(
                        "Closed Date occurs before Created Date."
                    ),
                )
            )

        result = result.with_columns(
            pl.Series(
                "Closed Date",
                closed,
                dtype=df.schema["Closed Date"],
            )
        )

        return InjectionResult(
            data=result,
            ground_truth=ground_truth,
        )