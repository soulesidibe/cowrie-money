def resolve_year(*, today_year: int, explicit_year: int | None) -> int:
    return explicit_year if explicit_year is not None else today_year
