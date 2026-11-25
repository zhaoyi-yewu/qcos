<!-- 由 demo2md.py 从 tutorial_fault_tolerant_threshold/demo.py 转换 -->

Let's verify our construction for a distance $d=3$ code, for which
we expect 4 $X$-type stabilizers, 4 $Z$-type stabilizers, and
1 logical qubit encoded in 9 data qubits ($9 - 8 = 1$).

## The Pseudo-Threshold

Before sweeping over many code distances to locate the true asymptotic threshold, it is
instructive to first ask a simpler question: Is this specific code worth using at all for
my hardware? The answer is given by the *pseudo-threshold*. As seen in :ref:`Figure 1 <fig-cartoon-thresholds>`, each code distance has its own distinct pseudo-threshold,
represented by the points on the right where the individual QEC curves cross the dashed
unencoded baseline. For a single code of distance $d$, it is referred to as
$p\_{\\text{pseudo}}^{(d)}$, the physical error rate at which the encoded logical
error rate (LER) precisely equals the unencoded physical error rate, where the LER is
defined as the probability that an error persists on the encoded, logical qubit *after*
the entire QEC decoding process is applied.

Below $p\_{\\text{pseudo}}^{(d)}$, encoding actively suppresses errors, i.e., the LER
sits beneath the unencoded line, and QEC is doing *something* helpful. Above it, the extra
circuit operations introduce more noise than they correct, making the code a net liability.
Therefore, encoding with a distance-$d$ code is only worthwhile if the hardware's
physical error rate stays strictly below $p\_{\\text{pseudo}}^{(d)}$. Moreover, if
$p\_{\\text{pseudo}}^{(d)}$ decreases with increasing $d$, we can assess that
the code family is scalable, even before computing the more expensive asymptotic threshold.

For the rotated surface code, we compute the pseudo-threshold by evaluating the logical
error rate of the minimum-distance code ($d=3$) and comparing it against the raw
physical noise level. To do so, we need syndrome extraction circuits that measure all
stabilizers and return a syndrome for the decoder. For simplicity, these circuits assume
instantaneous, noiseless syndrome extraction. In real hardware, each stabilizer measurement
requires typically 4 CNOTs followed by a noisy readout, each introducing additional error
sources. This places our simulation in the *code-capacity* regime, which yields a higher
threshold than what is achievable in practice, a key difference we will quantify at the end
of the `Simulating The Threshold <#simulating-the-threshold>`\_\_ section.

The `syndrome_extraction` function below uses the stabilizers and logical operators
from the previous section to build these circuits, which are then executed on the
`default.clifford` `device <https://docs.pennylane.ai/en/latest/code/api/pennylane.devices.default_clifford.html>`\_
with depolarizing noise at a specified number of shots.

The results from the above syndrome extraction circuits are then decoded using
the minimum weight perfect matching (MWPM) decoding algorithm from the
`PyMatching <https://github.com/oscarhiggott/PyMatching>`\_\_ [^pymatching]
library, as shown below, to give the corrected syndromes $\\vec{c}$.

So overall, we model the surface code such that all the qubits independently suffer a
depolarizing error with probability (`noise_param`). We then compute the $Z$/
$X$-stabilizer syndromes from the $X$/$Z$-stabilizer measurements,
which are then decoded using the MWPM decoder defined above [^gottesman]. We additionally
measure the logical operators to obtain the values of logical observables that are used
to compute the logical errors as a final step. More specifically, the `ler_eval` function
below does this by computing the residual $\\vec{p} = \\vec{e} \\oplus \\vec{c} \\cdot \\vec{l}$.
It reconstructs the $\\vec{e} \\cdot \\vec{l}$ from the circuit output and uses the
corrected syndromes from the function above to compute the LER as
$p\_{L} = 1 - (1 - p\_{x}) * (1 - p\_{z})$.

We can now evaluate the pseudo-threshold for a given set of stabilizers and
logical operators by sweeping over a range of noise parameters and evaluating
the logical error rate.

The red dashed line is the baseline, i.e., the error rate you would see with
no error correction at all. On the right side of the graph (high noise), the
blue curve sits *above* the red line, meaning QEC is making things worse because
the extra circuit operations introduce more noise than they correct. Moving
leftward to lower physical error rates, the blue curve eventually dips
*below* the red line. That crossing point is the *pseudo-threshold* for
our distance $d=3$ code.

