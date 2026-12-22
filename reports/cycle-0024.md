# Research Cycle 0024 - T-020: Conditional entropy and mutual information curves for extended radiation partitions and larger K under toy greybody partial mixing

- Date (UTC): 2026-12-21T16:10:55+00:00
- Task: T-020 (priority 20)
- Status: **completed**
- Runtime: 86.118 s
- Model backend: deterministic (rule-based-scaffold); calls=1, tokens=495, fallbacks=0
- Report files: theory theories/T-020-extended-radiation-partitions-and-larger-k-for-c.md; dashboard data rebuilt separately
- Next task: none (None); prompt: `None`

## Objective

Extend the T-019 toy conditional entropy and mutual information curve analysis to non-contiguous radiation partitions or a larger K grid under toy greybody partial mixing, validate them with dense cross-checks at small N, and keep all physical interpretation HYPOTHESIS; strictly within the finite-dimensional toy model.

## Equations

- Conditional entropy S(A|B)=S(AB)-S(B) and mutual information I(A:B)=S(A)+S(B)-S(AB) for non-contiguous radiation partitions or extended step grids
- Toy greybody-inspired step: with probability p_mix apply a Haar-random unitary on B_{k-1}, otherwise D_k (x) I_{E_k}; p_mix in [0,1] is a declared toy parameter, not a physical greybody factor
- Seed-averaged conditional entropy and mutual information curves versus step k and p_mix at N=1024,2048 and at least one larger finite N
- Exact pure-state complement identities and direct dense cross-checks of the extended curves at small N=16..128

## Claims and verification evidence

