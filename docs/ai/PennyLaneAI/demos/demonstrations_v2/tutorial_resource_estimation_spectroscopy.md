<!-- 由 demo2md.py 从 tutorial_resource_estimation_spectroscopy/demo.py 转换 -->

Trotterization
^^^^^^^^^^^^^^
With the Hamiltonian defined, we move to the time evolution. This requires determining the total time of evolution
and the number of Trotter steps needed to keep the Trotter error within our pre-determined bounds.

Following the analysis in Fomichev et al. (2025) [^Fomichev2025], we adopt a $2^{nd}$ order `Trotter-Suzuki product formula <https://pennylane.ai/codebook/hamiltonian-simulation/trotterization>`\_.
The total simulation time is determined by the desired spectral resolution, while the time step $\\Delta t$
is derived from the error budget.

XAS Circuit Construction
^^^^^^^^^^^^^^^^^^^^^^^^
Having established the Hamiltonian structure and the Trotter step count, we are now
ready to estimate resources for the complete algorithm.

We assemble the complete XAS workflow as shown in the Hadamard test circuit, by
combining state preparation, the Hadamard test structure, and controlled time evolution.

For the initial state preparation, we adopt the **Sum of Slaters** method [^SOSStatePrep2024], which
prepares in the quantum register an approximation to the ground state wavefunction, obtained by
discarding Slater determinants below a coefficient tolerance.
For this demo, we assume a truncation level that yields $1 \\times 10^4$ surviving determinants (`num_slaters=1e4`).
The cost of this approach depends on two major subroutines: :class:`~.pennylane.estimator.templates.QROM` to load the determinants,
and :class:`~.pennylane.estimator.templates.QROMStatePreparation` to prepare the
superposition.

Estimating the Resources
^^^^^^^^^^^^^^^^^^^^^^^^
With the circuit fully defined, we turn to resource estimation. Before generating counts, however,
we must select an implementation strategy for the rotation gates, as this choice heavily influences
the final resource overhead.

By default, PennyLane's :mod:`estimator <pennylane.estimator>` provides the resources
for rotation gate synthesis using Repeat-Until-Success circuits [^Alex2014],
which decompose rotations into sequences of probabilistic T-gates. While effective for general circuits,
the algorithm in Fomichev et al. (2025) [^Fomichev2025] used instead the `phase gradient method <https://pennylane.ai/compilation/phase-gradient/>`\_\_ proposed
by Craig Gidney [^Gidney2018].

The phase gradient trick is algorithmically superior for this application because it allows
us to implement rotations with deterministic cost using arithmetic, rather than relying on
probabilistic synthesis sequences. This results in better scaling as the precision requirements increase.
This method relies on a specific
resource state (the phase gradient state) that encodes phase information in its amplitudes.
A unique mathematical property of this state is that adding an integer $k$ to the register
mathematically induces a phase rotation of angle $\\theta \\propto k$.
Therefore, the cost of a rotation becomes identical to the cost of a quantum adder.

To adopt this more efficient strategy, we configure the estimator to use the phase gradient trick
with the use of a :class:`pennylane.estimator.resource_config.ResourceConfig`.

Let's visualize how these initial estimates scale with the system size.

The plot illustrates the effectiveness of our optimization strategy. We observe a consistent
reduction in resource requirements as we apply each layer of optimization.
The efficient orbital rotation provides improvements compared to the baseline,
and use of the double phase trick further depresses the Toffoli count. This stepwise
reduction validates the importance of matching the gate synthesis strategy to specific algorithmic
requirements, engineering a lower simulation cost by targeting dominant bottlenecks.

## Photodynamic Therapy Applications

Having shown how to estimate resources for an XAS spectroscopic workflow, let's see how we can
apply these tools to a different application: **Photodynamic Therapy (PDT)**.
Here, we need to estimate the cumulative absorption for a strongly correlated photosensitizer molecule [^Zhou2025].

This application requires a different algorithmic approach. In XAS, we simulated the system's time evolution
using Trotterization to recover the full spectrum. In PDT, we will instead employ a spectral filtering approach
to directly read out how much of the spectral internsity falls within a predetermined window (typically 700–850 nm).

To do the filtering, we will use [generalized quantum signal processing (GQSP)](demos/tutorial_estimator_hamiltonian_simulation_gqsp),
combining it with a qubitization-based
time evolution implementation. Specifically, we will use a walk operator constructed from the tensor hypercontracted
Hamiltonian, which allows for a highly compact block encoding. As with XAS, we can use the
`compact Hamiltonian <https://docs.pennylane.ai/en/stable/code/api/pennylane.estimator.compact_hamiltonian.THCHamiltonian.html>`\_\_
representation to skip the expensive Hamiltonian construction. As an example, let's use the 11-orbital BODIPY system studied
in Zhou et al. (2025) [^Zhou2025].

The estimated resources of 177 qubits and $1.96 \\times 10^7$ Toffoli gates
align with the reference values of 177 qubits and $2.72 \\times 10^7$ Toffoli gates.
The small differences can be attributed to different tunable parameters being used.
We encourage you to explore further by testing other systems from the reference or analyzing how the resources scale
with different error budgets, using the parameter tuning techniques detailed in our
[qubitization demo](demos/tutorial_re_for_qubitizedQPE), or even by trying to use
Trotterization instead.

## Conclusion

In this demo, we showed how to perform end-to-end resource estimation for two distinct spectroscopic paradigms:
the time-domain simulation of X-ray absorption (XAS) and the spectral filtering approach for photodynamic therapy (PDT).

While PennyLane's resource :mod:`estimator <pennylane.estimator>` was able to give us initial estimates with
minimum input information---including only a high-level description of the Hamiltonian!---we also showed how
versatile it can be. Moving beyond the standard implementations, we were able to quickly and easily implement
algorithmic optimizations from the literature, namely the phase gradient trick and a specialized basis rotation implementation,
and immediately see their impact on the resource counts.

This capability to get rough, black-box estimates quickly, combined with being able to easily refine and improve them,
is a fundamental design principle behind resource estimation in PennyLane, where our goal is to enable a broad range
of researchers to design highly performant algorithmic workflows for their chosen quantum applications.

## References

Stepan Fomichev et al., “Fast simulations of X-ray absorption spectroscopy

(2025) <https://arxiv.org/abs/2506.15784>\`\_\_.

Ignacio Laoiza et al., "Simulating near-infrared spectroscopy on a quantum computer for enhanced chemical detection".
`arXiv preprint arXiv:2504.10602 (2025) <https://arxiv.org/abs/2504.10602>`\_\_.

Alexander Kunitsa et al., "Quantum Simulation of Electron Energy Loss Spectroscopy for Battery Materials".
`arXiv preprint arXiv:2508.15935 (2025) <https://arxiv.org/abs/2508.15935>`\_\_.

Stepan Fomichev et al., "Initial state preparation for quantum chemistry on quantum computers".
`arXiv preprint arXiv:2310.18410v2 (2024) <https://arxiv.org/abs/2310.18410v2>`\_\_.
