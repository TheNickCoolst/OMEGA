# Research Cycle 0006 - T-006: Global Noether current and local U(1) gauge invariance

- Date (UTC): 2026-12-18T14:45:40+00:00
- Task: T-006 (priority 6)
- Status: **completed**
- Runtime: 1.003 s
- Model backend: deterministic (rule-based-scaffold); calls=1, tokens=321, fallbacks=0
- Report files: theory theories/T-006-global-and-local-u-1-symmetry.md; dashboard data rebuilt separately
- Next task: T-007 - Thermodynamic derivation of the Einstein equations (Jacobson route) (implementation); prompt: `prompts/generated/T-007-thermodynamic-derivation-of-the-einstein-equatio.md`

## Objective

Verify symbolically the conserved U(1) Noether current of a complex scalar doublet and show that local phase invariance requires a gauge connection.

## Equations

- L = (1/2)[(d_t phi1)^2 + (d_t phi2)^2 - (d_x phi1)^2 - (d_x phi2)^2] - (m^2/2)(phi1^2 + phi2^2)
- j^t = phi1 d_t phi2 - phi2 d_t phi1, j^x = phi2 d_x phi1 - phi1 d_x phi2
- D_mu = d_mu + i q A_mu, A_mu -> A_mu - d_mu alpha
- L_gauged = (1/2) sum_a (D_t phi_a)^2 - (1/2) sum_a (D_x phi_a)^2 - (m^2/2) sum_a phi_a^2 - (1/4) F_tx^2

## Claims and verification evidence

| Claim | Status | Scope | Hash |
| --- | --- | --- | --- |
| C-GAUGE-1: The free complex scalar field has a conserved U(1) Noether current on-shell | **FORMALLY_VERIFIED** | Standard Noether theorem verified symbolically for the free complex scalar. Does not derive the existence of … | `3a5da3bbc6e650ba` |
| C-GAUGE-2: Local U(1) phase invariance requires a gauge connection; the minimal gauged sca… | **FORMALLY_VERIFIED** | Minimal-coupling argument in a toy Abelian model. It shows how local phase invariance requires a connection; … | `482afb11b1783198` |

### C-GAUGE-1 - The free complex scalar field has a conserved U(1) Noether current on-shell

**Status:** FORMALLY_VERIFIED

**Statement:** In 1+1 dimensions, L = (1/2)[(d_t phi1)^2 + (d_t phi2)^2 - (d_x phi1)^2 - (d_x phi2)^2] - (m^2/2)(phi1^2+phi2^2) is invariant under constant phase rotations (phi1, phi2) -> (phi1 cos a - phi2 sin a, phi1 sin a + phi2 cos a). The Noether current j^t = phi1 d_t phi2 - phi2 d_t phi1, j^x = phi2 d_x phi1 - phi1 d_x phi2 satisfies d_t j^t + d_x j^x = phi1 EOM2 - phi2 EOM1, which vanishes on-shell.

**Assumptions:** Classical field theory in 1+1 Minkowski dimensions; Real scalar doublet representation of U(1); Smooth fields, m > 0

**Scope:** Standard Noether theorem verified symbolically for the free complex scalar. Does not derive the existence of gauge fields.

**Engine reason:** engine: exact symbolic derivation with independent exact/interval confirmation

| Check | Kind | Passed | Detail |
| --- | --- | --- | --- |
| symbolic_global_invariance | symbolic | yes | constant U(1) phase rotation: δL = 0 |
| symbolic_divergence_identity | symbolic | yes | ∂_t j^t + ∂_x j^x = phi1 EOM2 - phi2 EOM1 exactly |
| symbolic_on_shell_conservation | symbolic | yes | on-shell EOM1 = EOM2 = 0 implies ∂_μ j^μ = 0 |
| exact_rotating_wave_solution | exact | yes | φ1=A cos(kx-ωt), φ2=A sin(kx-ωt) with ω²=k²+m² solves the EOM and has constant j^t=A²ω, j^x=A²k |
| critic_noether_scope | critic | yes | Scope: classical free complex scalar in 1+1 dimensions. The conserved current is the standard U(1) current. It does not by itself imply that a gauge field exists or that U(1) is selected by nature. |
| critic_agent_audit | critic | yes | Critic audit passed: status, evidence kinds, assumptions and scope are consistent. |

**Reproducibility hash:** `3a5da3bbc6e650baf4a204b2c52a34f89903fa058d7daca9bb840219e97ede54`

### C-GAUGE-2 - Local U(1) phase invariance requires a gauge connection; the minimal gauged scalar Lagrangian is locally invariant

**Status:** FORMALLY_VERIFIED

