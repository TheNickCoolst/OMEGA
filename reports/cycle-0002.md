# Research Cycle 0002 - T-002: Dismantle the dream: can dimensionless constants come from G, hbar, c alone?

- Date (UTC): 2026-12-18T15:14:14+00:00
- Task: T-002 (priority 2)
- Status: **completed**
- Runtime: 0.209 s
- Model backend: deterministic (rule-based-scaffold); calls=1, tokens=187, fallbacks=0
- Report files: theory theories/T-002-no-dimensionless-constant-from-g-hbar-c-alone.md; dashboard data rebuilt separately
- Next task: T-003 - Schwarzschild thermodynamics, Smarr relation and Bekenstein bound (executable); prompt: `prompts/generated/T-003-schwarzschild-thermodynamics-smarr-relation-and.md`

## Objective

Test hypothesis H-002: the fine-structure constant alpha is derivable from G, hbar, c alone. Prove or refute using exact dimensional algebra and CODATA alpha.

## Equations

- G^a hbar^b c^d dimensionless implies a=b=d=0
- alpha = e^2 / (4 pi eps_0 hbar c), alpha^-1 = 137.035999177(21)
- dimension matrix det = 2, null space = {0}

## Claims and verification evidence

| Claim | Status | Scope | Hash |
| --- | --- | --- | --- |
| C-CONST-1: Hypothesis H-002: the fine-structure constant alpha can be derived as a power-l… | **REFUTED** | Refuted for monomial dimensionless expressions in G, hbar, c. A deeper theory with new structure is not exclu… | `48f7db26bffe7920` |
| C-CONST-2: The only dimensionless product of G, hbar and c is 1 | **FORMALLY_VERIFIED** | Exact dimensional algebra. | `773519fef2d00d4b` |
| C-CONST-3: The CODATA value of alpha is not 1 | **NUMERICALLY_SUPPORTED** | Numerical consistency check on published data. | `781ed8a16a25da90` |

### C-CONST-1 - Hypothesis H-002: the fine-structure constant alpha can be derived as a power-law monomial in G, hbar and c

**Status:** REFUTED

**Statement:** There exists a dimensionless power-law monomial G^a hbar^b c^d that equals the fine-structure constant alpha.

**Assumptions:** Classical dimensional analysis with M, L, T base dimensions; alpha is dimensionless

**Scope:** Refuted for monomial dimensionless expressions in G, hbar, c. A deeper theory with new structure is not excluded.

**Engine reason:** engine: refuted by check 'refute_alpha_from_G_hbar_c': Any dimensionless monomial in G, hbar and c equals 1 (invertible dimension matrix, trivial null space). The fine-structure constant alpha = e^2/(4 pi eps_0 hbar c) is dimensionless and measured as 0.0072973525643 +- 1.1e-12 (CODATA 2022), which excludes 1 by 9.025e+11 standard uncertainties. Therefore alpha cannot be expressed as a dimensionless monomial in G, hbar, c alone.

| Check | Kind | Passed | Detail |
| --- | --- | --- | --- |
| refute_alpha_from_G_hbar_c | symbolic | yes (refutes) | Any dimensionless monomial in G, hbar and c equals 1 (invertible dimension matrix, trivial null space). The fine-structure constant alpha = e^2/(4 pi eps_0 hbar c) is dimensionless and measured as 0.0072973525643 +- 1.1… |
| interval_alpha_excludes_one | interval | yes | CODATA alpha interval [7.297352563200e-03, 7.297352565400e-03] does not contain 1 |
| critic_scope_not_a_no_go_theorem | critic | yes | Scope: the refutation applies to the stated hypothesis that alpha is a dimensionless power-law monomial in G, hbar, c alone. It is not a no-go theorem against deriving alpha from a deeper theory with additional fields, … |
| critic_agent_audit | critic | yes | Critic audit passed: status, evidence kinds, assumptions and scope are consistent. |

**Reproducibility hash:** `48f7db26bffe792037acfcaf7fc485d8d879dc2bfbead7bb54846dc45bc18067`

### C-CONST-2 - The only dimensionless product of G, hbar and c is 1

**Status:** FORMALLY_VERIFIED

**Statement:** The 3x3 dimension matrix of (G, hbar, c) has determinant 2 (in M, L, T row order). Hence its null space is trivial and G^a hbar^b c^d is dimensionless if and only if a = b = d = 0. The product is 1.

**Assumptions:** M, L, T treated as independent base dimensions; Rational exponents

**Scope:** Exact dimensional algebra.

**Engine reason:** engine: formal proof plus at least one independent check

