"""
Horses vs. the automobile.

Generates a chart comparing horse populations over time, before and after
the invention of the automobile (Karl Benz's patent, 1886).

Two stories:
  * United States   -> collapsed as cars + tractors took over (work/transport).
  * World (total)    -> roughly stable; role shifted to sport/leisure and
                        horses stayed essential across the developing world.

Figures are rounded approximations drawn from USDA / FAOSTAT-based historical
summaries (see README.md for sources).
"""

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

# --- Data (millions of horses; US series includes mules where noted) ----------
# United States horse & mule population
us_years = [1867, 1900, 1915, 1920, 1930, 1940, 1950, 1960, 1970, 2000, 2024]
us_pop   = [  8.0,  21.5,  26.5,  25.0,  19.0,  14.0,   7.6,   3.0,   7.0,   9.0,   7.0]

# World total horse population (sparse historical estimates -> FAOSTAT era)
world_years = [1920, 1960, 1980, 2000, 2024]
world_pop   = [  90,   62,   60,   58,   60]

AUTO_INVENTED = 1886  # Benz Patent-Motorwagen
MODEL_T = 1908        # affordable mass-market car

fig, ax = plt.subplots(figsize=(11, 6.5))

# Vertical markers for key automobile milestones
ax.axvline(AUTO_INVENTED, color="#888", ls="--", lw=1)
ax.axvline(MODEL_T, color="#bbb", ls=":", lw=1)
ax.text(AUTO_INVENTED + 1, 95, "1886\nAutomobile\ninvented",
        fontsize=8, color="#555", va="top")
ax.text(MODEL_T + 1, 78, "1908\nFord Model T",
        fontsize=8, color="#777", va="top")

# Series
ax.plot(world_years, world_pop, marker="s", lw=2.5, color="#2a7f3f",
        label="World (total horses)")
ax.plot(us_years, us_pop, marker="o", lw=2.5, color="#c0392b",
        label="United States (horses & mules)")

# Annotate the US peak and trough
ax.annotate("US peak ~26.5M (1915)", xy=(1915, 26.5), xytext=(1925, 33),
            fontsize=9, color="#c0392b",
            arrowprops=dict(arrowstyle="->", color="#c0392b"))
ax.annotate("US trough ~3M (1960)", xy=(1960, 3), xytext=(1965, 14),
            fontsize=9, color="#c0392b",
            arrowprops=dict(arrowstyle="->", color="#c0392b"))

ax.set_title("Are there more or fewer horses since the automobile?",
             fontsize=15, fontweight="bold")
ax.set_xlabel("Year")
ax.set_ylabel("Horses (millions)")
ax.set_ylim(0, 100)
ax.set_xlim(1860, 2030)
ax.grid(True, alpha=0.3)
ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:.0f}M"))
ax.legend(loc="upper right", frameon=True)

fig.text(0.5, 0.01,
         "Takeaway: In the US, horses collapsed ~90% as cars and tractors "
         "replaced them. Worldwide, the total has stayed roughly flat (~60M) — "
         "horses shifted from work to sport/leisure.",
         ha="center", fontsize=8, color="#444", wrap=True)

fig.tight_layout(rect=(0, 0.04, 1, 1))
fig.savefig("horse-population/horse_population.png", dpi=150)
print("Saved horse-population/horse_population.png")