**Statement:** Under a spacetime-dependent phase rotation with infinitesimal angle alpha(t,x), the ungauged kinetic term changes by terms proportional to d_t alpha and d_x alpha and is not invariant. Introducing A_mu with D_mu = d_mu + i q A_mu and the transformation A_mu -> A_mu - d_mu alpha makes the gauged Lagrangian L = (1/2) sum_a (D_t phi_a)^2 - (1/2) sum_a (D_x phi_a)^2 - (m^2/2) sum_a phi_a^2 - (1/4) F_tx^2 invariant to first order in alpha for arbitrary alpha(t,x).

**Assumptions:** 1+1D real scalar doublet with U(1) charge q; Infinitesimal gauge transformation; A_mu is a connection, not a physical polarization

**Scope:** Minimal-coupling argument in a toy Abelian model. It shows how local phase invariance requires a connection; it does not explain the Standard Model gauge group, charge quantisation or coupling values.

**Engine reason:** engine: exact symbolic derivation with independent exact/interval confirmation

| Check | Kind | Passed | Detail |
| --- | --- | --- | --- |
| symbolic_gauged_local_invariance | symbolic | yes | gauged Lagrangian is invariant under δφ = q α J φ, δA_μ = -∂_μ α with arbitrary α(t,x) |
| exact_naive_not_invariant | exact | yes | ungauged kinetic term varies under local phase by terms proportional to d_t alpha and d_x alpha; it is not locally invariant |
| symbolic_global_invariance_again | symbolic | yes | when α is constant the derivative terms vanish and the ungauged Lagrangian is invariant |
| critic_gauge_scope | critic | yes | Scope: 1+1D Abelian Higgs model with real scalar doublet. The check demonstrates minimal coupling: local phase invariance requires a connection A_μ. It does not explain why the Standard Model gauge group is SU(3)xSU(2)x… |
| critic_agent_audit | critic | yes | Critic audit passed: status, evidence kinds, assumptions and scope are consistent. |

**Reproducibility hash:** `482afb11b17831986301035a0968d7e8ca46ea3deef17e056138dd40a36cc9cc`


## Critic audit

- Total issues: 0
- Refuted claims: none

| Claim | Status before | Status after | Issues |
| --- | --- | --- | --- |
| C-GAUGE-1 | FORMALLY_VERIFIED | FORMALLY_VERIFIED | none |
| C-GAUGE-2 | FORMALLY_VERIFIED | FORMALLY_VERIFIED | none |

## Discovery Agent draft (UNVERIFIED - not evidence)

- Backend: deterministic | Model: rule-based-scaffold | Latency: 0.000 s | Tokens: 321
- Status: not a scientific claim; drafts only.

```text
Deterministic scaffold (no neural model). This text is a structural echo of the request, not free-form reasoning and not evidence for any claim.
Sections seen: none.
First listed items:
- L = (1/2)[(d_t phi1)^2 + (d_t phi2)^2 - (d_x phi1)^2 - (d_x phi2)^2] - (m^2/2)(phi1^2 + phi2^2)
- j^t = phi1 d_t phi2 - phi2 d_t phi1, j^x = phi2 d_x phi1 - phi1 d_x phi2
- D_mu = d_mu + i q A_mu, A_mu -> A_mu - d_mu alpha
- L_gauged = (1/2) sum_a (D_t phi_a)^2 - (1/2) sum_a (D_x phi_a)^2 - (m^2/2) sum_a phi_a^2 - (1/4) F_tx^2
- Local U(1) phase invariance requires a gauge connection.
- Power-law derivation of alpha from G, hbar, c: The dimension matrix is invertible (det = 2), so the only dimensionless monomial is 1. CODATA alpha differs from 1 by more than 1e9 sigma. No such derivation exists.
Use the deterministic mathematics and verification engine for every result.
```

## Mathematics formulation review

- Equations: 4
- Verification methods: 4
- Issues: none

## Theoretical Physics review

- Claims checked: 2
- Issues: none

## Property-based checks (engine core)

- Passed: True

## Optimization profile

- Runtime: 0.941 s; max RSS: 124796 KB
- Notes: within targets: runtime 0.94s, max RSS 124796 KB
- Suggestions: none

## Infrastructure check

- Workflows present: auto-merge.yml, dashboard.yml, formal-proofs.yml, recovery.yml, research-cycle.yml, simulation.yml, verification.yml
- Issues: none

## Failed approaches recorded in this cycle

- None in this cycle.

## Next ideas and open questions

- Generalise to non-Abelian Yang-Mills and verify the F_ab F^ab invariance symbolically.
- Couple the gauge field to gravity and study the origin of gauge/gravity duality (long-term).

## Resource usage

- Daily cycles: 6/12 (remaining today: 6)
- Runtime today: 3.704 s
- LLM calls/tokens today: 6/1593

## Reproduction

```bash
python -m pytest
python scripts/verify_all.py
python scripts/run_cycle.py --task-id T-006
```

A passed check is not a physical theory. Read assumptions and scope of each claim.
