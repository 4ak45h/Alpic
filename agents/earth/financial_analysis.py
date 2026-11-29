"""Deterministic course feasibility analysis using only CEO-supplied inputs."""
from __future__ import annotations

from math import ceil
from pydantic import BaseModel, Field, model_validator


class FinancialInputs(BaseModel):
    course_price_inr: float = Field(ge=0, le=100_000_000)
    learners: int = Field(ge=0, le=10_000_000)
    marketing_spend_inr: float = Field(default=0, ge=0, le=100_000_000_000)
    instructor_hours: float = Field(default=0, ge=0, le=10_000_000)
    instructor_hourly_rate_inr: float = Field(default=0, ge=0, le=10_000_000)
    platform_costs_inr: float = Field(default=0, ge=0, le=100_000_000_000)
    other_fixed_costs_inr: float = Field(default=0, ge=0, le=100_000_000_000)
    variable_cost_per_learner_inr: float = Field(default=0, ge=0, le=100_000_000)
    qualified_leads: int | None = Field(default=None, ge=0, le=100_000_000)
    pessimistic_learners: int | None = Field(default=None, ge=0, le=10_000_000)
    optimistic_learners: int | None = Field(default=None, ge=0, le=10_000_000)

    @model_validator(mode="after")
    def validate_scenarios(self):
        if (self.pessimistic_learners is None) != (self.optimistic_learners is None):
            raise ValueError("Provide both pessimistic_learners and optimistic_learners, or neither.")
        if self.pessimistic_learners is not None and self.optimistic_learners < self.pessimistic_learners:
            raise ValueError("Optimistic learners must be greater than or equal to pessimistic learners.")
        return self


def _scenario(learners: int, price: float, variable_cost: float, fixed_costs: float) -> dict:
    revenue = price * learners
    variable = variable_cost * learners
    total_cost = fixed_costs + variable
    profit = revenue - total_cost
    return {
        "learners": learners,
        "revenue_inr": round(revenue, 2),
        "costs_inr": round(total_cost, 2),
        "profit_inr": round(profit, 2),
        "profitable": profit >= 0,
    }


def analyze(inputs: FinancialInputs) -> dict:
    """Return traceable formulas and scenarios; no market assumptions are invented."""
    instructor_compensation = inputs.instructor_hours * inputs.instructor_hourly_rate_inr
    fixed_costs = (
        inputs.marketing_spend_inr
        + instructor_compensation
        + inputs.platform_costs_inr
        + inputs.other_fixed_costs_inr
    )
    actual_or_base = _scenario(
        inputs.learners,
        inputs.course_price_inr,
        inputs.variable_cost_per_learner_inr,
        fixed_costs,
    )
    contribution = inputs.course_price_inr - inputs.variable_cost_per_learner_inr
    break_even = ceil(fixed_costs / contribution) if contribution > 0 else None
    acquisition_cost = inputs.marketing_spend_inr / inputs.learners if inputs.learners > 0 else None
    conversion_rate = (
        inputs.learners / inputs.qualified_leads * 100
        if inputs.qualified_leads and inputs.qualified_leads > 0
        else None
    )
    scenarios = None
    recommendation = "TEST MORE"
    reason = "Enter pessimistic and optimistic learner counts to compare scenarios."
    if inputs.pessimistic_learners is not None:
        scenarios = {
            "pessimistic": _scenario(inputs.pessimistic_learners, inputs.course_price_inr, inputs.variable_cost_per_learner_inr, fixed_costs),
            "base": actual_or_base,
            "optimistic": _scenario(inputs.optimistic_learners or 0, inputs.course_price_inr, inputs.variable_cost_per_learner_inr, fixed_costs),
        }
        if contribution <= 0:
            recommendation, reason = "DROP", "Per-learner contribution is zero or negative at the entered price and variable cost."
        elif scenarios["base"]["profitable"]:
            recommendation, reason = "BUILD", "The CEO-entered base case covers the stated costs. Validate each input before committing resources."
        elif scenarios["optimistic"]["profitable"]:
            recommendation, reason = "TEST MORE", "Only the CEO-entered optimistic case covers costs; validate demand before building."
        else:
            recommendation, reason = "DROP", "Even the CEO-entered optimistic learner count does not cover the stated costs."
    elif contribution <= 0:
        recommendation, reason = "DROP", "Per-learner contribution is zero or negative at the entered price and variable cost."

    return {
        "currency": "INR",
        "recommendation": recommendation,
        "recommendation_reason": reason,
        "inputs": inputs.model_dump(),
        "calculations": {
            "instructor_compensation_inr": round(instructor_compensation, 2),
            "fixed_costs_inr": round(fixed_costs, 2),
            "revenue_inr": actual_or_base["revenue_inr"],
            "variable_costs_inr": round(inputs.variable_cost_per_learner_inr * inputs.learners, 2),
            "total_costs_inr": actual_or_base["costs_inr"],
            "profit_inr": actual_or_base["profit_inr"],
            "contribution_per_learner_inr": round(contribution, 2),
            "break_even_learners": break_even,
            "customer_acquisition_cost_inr": round(acquisition_cost, 2) if acquisition_cost is not None else None,
            "lead_conversion_percent": round(conversion_rate, 2) if conversion_rate is not None else None,
        },
        "scenarios": scenarios,
        "formulas": {
            "revenue": "course_price_inr × learners",
            "instructor_compensation": "instructor_hours × instructor_hourly_rate_inr",
            "fixed_costs": "marketing + instructor compensation + platform + other fixed costs",
            "profit": "revenue − fixed costs − (variable_cost_per_learner × learners)",
            "break_even_learners": "ceil(fixed costs ÷ (course price − variable cost per learner)); unavailable when contribution ≤ 0",
            "customer_acquisition_cost": "marketing_spend ÷ learners; unavailable when learners = 0",
        },
        "data_note": "This is a calculation of the inputs entered, not verified company actuals or market research.",
    }


def render_report(result: dict) -> str:
    calc = result["calculations"]
    lines = [
        "# EARTH course feasibility model",
        "",
        f"**Recommendation:** {result['recommendation']} — {result['recommendation_reason']}",
        "",
        f"- Revenue: ₹{calc['revenue_inr']:,.2f}",
        f"- Total costs: ₹{calc['total_costs_inr']:,.2f}",
        f"- Profit: ₹{calc['profit_inr']:,.2f}",
        f"- Break-even learners: {calc['break_even_learners'] if calc['break_even_learners'] is not None else 'unavailable'}",
        f"- Customer acquisition cost: {('₹{:,.2f}'.format(calc['customer_acquisition_cost_inr'])) if calc['customer_acquisition_cost_inr'] is not None else 'unavailable'}",
        f"- Lead conversion: {('{:.2f}%'.format(calc['lead_conversion_percent'])) if calc['lead_conversion_percent'] is not None else 'unavailable'}",
        "",
        "## Scenarios",
    ]
    if result["scenarios"] is None:
        lines.append("Pessimistic/optimistic learner counts were not supplied; no scenario values were assumed.")
    else:
        for name, scenario in result["scenarios"].items():
            lines.append(f"- {name.title()}: {scenario['learners']} learners; revenue ₹{scenario['revenue_inr']:,.2f}; costs ₹{scenario['costs_inr']:,.2f}; profit ₹{scenario['profit_inr']:,.2f}.")
    lines.extend(["", "## Formulas", *[f"- {name}: `{formula}`" for name, formula in result["formulas"].items()], "", f"**Data note:** {result['data_note']}"])
    return "\n".join(lines)
