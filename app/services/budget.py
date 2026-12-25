from sqlalchemy.orm import Session

from app.db.models import TeamBudget, UsageLedger


class BudgetExceededError(Exception):
    pass


def get_or_create_team_budget(
    db: Session,
    team_id: str,
    default_monthly_budget: float = 100.0,
    default_rpm_limit: int = 60,
) -> TeamBudget:
    budget = db.query(TeamBudget).filter(TeamBudget.team_id == team_id).first()
    if budget is None:
        budget = TeamBudget(
            team_id=team_id,
            monthly_budget_usd=default_monthly_budget,
            spent_usd=0.0,
            rpm_limit=default_rpm_limit,
        )
        db.add(budget)
        db.commit()
        db.refresh(budget)
    return budget


def enforce_budget(db: Session, team_id: str) -> TeamBudget:
    budget = get_or_create_team_budget(db, team_id)
    if budget.spent_usd >= budget.monthly_budget_usd:
        raise BudgetExceededError(
            f"Team '{team_id}' exhausted its budget "
            f"(${budget.spent_usd:.4f} / ${budget.monthly_budget_usd:.4f})."
        )
    return budget


def record_usage(
    db: Session,
    *,
    request_id: str,
    team_id: str,
    provider: str,
    model: str,
    prompt_tokens: int,
    completion_tokens: int,
    cost_usd: float,
    latency_ms: float,
    status: str = "ok",
) -> UsageLedger:
    budget = get_or_create_team_budget(db, team_id)
    budget.spent_usd = round(budget.spent_usd + cost_usd, 8)

    entry = UsageLedger(
        request_id=request_id,
        team_id=team_id,
        provider=provider,
        model=model,
        prompt_tokens=prompt_tokens,
        completion_tokens=completion_tokens,
        cost_usd=cost_usd,
        latency_ms=latency_ms,
        status=status,
    )
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return entry
