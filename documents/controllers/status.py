def format_validation_status(issue_index) -> str:
    """Return a short status-bar summary for ``issue_index``."""
    n = len(issue_index)
    if n == 0:
        return ""
    count = len(issue_index.all_issues())
    return "Validation: " + f"{count} issue{'s' if count != 1 else ''}"


__all__ = ["format_validation_status"]