## Simulating The Threshold

While the pseudo-threshold we computed previously tells us when a
specific code distance starts helping, the true *asymptotic* fault-tolerant
threshold tells us something deeper for the entire code family, i.e., the
physical error rate below which we can keep improving by increasing the
code distance. Here, we sweep over distances $d = 3, 5, 7$ and a
range of depolarizing noise strengths.

We visualize the results on a log-log plot. Below the threshold, errors
are suppressed *exponentially* with increasing distance, so the curves
fan out dramatically on a logarithmic scale.

The curves for different distances cross at a single point, the *threshold*.
Because standard error models behave mathematically like a phase transition,
all logical error rates for a code family converge at this single critical
point. This creates three distinct regions, mirroring our schematic in
:ref:`Figure 1 <fig-cartoon-thresholds>`, where below the fault-tolerant threshold
(the green region), larger codes perform exponentially better; above the rightmost
pseudo-threshold (the red region), all QEC is actively harmful and raw qubits are
better, and in the transition region between them (the amber region), the noise
is too high to support the massive gate overhead of a $d=7$ code, making
it perform worse than doing nothing, while a smaller $d=3$ code carries less
overhead and can still manage to break even.

Note that this code-capacity threshold (`~15%`) is considerably higher than the
circuit-level threshold (`~0.8%`) reported in the pseudo-threshold section. This
gap arises directly from our code-capacity assumption of instantaneous, perfect
syndrome extraction; the real hardware noise would, in fact, drive the threshold
lower. Nevertheless, the qualitative picture remains the same: logical error
rate curves for increasing code distances cross at a single threshold point.

## Conclusion

In this tutorial, we demonstrated the threshold theorem in practice by simulating both
the pseudo-threshold and the asymptotic threshold for the rotated surface code. We saw
that below the threshold point $p\_{th}$, increasing the code distance $d$
leads to an exponential suppression of logical errors. Visually, this qualitative behavior
gets captured by the curves for different code distances crossing at a single distinct
point $p\_{th}$, which is the hallmark of the threshold theorem. For topological
codes like the surface code, this suppression follows the power-law relationship
$p_L \\propto C \\cdot (p / p\_{th})^{(d + 1)/2}$, where $C > 0$ is a constant.
Since the base is $p / p\_{th} < 1$, when operating below the threshold point
$p < p\_{th}$, the logical error rate $p_L$ drops exponentially as $d$
increases. Therefore, by simply engineering a larger code, we can suppress the logical
error rate to arbitrarily low levels.

As we saw earlier, our code-capacity simulations represent a theoretical upper bound;
real circuit-level thresholds are considerably lower once noisy syndrome extraction is
accounted for. Nevertheless, the qualitative picture is preserved, and the threshold
theorem guarantees that we are fighting a winnable battle. While significant engineering
challenges remain, such as scaling up the number of physical qubits and executing fast,
efficient logical operations, we can unlock the path to arbitrarily complex, reliable
quantum computations by keeping physical error rates below the threshold.

## References

```
D. Aharonov, M. Ben-Or,
"Fault-Tolerant Quantum Computation With Constant Error Rate",
`SIAM J. Comput., 38(4), 1207–1282 <https://epubs.siam.org/doi/10.1137/S0097539799359385>`__, 2008.


D. Gottesman,
"An Introduction to Quantum Error Correction and Fault-Tolerant Quantum Computation",
`arXiv:0904.2557 <https://arxiv.org/abs/0904.2557>`__, 2009.


A. G. Fowler, M. Mariantoni, J. M. Martinis, A. N. Cleland,
"Surface codes: Towards practical large-scale quantum computation",
`Phys. Rev. A 86, 032324 <https://journals.aps.org/pra/abstract/10.1103/PhysRevA.86.032324>`__, 2012.


O. Higgott,
"PyMatching: A Python package for decoding quantum codes with minimum-weight perfect matching",
`ACM Trans. Quantum Comput. 3(3), 1–16 <https://dl.acm.org/doi/10.1145/3505637>`__, 2022.
```
