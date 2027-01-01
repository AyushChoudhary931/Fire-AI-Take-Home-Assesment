
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from random import Random

import polars as pl

from project_b.injector.ground_truth import (
    CorruptionType,
    GroundTruthRecord,
)


@dataclass
class InjectionResult:
    data: pl.DataFrame
    ground_truth: list[GroundTruthRecord] = field(
        default_factory=list
    )


class BaseInjector(ABC):

    corruption_type: CorruptionType

    def __init__(
        self,
        rate: float = 0.05,
        seed: int = 42,
    ):
        if not 0 < rate <= 1:
            raise ValueError(
                "Injection rate must be between 0 and 1."
            )

        self.rate = rate
        self.seed = seed
        self.random = Random(seed)

    def sample_indices(
        self,
        total_rows: int,
    ) -> list[int]:

        if total_rows == 0:
            return []

        sample_size = max(
            1,
            int(total_rows * self.rate),
        )

        return sorted(
            self.random.sample(
                range(total_rows),
                sample_size,
            )
        )

    @abstractmethod
    def inject(
        self,
        df: pl.DataFrame,
    ) -> InjectionResult:
        pass