| Check | Kind | Passed | Detail |
| --- | --- | --- | --- |
| exact_det_plus_two | exact | yes | det of the dimension matrix of (G, hbar, c) in (M,L,T) row order is 2 |
| exact_trivial_nullspace | exact | yes | SymPy nullspace of the dimension matrix is empty |
| symbolic_homogeneous_only_trivial | symbolic | yes | det(M) - 2 = 0 and linsolve(M, 0) = [(0, 0, 0)] |
| z3_no_dimensionless_G_hbar_c | z3 | yes | Z3 proves the only dimensionless integer combination of G, hbar, c is the trivial one (0,0,0) |
| critic_formal_scope | critic | yes | The theorem concerns monomials in G, hbar, c under classical dimensional analysis. It does not exclude non-monomial functions of dimensionful constants because such functions require an additional scale or parameter to … |
| critic_agent_audit | critic | yes | Critic audit passed: status, evidence kinds, assumptions and scope are consistent. |

**Reproducibility hash:** `773519fef2d00d4b1caefa16ddff4e41f2e54c50fae1551cc39b3f0f9264813e`

### C-CONST-3 - The CODATA value of alpha is not 1

**Status:** NUMERICALLY_SUPPORTED

**Statement:** alpha = 7.2973525643(11)e-3 (CODATA 2022); the uncertainty interval excludes 1 by more than 1e9 standard uncertainties.

**Assumptions:** CODATA 2022 recommended value

**Scope:** Numerical consistency check on published data.

**Engine reason:** engine: numeric evidence with at least two independent checks

| Check | Kind | Passed | Detail |
| --- | --- | --- | --- |
| numeric_alpha_product | numeric | yes | CODATA alpha * alpha^-1 = 0.999999999995694; consistency of the tabulated pair |
| numeric_alpha_not_one | numeric | yes | alpha = 0.0072973525643 is far from 1; the only dimensionless monomial in G, hbar, c is 1 |
| critic_numeric_scope | critic | yes | CODATA values are empirical inputs for this test; the test checks consistency and the numerical exclusion of 1, not a derivation of alpha. |
| critic_agent_audit | critic | yes | Critic audit passed: status, evidence kinds, assumptions and scope are consistent. |

**Reproducibility hash:** `781ed8a16a25da90afd7136bd1985b04f65beb5d4775bd24827f5446b8493ba0`


## Critic audit

- Total issues: 0
- Refuted claims: C-CONST-1

| Claim | Status before | Status after | Issues |
| --- | --- | --- | --- |
| C-CONST-1 | REFUTED | REFUTED | none |
| C-CONST-2 | FORMALLY_VERIFIED | FORMALLY_VERIFIED | none |
| C-CONST-3 | NUMERICALLY_SUPPORTED | NUMERICALLY_SUPPORTED | none |

## Discovery Agent draft (UNVERIFIED - not evidence)

- Backend: deterministic | Model: rule-based-scaffold | Latency: 0.000 s | Tokens: 187
- Status: not a scientific claim; drafts only.

```text
Deterministic scaffold (no neural model). This text is a structural echo of the request, not free-form reasoning and not evidence for any claim.
Sections seen: none.
First listed items:
- G^a hbar^b c^d dimensionless implies a=b=d=0
- alpha = e^2 / (4 pi eps_0 hbar c), alpha^-1 = 137.035999177(21)
- dimension matrix det = 2, null space = {0}
- alpha can be expressed as a dimensionless power-law monomial in G, hbar and c.
- none
Use the deterministic mathematics and verification engine for every result.
```

## Mathematics formulation review

- Equations: 3
- Verification methods: 4
- Issues: none

## Theoretical Physics review

- Claims checked: 3
- Issues: none

## Property-based checks (engine core)

- Passed: True

## Optimization profile

- Runtime: 0.125 s; max RSS: 149384 KB
- Notes: within targets: runtime 0.13s, max RSS 149384 KB
- Suggestions: none

## Infrastructure check

- Workflows present: auto-merge.yml, dashboard.yml, formal-proofs.yml, recovery.yml, research-cycle.yml, simulation.yml, verification.yml
- Issues: none

## Failed approaches recorded in this cycle

- F-001 **REFUTED**: Power-law derivation of alpha from G, hbar, c - The dimension matrix is invertible (det = 2), so the only dimensionless monomial is 1. CODATA alpha differs from 1 by more than 1e9 sigma. No such derivation exists.

## Next ideas and open questions

- List dimensionless parameters of the Standard Model and identify which new structure could generate them (T-011, proposed).
- Do not repeat power-law derivations of alpha from G, hbar, c.

## Resource usage

- Daily cycles: 2/12 (remaining today: 10)
- Runtime today: 0.474 s
- LLM calls/tokens today: 2/429

## Reproduction

```bash
python -m pytest
python scripts/verify_all.py
python scripts/run_cycle.py --task-id T-002
```

A passed check is not a physical theory. Read assumptions and scope of each claim.
