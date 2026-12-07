"""Checkpoint clocks and scientific input/output boundaries, without model fitting."""
from datetime import date, datetime
from typing import Literal
from zoneinfo import ZoneInfo
import math
import unicodedata

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

CHECKPOINTS = (0, 15, 30, 45, 60)
WINDOWS = (30, 60, 90, 180)
REQUIRED_PROCESS = (
    "history_event_count_to_date", "past_scheduled_hearing_day_count",
    "all_ledger_income_idr_to_date", "all_ledger_outflow_idr_to_date",
    "all_ledger_transaction_count_to_date", "past_scheduled_hearing_row_count",
)
STAGES = ("earliest_day_recorded_judge_count", "first_hearing_setting_delay_days")
PROCESS = REQUIRED_PROCESS + STAGES
AMOUNTS = ("all_ledger_income_idr_to_date", "all_ledger_outflow_idr_to_date")


def jakarta_today() -> date:
    return datetime.now(ZoneInfo("Asia/Jakarta")).date()


def elapsed_days(*, registration_date: date | None = None, days: int | None = None,
                 as_of: date | None = None) -> int:
    if registration_date is None and days is None:
        raise ValueError("Enter a registration date or elapsed days since registration.")
    actual = ((as_of or jakarta_today()) - registration_date).days if registration_date else days
    if isinstance(actual, bool) or not isinstance(actual, int) or actual < 0:
        raise ValueError("Elapsed days must be a nonnegative integer.")
    if days is not None and days != actual:
        raise ValueError("Registration date and elapsed days do not agree.")
    return actual


def available_checkpoints(supported: list[int], age: int) -> list[int]:
    return [s for s in CHECKPOINTS if s in supported and s <= age]


def is_traffic(value: str) -> bool:
    normalized = unicodedata.normalize("NFKC", value).casefold()
    words = " ".join("".join(c if c.isalnum() else " " for c in normalized).split())
    return " lalu lintas " in f" {words} "


class PredictionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)
    court_name: str = Field(min_length=1, max_length=180)
    case_classification: str = Field(default="", max_length=250)
    checkpoint: Literal[0, 15, 30, 45, 60]
    window: Literal[30, 60, 90, 180] = 90
    family: Literal["cox", "rsf", "km", "loglogistic_aft"] = "cox"
    elapsed_days: int = Field(ge=0, le=36525, strict=True)
    registration_date: date | None = None
    as_of_date: date = Field(default_factory=jakarta_today)
    process: dict[str, float | None] = Field(default_factory=dict)
    as_of_checkpoint: bool = False
    pending: bool = False

    @field_validator("process", mode="before")
    @classmethod
    def no_boolean_counts(cls, value):
        if isinstance(value, dict) and any(isinstance(v, bool) for v in value.values()):
            raise ValueError("Process values must be numbers, rather than true/false.")
        return value

    @model_validator(mode="after")
    def scientific_boundaries(self):
        elapsed_days(registration_date=self.registration_date, days=self.elapsed_days, as_of=self.as_of_date)
        if self.as_of_date > jakarta_today():
            raise ValueError("The assessment date cannot be in the future.")
        if self.checkpoint > self.elapsed_days:
            raise ValueError("The selected checkpoint has not yet been reached.")
        if not self.pending:
            raise ValueError("Prediction requires a case without judgment at the checkpoint.")
        if set(self.process) - set(PROCESS):
            raise ValueError("Unknown process variable.")
        if self.checkpoint == 0:
            if any(v is not None for v in self.process.values()):
                raise ValueError("Checkpoint 0 uses registration context only.")
            return self
        if not self.as_of_checkpoint:
            raise ValueError("Confirm that process values include information only through the checkpoint.")
        for field in REQUIRED_PROCESS:
            if self.process.get(field) is None:
                raise ValueError(f"A required process value is unknown: {field}")
        for field, value in self.process.items():
            if value is None:
                continue
            if not math.isfinite(value) or value < 0 or (field not in AMOUNTS and not value.is_integer()):
                raise ValueError("Counts must be nonnegative integers; currency amounts must be finite and nonnegative.")
        judge = self.process.get(STAGES[0])
        delay = self.process.get(STAGES[1])
        if judge is not None and judge < 1:
            raise ValueError("Judge-seat count must be positive or unknown.")
        if delay is not None and delay > self.checkpoint:
            raise ValueError("A hearing setting after the checkpoint cannot be used.")
        if self.process["past_scheduled_hearing_day_count"] > self.process["past_scheduled_hearing_row_count"]:
            raise ValueError("Hearing-day count cannot exceed hearing-entry count.")
        return self


def summarize(times: list[int], survival: list[float]) -> dict:
    if (not times or len(times) != len(survival) or any(t <= 0 for t in times)
            or any(b <= a for a, b in zip(times, times[1:]))
            or any(not math.isfinite(s) or not 0 <= s <= 1 for s in survival)
            or any(b > a + 1e-10 for a, b in zip(survival, survival[1:]))):
        raise ValueError("Invalid survival curve.")
    median = next((t for t, s in zip(times, survival) if s <= .5), None)
    return {"median_days": median, "judgment_probability": 1 - survival[-1], "window": times[-1],
            "confidence_interval": {"available": False, "reason": "separate_scientific_analysis_pending"}}
