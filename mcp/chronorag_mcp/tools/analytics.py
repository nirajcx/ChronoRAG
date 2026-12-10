def calculate_percentage(part: float, total: float) -> float:
    """Calculate part as a percentage of total."""
    if total == 0:
        raise ValueError("Total must be nonzero")
    return 100 * part / total
