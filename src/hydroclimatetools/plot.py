"""Optional visualization helpers."""
def plot_series(series, ylabel=None, ax=None):
    """Plot daily or other one-dimensional indexed data; return matplotlib Axes."""
    import matplotlib.pyplot as plt
    if ax is None:
        _, ax = plt.subplots(figsize=(9, 3.5))
    series.plot(ax=ax, color="#176b87", linewidth=1.5)
    ax.set_ylabel(ylabel or series.name or "Value")
    ax.grid(alpha=0.2)
    return ax
