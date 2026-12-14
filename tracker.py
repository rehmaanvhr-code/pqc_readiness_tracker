"""Track what regulators expect on post quantum cryptography migration and
score a bank's readiness against those dates.

Usage:
    python tracker.py                      scores data/sample_bank.json
    python tracker.py path/to/bank.json
"""

import json
import os
import sys

import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "outputs")
TIMELINE = os.path.join(HERE, "data", "regulator_timeline.csv")

# The five phases come from OSFI's March 2026 bulletin. The weights are mine.
PHASE_WEIGHTS = {
    "build_competency_and_awareness": 0.10,
    "inventory_cryptographic_assets": 0.20,
    "assess_risk_and_plan_migration": 0.20,
    "transition_execution": 0.35,
    "test_validate_anticipate": 0.15,
}

CRITICAL_DEADLINES = {"earliest (NIST deprecation)": 2030, "Canada and UK high priority": 2031,
                      "G7 outer bound": 2032}
FULL_DEADLINE = 2035


def load_timeline(path=TIMELINE):
    return pd.read_csv(path)


def readiness_score(bank):
    return sum(PHASE_WEIGHTS[k] * bank["phases"][k] for k in PHASE_WEIGHTS)


def finish_year(done, pace, now):
    if done >= 1:
        return now
    if pace <= 0:
        return float("inf")
    return now + (1 - done) / pace


def pace_needed(done, deadline, now):
    years = deadline - now
    if years <= 0:
        return float("inf")
    return (1 - done) / years


def assess(bank):
    now = bank["as_of_year"]
    crit_done = finish_year(bank["critical_systems_migrated"], bank["critical_migration_pace_per_year"], now)
    all_done = finish_year(bank["all_systems_migrated"], bank["overall_migration_pace_per_year"], now)
    rows = []
    for label, year in CRITICAL_DEADLINES.items():
        rows.append({"scope": "critical systems", "benchmark": label, "deadline": year,
                     "projected_finish": round(crit_done, 1), "years_late": round(crit_done - year, 1),
                     "pace_needed_per_year": round(pace_needed(bank["critical_systems_migrated"], year, now), 3),
                     "current_pace_per_year": bank["critical_migration_pace_per_year"]})
    rows.append({"scope": "all systems", "benchmark": "2035 consensus", "deadline": FULL_DEADLINE,
                 "projected_finish": round(all_done, 1), "years_late": round(all_done - FULL_DEADLINE, 1),
                 "pace_needed_per_year": round(pace_needed(bank["all_systems_migrated"], FULL_DEADLINE, now), 3),
                 "current_pace_per_year": bank["overall_migration_pace_per_year"]})
    return pd.DataFrame(rows)


def flags(bank):
    out = []
    phases = bank["phases"]
    if phases["inventory_cryptographic_assets"] < 0.9 and phases["transition_execution"] > 0:
        out.append("Migration has started with the cryptographic inventory only %d percent complete. "
                   "Systems that are not inventoried cannot be prioritised."
                   % round(100 * phases["inventory_cryptographic_assets"]))
    if phases["assess_risk_and_plan_migration"] < 0.5:
        out.append("The migration plan is under half complete. OSFI's December 2026 letter asks for "
                   "actionable roadmaps with milestones and accountability.")
    if bank["vendor_roadmaps_received"] < 0.5:
        out.append("Only %d percent of vendors have supplied a migration roadmap. The letter names "
                   "third party dependencies as a priority." % round(100 * bank["vendor_roadmaps_received"]))
    if not bank["crypto_agility_in_new_builds"]:
        out.append("New systems are not built for cryptographic agility, so they will need a second "
                   "migration if a standard changes.")
    if phases["test_validate_anticipate"] == 0:
        out.append("No rehearsal exists for a quantum computer arriving earlier than planned.")
    return out


