"""Teeno engines ka common input. Saari amounts annual rupees mein."""

from decimal import Decimal
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

Money = Annotated[Decimal, Field(ge=0)]  # negative amount allowed nahi


class TaxInput(BaseModel):
    model_config = ConfigDict(extra="forbid", validate_default=True)  # galat field name pe error

    financial_year: Literal["2024-25", "2025-26"]
    age: int
    resident: bool
    gross_salary: Money  # HRA isme shamil hai

    # HRA
    basic_da: Money = 0  # basic + retirement wala DA
    hra_received: Money = 0
    rent_paid: Money = 0
    city: str = ""

    # Deductions
    sec_80c: Money = 0
    nps_80ccd_1b: Money = 0
    health_self: Money = 0
    health_parents: Money = 0
    preventive_self: Money = 0  # health_self ke andar hi gina hai
    preventive_parents: Money = 0
    self_senior: bool = False
    parents_senior: bool = False
    home_loan_interest: Money = 0
    home_loan_2lakh: bool = True  # False ho toh limit 30,000