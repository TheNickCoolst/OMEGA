"""Registry of executable experiments."""
from __future__ import annotations

from experiments.exp_black_hole import run as run_black_hole
from experiments.exp_causal_set import run as run_causal_set
from experiments.exp_dimensionless import run as run_dimensionless
from experiments.exp_entanglement import run as run_entanglement
from experiments.exp_envariance import run as run_envariance
from experiments.exp_gauge import run as run_gauge
from experiments.exp_jacobson import run as run_jacobson
from experiments.exp_lqc import run as run_lqc
from experiments.exp_page_curve import run as run_page_curve
from experiments.exp_page_curve import run_scaling as run_page_curve_scaling
from experiments.exp_page_curve import run_subsystems as run_page_curve_subsystems
from experiments.exp_page_curve import run_asymptotic as run_page_curve_asymptotic
from experiments.exp_page_curve import run_greybody_tripartite as run_page_curve_greybody_tripartite
from experiments.exp_page_curve import run_large_greybody_four_party as run_page_curve_large_greybody_four_party
from experiments.exp_page_curve import run_greybody_four_five_party as run_page_curve_greybody_four_five_party
from experiments.exp_page_curve import run_conditional_information_curves as run_page_curve_conditional_information_curves
from experiments.exp_page_curve import run_extended_conditional_information_curves as run_page_curve_extended_conditional_information_curves
from experiments.exp_planck import run as run_planck
from experiments.exp_sm_parameters import run as run_sm_parameters
from experiments.exp_spectral import run as run_spectral

EXPERIMENTS = {
    "planck_units": run_planck,
    "dimensionless_constants": run_dimensionless,
    "black_hole_thermo": run_black_hole,
    "lqc_bounce": run_lqc,
    "spectral_dimension": run_spectral,
    "gauge_noether": run_gauge,
    "jacobson_thermo": run_jacobson,
    "causal_set": run_causal_set,
    "entanglement": run_entanglement,
    "envariance": run_envariance,
    "sm_parameters": run_sm_parameters,
    "page_curve": run_page_curve,
    "page_curve_scaling": run_page_curve_scaling,
    "page_curve_subsystems": run_page_curve_subsystems,
    "page_curve_asymptotic": run_page_curve_asymptotic,
    "page_curve_greybody_tripartite": run_page_curve_greybody_tripartite,
    "page_curve_large_greybody_four_party": run_page_curve_large_greybody_four_party,
    "page_curve_greybody_four_five_party": run_page_curve_greybody_four_five_party,
    "page_curve_conditional_information_curves": run_page_curve_conditional_information_curves,
    "page_curve_extended_conditional_information_curves": run_page_curve_extended_conditional_information_curves,
}


def get_experiment(name: str | None):
    if not name:
        return None
    return EXPERIMENTS.get(name)


def implemented_experiments() -> list[str]:
    return sorted(EXPERIMENTS)