| Claim | Status | Scope | Hash |
| --- | --- | --- | --- |
| C-PAGE-17: Extended radiation partitions and larger K preserve pure-state identities and d… | **NUMERICALLY_SUPPORTED** | Numerical finite-N toy-model statement for the tested finite-dimensional unitary model at N=1024,2048,4096 (c… | `6d20512fdaf097a8` |
| C-PAGE-18: Extended-partition and larger-K conditional entropy and mutual information curv… | **NUMERICALLY_SUPPORTED** | Numerical finite-N toy-model statement for the tested finite-dimensional unitary model at N=1024,2048,4096 (c… | `6e27eeefd8ead99c` |

### C-PAGE-17 - Extended radiation partitions and larger K preserve pure-state identities and dense cross-checks for conditional entropy and mutual information curves

**Status:** NUMERICALLY_SUPPORTED

**Statement:** In the finite-dimensional unitary toy model (d=2), the extended conditional entropy S(A|B)=S(AB)-S(B) and mutual information I(A:B)=S(A)+S(B)-S(AB) curves are tested for two declared partitions: contiguous blocks at K=10, 11, 12 (N=1024,2048,4096, seeds K=10: 16 seeds, K=11: 16 seeds, K=12: 10 seeds) and non-contiguous interleaved blocks (A = odd-indexed emitted qubits, B = even-indexed emitted qubits) at K=10, 11 (N=1024,2048, 16 fixed seeds each), all steps k=2..K-2 and p_mix in [1.00, 0.75, 0.50, 0.25, 0.00]. Each step applies a Haar-random unitary on B_{k-1} with probability p_mix and the fixed-partition diagonal unitary D_k (x) I_{E_k} otherwise. For every seed and row the pure-state complement identities S(A)=S(BD), S(B)=S(AD), S(AB)=S(D), reduced matrix errors, state-norm errors, conditional bounds -S(A)<=S(A|B)<=S(A), mutual-information nonnegativity and Araki-Lieb bounds hold within the predeclared 1e-10 tolerances (observed maxima: complement 1.33e-15, matrix 3.11e-15, norm 2.66e-15, subadditivity 4.44e-16, Araki-Lieb 4.44e-16, conditional upper/lower 4.44e-16/4.44e-16); kernel unitarity and trajectory norm stay within 1e-12 (observed 7.55e-15/1.33e-15); at p_mix=0 all entropies, conditional entropies and mutual informations are zero to the predeclared 1e-12 tolerance. Direct dense diagonalization of all six nonempty proper subsets for both partitions at K=4, 5, 6, 7 (N=16..128), all steps k=2..K-2, p_mix in [1.00, 0.75, 0.50, 0.25, 0.00] and 8 fixed seeds agrees with the full-basis Lanczos pipeline within the predeclared 1e-10 tolerances. An independent deterministic rerun on the declared 4-seed subset (20261220..20261223), K=10, 11 and the full p_mix grid for both partitions reproduces every subset mean, standard error and global error metric within 1e-12 (observed max difference 0.00e+00). This is a NUMERICALLY_SUPPORTED finite-N toy-model result only; p_mix is not a physical greybody factor.

**Assumptions:** Finite-dimensional unitary toy model: N=d^K with d=2; contiguous partition at K=10,11,12 (N=1024,2048,4096, 16 seeds for K=10,11 and 10 seeds for K=12) and interleaved non-contiguous partition at K=10,11 (N=1024,2048, 16 seeds each); fixed seed list is 20261220..20261225 for K=12 and 20261220..20261235 otherwise, p_mix grid (1.0,0.75,0.5,0.25,0.0); At each step k=1..K, B_{k-1}=B_k (x) E_k with dim E_k=2; a uniform draw u in [0,1) from the fixed seed selects a Haar-random unitary on B_{k-1} if u < p_mix, otherwise the diagonal unitary D_k (x) I_{E_k} with iid uniform phases on B_k; both branches are unitary; Fixed seed lists are identical across the K=10,11 contiguous and interleaved ensembles; K=12 uses a declared 10-seed subset; sample means and standard errors (ddof=1) are reported over seeds for each K; Contiguous partition: A=first floor(k/2) emitted qubits, B=remaining ceil(k/2) emitted qubits; interleaved partition: A=odd-indexed emitted qubits (1,3,5,...), B=even-indexed emitted qubits (2,4,...); D=B_k is the remaining black hole; all integer steps k=2..K-2 are used; Matrix-free state updates on psi_k of shape (dim B_k, dim R_k); reduced-state entropies use full-basis Lanczos tridiagonalization with deterministic starts and tolerance 1e-12; dense cross-check diagonalizes all six nonempty proper subsets explicitly for K=4..7 (N=16..128) with 8 fixed seeds for both partitions; Predeclared thresholds: pure-state complement identities, reduced matrix errors, state-norm errors and inequality violations <= 1e-10; kernel unitarity and trajectory norm <= 1e-12; p_mix=0 residuals <= 1e-12; dense/Lanczos difference <= 1e-10; deterministic-subset rerun difference <= 1e-12

**Scope:** Numerical finite-N toy-model statement for the tested finite-dimensional unitary model at N=1024,2048,4096 (contiguous K=10,11,12) and N=1024,2048 (non-contiguous interleaved K=10,11) with the declared seed counts and p_mix grid only. p_mix is a toy mixing probability, not a physical greybody factor, greybody spectrum, Hawking emission rate, metric, horizon or semiclassical calculation. No quantum-gravity or information-paradox claim is made. H-032 covers both C-PAGE-17 and C-PAGE-18 as a toy-model statement; H-018 and H-008 remain HYPOTHESIS.

**Engine reason:** engine: numeric evidence with at least two independent checks

| Check | Kind | Passed | Detail |
| --- | --- | --- | --- |
| numeric_t020_identities | numeric | yes | Conditional entropy and mutual information curves for extended radiation partitions under toy partial mixing: contiguous K=10, 11, 12 (K=10:16 seeds, K=11:16 seeds, K=12:10 seeds); interleaved K=10, 11 (K=10:16 seeds, K… |
| numeric_t020_dense_crosscheck | numeric | yes | Direct dense cross-check of conditional entropy and mutual information curves for both contiguous and interleaved partitions at K=4, 5, 6, 7 (N=16..128), all steps k=2..K-2, p_mix in [1.00, 0.75, 0.50, 0.25, 0.00] and 8… |
| numeric_t020_standard_errors | numeric | yes | Standard errors over the fixed seeds declared per partition and K (contiguous K=10, 11, 12 (K=10:16 seeds, K=11:16 seeds, K=12:10 seeds); interleaved K=10, 11 (K=10:16 seeds, K=11:16 seeds)) use ddof=1 for every subset … |
| numeric_t020_deterministic_rerun | numeric | yes | Independent deterministic rerun of the declared subset of extended conditional/MI analyses for both contiguous and interleaved partitions over 4 fixed seeds (20261220..20261223), K=10, 11 and p_mix in [1.00, 0.75, 0.50,… |
| critic_t020_toy_model_scope | critic | yes | All extended conditional entropy and mutual information curves are finite-dimensional toy-model quantities on pure states of N=d^K with d=2, K=10,11,12 (N=1024,2048,4096) for the contiguous partition and K=10,11 (N=1024… |
| critic_t020_partition_definitions_and_bounds | critic | yes | Two declared partitions are used: contiguous A=first floor(k/2) emitted qubits, B=remaining ceil(k/2) emitted qubits; interleaved A=odd-indexed emitted qubits, B=even-indexed emitted qubits (non-contiguous for k>=3). In… |
| critic_agent_audit | critic | yes | Critic audit passed: status, evidence kinds, assumptions and scope are consistent. |

**Reproducibility hash:** `6d20512fdaf097a8b0fb95054641221d7d07c6343da7e175c8b07e10a969c5b4`

### C-PAGE-18 - Extended-partition and larger-K conditional entropy and mutual information curves grow strictly with p_mix and with step k under toy partial mixing

**Status:** NUMERICALLY_SUPPORTED

**Statement:** In the finite-dimensional unitary toy model (d=2) with contiguous K=10, 11, 12 (N=1024,2048,4096; seeds K=10: 16 seeds, K=11: 16 seeds, K=12: 10 seeds) and interleaved K=10, 11 (N=1024,2048, 16 seeds), all steps k=2..K-2 and p_mix in [1.00, 0.75, 0.50, 0.25, 0.00], the seed-averaged subset entropies S(A), S(B), S(AB) and mutual information I(A:B) increase strictly with p_mix at every (partition,K,k) row: every adjacent difference is positive with combined z >= 0.25 (smallest observed z=0.345 at contiguous K=12 k=3 s_b 0.50->0.75). The p_mix sequences at p_mix=[0.00, 0.25, 0.50, 0.75, 1.00] are: contiguous K=10 k=2: S_A 0.0000->0.0864->0.2593->0.5185->0.6916, I(A:B) 0.0000->0.0008->0.0012->0.0033->0.0044, min z=0.54; contiguous K=10 k=3: S_A 0.0000->0.0864->0.2593->0.5185->0.6916, I(A:B) 0.0000->0.0026->0.0073->0.0157->0.0195, min z=1.05; contiguous K=10 k=4: S_A 0.0000->0.3875->0.7762->1.1633->1.3787, I(A:B) 0.0000->0.0250->0.0539->0.0876->0.1035, min z=1.20; contiguous K=10 k=5: S_A 0.0000->0.3875->0.7762->1.1633->1.3787, I(A:B) 0.0000->0.1118->0.2372->0.3833->0.4607, min z=1.39; contiguous K=10 k=6: S_A 0.0000->0.7283->1.3706->1.8361->2.0508, I(A:B) 0.0000->0.4712->0.9172->1.2711->1.4510, min z=1.25; contiguous K=10 k=7: S_A 0.0000->0.7283->1.3706->1.8361->2.0508, I(A:B) 0.0000->0.9760->1.8261->2.4015->2.6525, min z=1.25; contiguous K=10 k=8: S_A 0.0000->1.1342->1.9671->2.4510->2.6532, I(A:B) 0.0000->1.7716->3.0220->3.6728->3.9254, min z=1.08; contiguous K=11 k=2: S_A 0.0000->0.0866->0.2598->0.5192->0.6924, I(A:B) 0.0000->0.0003->0.0007->0.0016->0.0021, min z=1.00; contiguous K=11 k=3: S_A 0.0000->0.0866->0.2598->0.5192->0.6924, I(A:B) 0.0000->0.0016->0.0043->0.0080->0.0106, min z=1.02; contiguous K=11 k=4: S_A 0.0000->0.2160->0.6914->1.1665->1.3825, I(A:B) 0.0000->0.0079->0.0261->0.0446->0.0551, min z=1.03; contiguous K=11 k=5: S_A 0.0000->0.2160->0.6914->1.1665->1.3825, I(A:B) 0.0000->0.0329->0.1073->0.1888->0.2326, min z=1.10; contiguous K=11 k=6: S_A 0.0000->0.4733->1.2041->1.8059->2.0643, I(A:B) 0.0000->0.1785->0.4789->0.7718->0.9119, min z=1.54; contiguous K=11 k=7: S_A 0.0000->0.4733->1.2041->1.8059->2.0643, I(A:B) 0.0000->0.4722->1.1975->1.8069->2.0655, min z=1.55; contiguous K=11 k=8: S_A 0.0000->0.8536->1.7837->2.4598->2.7099, I(A:B) 0.0000->1.1305->2.2817->3.0765->3.3569, min z=1.39; contiguous K=11 k=9: S_A 0.0000->0.8536->1.7837->2.4598->2.7099, I(A:B) 0.0000->1.5105->3.0834->4.1709->4.5475, min z=1.62; contiguous K=12 k=2: S_A 0.0000->0.0693->0.2772->0.5542->0.6928, I(A:B) 0.0000->0.0001->0.0006->0.0012->0.0015, min z=0.60; contiguous K=12 k=3: S_A 0.0000->0.0693->0.2772->0.5542->0.6928, I(A:B) 0.0000->0.0007->0.0024->0.0048->0.0060, min z=0.34; contiguous K=12 k=4: S_A 0.0000->0.3464->0.8307->1.1766->1.3841, I(A:B) 0.0000->0.0061->0.0157->0.0229->0.0269, min z=0.46; contiguous K=12 k=5: S_A 0.0000->0.3464->0.8307->1.1766->1.3841, I(A:B) 0.0000->0.0256->0.0635->0.0978->0.1151, min z=0.48; contiguous K=12 k=6: S_A 0.0000->0.7602->1.4508->1.7952->2.0713, I(A:B) 0.0000->0.1401->0.2971->0.4135->0.4835, min z=1.02; contiguous K=12 k=7: S_A 0.0000->0.7602->1.4508->1.7952->2.0713, I(A:B) 0.0000->0.4848->0.9766->1.2690->1.4727, min z=0.87; contiguous K=12 k=8: S_A 0.0000->1.2383->2.0591->2.4689->2.7419, I(A:B) 0.0000->1.2433->2.0603->2.4678->2.7429, min z=0.87; contiguous K=12 k=9: S_A 0.0000->1.2383->2.0591->2.4689->2.7419, I(A:B) 0.0000->1.9451->3.1188->3.6475->4.0122, min z=0.84; contiguous K=12 k=10: S_A 0.0000->1.7620->2.6938->3.0799->3.3408, I(A:B) 0.0000->2.9996->4.4268->4.9389->5.2990, min z=0.60; interleaved K=10 k=2: S_A 0.0000->0.0864->0.2593->0.5185->0.6916, I(A:B) 0.0000->0.0008->0.0012->0.0033->0.0044, min z=0.54; interleaved K=10 k=3: S_A 0.0000->0.4314->0.8626->1.2062->1.3791, I(A:B) 0.0000->0.0051->0.0101->0.0182->0.0197, min z=0.63; interleaved K=10 k=4: S_A 0.0000->0.4314->0.8626->1.2062->1.3791, I(A:B) 0.0000->0.0269->0.0571->0.0898->0.1038, min z=1.01; interleaved K=10 k=5: S_A 0.0000->0.9378->1.4940->1.8762->2.0486, I(A:B) 0.0000->0.1331->0.2632->0.3946->0.4602, min z=1.01; interleaved K=10 k=6: S_A 0.0000->0.9378->1.4940->1.8762->2.0486, I(A:B) 0.0000->0.5084->0.9376->1.2731->1.4469, min z=1.14; interleaved K=10 k=7: S_A 0.0000->1.4754->2.1156->2.4811->2.6445, I(A:B) 0.0000->1.1900->1.9685->2.4402->2.6435, min z=1.14; interleaved K=10 k=8: S_A 0.0000->1.4754->2.1156->2.4811->2.6445, I(A:B) 0.0000->2.0587->3.1105->3.6837->3.9134, min z=1.08; interleaved K=11 k=2: S_A 0.0000->0.0866->0.2598->0.5192->0.6924, I(A:B) 0.0000->0.0003->0.0007->0.0016->0.0021, min z=1.00; interleaved K=11 k=3: S_A 0.0000->0.3455->0.7777->1.1663->1.3824, I(A:B) 0.0000->0.0019->0.0059->0.0093->0.0104, min z=0.98; interleaved K=11 k=4: S_A 0.0000->0.3455->0.7777->1.1663->1.3824, I(A:B) 0.0000->0.0090->0.0279->0.0456->0.0551, min z=1.00; interleaved K=11 k=5: S_A 0.0000->0.8580->1.4600->1.8495->2.0636, I(A:B) 0.0000->0.0441->0.1197->0.1942->0.2319, min z=1.00; interleaved K=11 k=6: S_A 0.0000->0.8580->1.4600->1.8495->2.0636, I(A:B) 0.0000->0.2049->0.5018->0.7769->0.9091, min z=1.01; interleaved K=11 k=7: S_A 0.0000->1.3506->2.1157->2.5015->2.7095, I(A:B) 0.0000->0.6229->1.3200->1.8466->2.0597, min z=1.01; interleaved K=11 k=8: S_A 0.0000->1.3506->2.1157->2.5015->2.7095, I(A:B) 0.0000->1.3659->2.4451->3.1005->3.3543, min z=1.17; interleaved K=11 k=9: S_A 0.0000->1.7952->2.6539->3.0335->3.2137, I(A:B) 0.0000->2.2360->3.6219->4.3074->4.5404, min z=1.17. For every p_mix >= 0.50 row S(A), S(B), S(AB) have mean >= 0.1 with relative standard error <= 45% (observed minimum mean 0.2593, maximum relative SEM 40.8%), and I(A:B) has mean >= 0.0005 with relative standard error <= 45% (observed minimum mean 0.0006, maximum relative SEM 42.5%). At the 0.25 grid point the smaller K=12 sample has rare step-1 mixing and larger seed noise, reported explicitly: subset means stay >= 0.05 (observed minimum 0.0693, maximum relative SEM 100.0%) and I(A:B) means stay >= 5e-05 (observed minimum 0.00007, maximum relative SEM 100.0%). At p_mix=1 I(A:B) increases strictly with step k for every partition and K: contiguous K=10: I(A:B) means 0.0044->0.0195->0.1035->0.4607->1.4510->2.6525->3.9254, min step z=9.91; contiguous K=11: I(A:B) means 0.0021->0.0106->0.0551->0.2326->0.9119->2.0655->3.3569->4.5475, min step z=14.59; contiguous K=12: I(A:B) means 0.0015->0.0060->0.0269->0.1151->0.4835->1.4727->2.7429->4.0122->5.2990, min step z=9.25; interleaved K=10: I(A:B) means 0.0044->0.0197->0.1038->0.4602->1.4469->2.6435->3.9134, min step z=11.15; interleaved K=11: I(A:B) means 0.0021->0.0104->0.0551->0.2319->0.9091->2.0597->3.3543->4.5404, min step z=12.17 (every adjacent step difference has combined z >= 2.0). No claim is made for other partitions, other K, continuous k or asymptotically large N. This is a NUMERICALLY_SUPPORTED finite-N toy-model result only; p_mix is not a physical greybody factor.

**Assumptions:** Finite-dimensional unitary toy model: N=d^K with d=2; contiguous K=10,11,12 (N=1024,2048,4096, 16 seeds for K=10,11 and 10 seeds for K=12) and interleaved non-contiguous partition K=10,11 (N=1024,2048, 16 seeds each); p_mix grid (1.0,0.75,0.5,0.25,0.0); At each step k=1..K, B_{k-1}=B_k (x) E_k with dim E_k=2; a uniform draw u in [0,1) from the fixed seed selects a Haar-random unitary on B_{k-1} if u < p_mix, otherwise the diagonal unitary D_k (x) I_{E_k} with iid uniform phases on B_k; both branches are unitary; Fixed seeds are 20261220..20261245 for K=10,11 (16 seeds) and 20261220..20261229 for K=12 (10 seeds); sample means and standard errors (ddof=1) are reported over seeds for each K; Contiguous partition: A=first floor(k/2) emitted qubits, B=remaining ceil(k/2) emitted qubits; interleaved partition: A=odd-indexed emitted qubits, B=even-indexed emitted qubits; D=B_k is the remaining black hole; all integer steps k=2..K-2 are used; Matrix-free state updates on psi_k of shape (dim B_k, dim R_k); reduced-state entropies use full-basis Lanczos tridiagonalization with deterministic starts and tolerance 1e-12; conditional entropy S(A|B)=S(AB)-S(B) and mutual information I(A:B)=S(A)+S(B)-S(AB); Predeclared thresholds: adjacent p_mix increase combined z >= 0.25; for p_mix >= 0.50 subset mean >= 0.1 and MI mean >= 0.0005 with relative standard errors <= 45% / 45%; for 0 < p_mix < 0.50 subset mean >= 0.05 and MI mean >= 5e-05 with the observed seed noise reported explicitly; p_mix=1 step-k MI increase combined z >= 2.0 for every partition and K

**Scope:** Numerical finite-N toy-model statement for the tested finite-dimensional unitary model at N=1024,2048,4096 (contiguous K=10,11,12) and N=1024,2048 (non-contiguous interleaved K=10,11), declared seed counts and p_mix grid only. p_mix is a toy mixing probability, not a physical greybody factor, greybody spectrum, Hawking emission rate, metric, horizon or semiclassical calculation. The 0.25 grid-point seed noise at K=12 is reported explicitly and not hidden. No quantum-gravity or information-paradox claim is made. H-032 covers both C-PAGE-17 and C-PAGE-18 as a toy-model statement; H-018 and H-008 remain HYPOTHESIS.

**Engine reason:** engine: numeric evidence with at least two independent checks

| Check | Kind | Passed | Detail |
| --- | --- | --- | --- |
| numeric_t020_p_mix_dependence | numeric | yes | At every (partition,K,k) row over contiguous K=10, 11, 12 (K=10:16 seeds, K=11:16 seeds, K=12:10 seeds); interleaved K=10, 11 (K=10:16 seeds, K=11:16 seeds), steps k=2..K-2 and p_mix in [0.00, 0.25, 0.50, 0.75, 1.00], t… |
| numeric_t020_curve_signals | numeric | yes | Nonzero curve signals over contiguous K=10, 11, 12 (K=10:16 seeds, K=11:16 seeds, K=12:10 seeds); interleaved K=10, 11 (K=10:16 seeds, K=11:16 seeds) and all steps k=2..K-2: for every p_mix >= 0.50 row the seed-averaged… |
| numeric_t020_standard_errors | numeric | yes | Standard errors over the fixed seeds declared per partition and K (contiguous K=10, 11, 12 (K=10:16 seeds, K=11:16 seeds, K=12:10 seeds); interleaved K=10, 11 (K=10:16 seeds, K=11:16 seeds)) use ddof=1 for every subset … |
| numeric_t020_deterministic_rerun | numeric | yes | Independent deterministic rerun of the declared subset of extended conditional/MI analyses for both contiguous and interleaved partitions over 4 fixed seeds (20261220..20261223), K=10, 11 and p_mix in [1.00, 0.75, 0.50,… |
| critic_t020_toy_model_scope | critic | yes | All extended conditional entropy and mutual information curves are finite-dimensional toy-model quantities on pure states of N=d^K with d=2, K=10,11,12 (N=1024,2048,4096) for the contiguous partition and K=10,11 (N=1024… |
| critic_t020_partition_definitions_and_bounds | critic | yes | Two declared partitions are used: contiguous A=first floor(k/2) emitted qubits, B=remaining ceil(k/2) emitted qubits; interleaved A=odd-indexed emitted qubits, B=even-indexed emitted qubits (non-contiguous for k>=3). In… |
| critic_t020_partition_and_k_comparison_scope | critic | yes | The p_mix ordering and nonzero signals are checked at every (partition,K,k) row for both partitions, all integer steps k=2..K-2 and the full p_mix grid, so the p_mix dependence is tested separately at every partition, K… |
| critic_agent_audit | critic | yes | Critic audit passed: status, evidence kinds, assumptions and scope are consistent. |

**Reproducibility hash:** `6e27eeefd8ead99ca314139df7709f7d026201babcedb55cb550f79f75a43349`


## Critic audit

- Total issues: 0
- Refuted claims: none

| Claim | Status before | Status after | Issues |
| --- | --- | --- | --- |
| C-PAGE-17 | NUMERICALLY_SUPPORTED | NUMERICALLY_SUPPORTED | none |
| C-PAGE-18 | NUMERICALLY_SUPPORTED | NUMERICALLY_SUPPORTED | none |

## Discovery Agent draft (UNVERIFIED - not evidence)

- Backend: deterministic | Model: rule-based-scaffold | Latency: 0.000 s | Tokens: 495
- Status: not a scientific claim; drafts only.

```text
Deterministic scaffold (no neural model). This text is a structural echo of the request, not free-form reasoning and not evidence for any claim.
Sections seen: none.
First listed items:
- Conditional entropy S(A|B)=S(AB)-S(B) and mutual information I(A:B)=S(A)+S(B)-S(AB) for non-contiguous radiation partitions or extended step grids
- Toy greybody-inspired step: with probability p_mix apply a Haar-random unitary on B_{k-1}, otherwise D_k (x) I_{E_k}; p_mix in [0,1] is a declared toy parameter, not a physical greybody factor
- Seed-averaged conditional entropy and mutual information curves versus step k and p_mix at N=1024,2048 and at least one larger finite N
- Exact pure-state complement identities and direct dense cross-checks of the extended curves at small N=16..128
- Under toy greybody partial mixing, seed-averaged conditional entropy and mutual information curves for extended radiation partitions vary with step k and p_mix at N=1024,2048 and larger finite N while all identities hold to numerical precision.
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

- Runtime: 86.087 s; max RSS: 808337408 KB
- Notes: max RSS 808337408 KB exceeds 1.5 GB
- Suggestions: avoid dense N x N matrices above N=3000; use sparse or Lanczos methods

## Infrastructure check

- Workflows present: auto-merge.yml, dashboard.yml, formal-proofs.yml, recovery.yml, research-cycle.yml, simulation.yml, tests.yml, verification.yml
- Issues: none

## Failed approaches recorded in this cycle

- None in this cycle.

## Next ideas and open questions

- Test a three-block radiation split A|B|C for conditional entropy and mutual information curves with matrix-free Lanczos entropies and dense cross-checks at small N.
- Compare alternative fixed-partition kernel phases or non-unitary reset controls for extended-partition conditional entropy and mutual information curves within the toy model only.
- Test larger K or alternative non-contiguous partitions at fixed small seed counts with predeclared statistical power analysis.

## Resource usage

- Daily cycles: 5/12 (remaining today: 7)
- Runtime today: 555.890 s
- LLM calls/tokens today: 5/2495

## Reproduction

```bash
python -m pytest
python scripts/verify_all.py
python scripts/run_cycle.py --task-id T-020
```

A passed check is not a physical theory. Read assumptions and scope of each claim.
