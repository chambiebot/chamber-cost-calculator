"""ASCII bar chart generator for CLI cost comparisons."""

from typing import List, Tuple


def bar_chart(
    items: List[Tuple[str, float]],
    width: int = 40,
    value_format: str = "${:,.0f}",
    title: str = "",
) -> str:
    """
    Render a horizontal ASCII bar chart.

    Args:
        items: List of (label, value) tuples.
        width: Max bar width in characters.
        value_format: Format string for the value label.
        title: Optional chart title.

    Returns:
        Multi-line string with the rendered chart.
    """
    if not items:
        return ""

    max_val = max(v for _, v in items)
    max_label_len = max(len(l) for l, _ in items)

    lines: list[str] = []
    if title:
        lines.append(title)
        lines.append("-" * (max_label_len + width + 15))

    for label, value in items:
        bar_len = int((value / max_val) * width) if max_val > 0 else 0
        bar = "\u2588" * bar_len
        formatted = value_format.format(value)
        lines.append(f"{label:<{max_label_len}}  {bar} {formatted}")

    return "\n".join(lines)


def comparison_chart(results, width: int = 40) -> str:
    """
    Build an ASCII bar chart from a ComparisonResult.

    Args:
        results: A ComparisonResult instance.
        width: Max bar width.

    Returns:
        Rendered chart string.
    """
    sorted_r = sorted(results.results, key=lambda x: x.total_cost)
    items = [
        (f"{r.provider.upper()} {r.pricing_model.replace('_',' ').title()}", r.total_cost)
        for r in sorted_r
    ]
    return bar_chart(
        items,
        width=width,
        title=f"Cost Comparison: {results.gpu_type} x{results.num_gpus} ({results.duration_hours}h)",
    )
