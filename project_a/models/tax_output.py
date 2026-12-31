"""Common output for all three engines"""

from decimal import Decimal

from pydantic import BaseModel


class Step(BaseModel):
    rule: str        
    amount: Decimal  
    clause: str      


class RegimeResult(BaseModel):
    taxable_income: Decimal
    slab_tax: Decimal
    rebate: Decimal         # 87A, marginal relief incuded
    surcharge: Decimal      # after marginal relief
    cess: Decimal
    total_tax: Decimal
    trace: list[Step] = []  


class TaxOutput(BaseModel):
    old: RegimeResult
    new: RegimeResult

    def better_regime(self) -> str:
        if self.old.total_tax == self.new.total_tax:
            return "either"
        return "old" if self.old.total_tax < self.new.total_tax else "new"

    def savings(self) -> Decimal:
        return abs(self.old.total_tax - self.new.total_tax)