def plot_timeline(timeline, bank, assessment, path):
    dated = timeline.dropna(subset=["target_year"]).copy()
    dated["label"] = dated["body"] + ": " + dated["milestone"].str.slice(0, 62)
    dated = dated.sort_values(["target_year", "jurisdiction"], ascending=[False, True])
    fig, ax = plt.subplots(figsize=(11, 0.42 * len(dated) + 2))
    ax.scatter(dated["target_year"], range(len(dated)), color="black", zorder=3)
    ax.set_yticks(range(len(dated)))
    ax.set_yticklabels(dated["label"], fontsize=8)
    crit = assessment[assessment["scope"] == "critical systems"]["projected_finish"].iloc[0]
    full = assessment[assessment["scope"] == "all systems"]["projected_finish"].iloc[0]
    ax.axvline(bank["as_of_year"], color="grey", linestyle=":", label="today")
    ax.axvline(crit, color="grey", linestyle="--", label="bank: critical systems done at current pace")
    if full < 2060:
        ax.axvline(full, color="black", linestyle="--", label="bank: all systems done at current pace")
    ax.set_xlabel("year")
    ax.set_title("Regulator milestones against %s" % bank["name"])
    ax.legend(fontsize=8, loc="upper right")
    ax.grid(axis="x", alpha=0.3)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def write_report(bank, timeline, assessment, notes, path):
    lines = ["# Post quantum readiness: %s" % bank["name"], ""]
    lines.append("Readiness score: %d out of 100" % round(100 * readiness_score(bank)))
    lines.append("")
    lines.append("## Phases")
    lines.append("")
    lines.append("| Phase | Complete | Weight |")
    lines.append("|---|---|---|")
    for k, w in PHASE_WEIGHTS.items():
        lines.append("| %s | %d%% | %d%% |" % (k.replace("_", " "), round(100 * bank["phases"][k]), round(100 * w)))
    lines.append("")
    lines.append("## Pace against deadlines")
    lines.append("")
    lines.append("| Scope | Benchmark | Deadline | Finish at current pace | Years late | Pace needed | Current pace |")
    lines.append("|---|---|---|---|---|---|---|")
    for _, r in assessment.iterrows():
        lines.append("| %s | %s | %d | %s | %s | %d%% a year | %d%% a year |"
                     % (r["scope"], r["benchmark"], r["deadline"], r["projected_finish"], r["years_late"],
                        round(100 * r["pace_needed_per_year"]), round(100 * r["current_pace_per_year"])))
    lines.append("")
    lines.append("## Flags")
    lines.append("")
    for n in notes:
        lines.append("* " + n)
    lines.append("")
    lines.append("## Regulator positions without a date")
    lines.append("")
    for _, r in timeline[timeline["target_year"].isna()].iterrows():
        when = r["published"] if pd.notna(r["published"]) else "undated"
        lines.append("* %s, %s (%s): %s" % (r["jurisdiction"], r["body"], when, r["milestone"]))
    with open(path, "w") as f:
        f.write("\n".join(lines))


def main(args):
    os.makedirs(OUT, exist_ok=True)
    bank_path = args[0] if args else os.path.join(HERE, "data", "sample_bank.json")
    with open(bank_path) as f:
        bank = json.load(f)
    timeline = load_timeline()
    assessment = assess(bank)
    notes = flags(bank)
    assessment.to_csv(os.path.join(OUT, "pace_assessment.csv"), index=False)
    plot_timeline(timeline, bank, assessment, os.path.join(OUT, "regulator_timeline.png"))
    write_report(bank, timeline, assessment, notes, os.path.join(OUT, "readiness_report.md"))
    print("readiness score: %d out of 100" % round(100 * readiness_score(bank)))
    print(assessment.to_string(index=False))
    print("%d flags, %d regulator entries, %d without a date"
          % (len(notes), len(timeline), timeline["target_year"].isna().sum()))


if __name__ == "__main__":
    main(sys.argv[1:])
