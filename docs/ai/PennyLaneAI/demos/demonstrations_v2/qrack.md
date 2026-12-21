<!-- 由 demo2md.py 从 qrack/demo.py 转换 -->

QJIT compilation with Qrack and Catalyst

`Qrack <https://github.com/unitaryfund/qrack>`\_\_ is a GPU-accelerated quantum
computer simulator with many novel optimizations, and `PyQrack <https://github.com/unitaryfund/pyqrack>`\_\_ is its Python wrapper, written in
pure (`ctypes`) Python language standard. Founded in 2017 by Dan Strano and
Benn Bollay, Qrack's vision was always to provide the best possible (classical)
quantum computer emulator, targeting the use case of running
industrially-relevant quantum workloads without recourse to genuine quantum
computer hardware.

In this tutorial you will learn how to use Qrack with
PennyLane and quantum just-in-time (QJIT) compilation via
`Catalyst <https://docs.pennylane.ai/projects/catalyst/en/stable/index.html>`\_\_ --- enabling
your hybrid quantum-classical Python program to be compiled and executed
with Qrack with significant performance boosts.

You'll learn certain suggested cases of use where Qrack might particularly excel
at delivering lightning-fast performance or minimizing required memory resources
— for example, special cases of the quantum or discrete [Fourier transform](demos/tutorial_qft/), circuits with predominantly [Clifford](demos/tutorial_clifford_circuit_simulations/) or classical preambles,
circuits with [mid-circuit measurement](demos/tutorial_mcm_introduction/), and high-width circuits with
low-complexity representations in terms of a QBDD (quantum binary decision
diagram). However, Qrack is a general-purpose simulator, so you might
employ it for all their applications and still see parity with or improvement
over available device back ends.

![](../_static/demonstration_assets/qrack/qrack_catalyst_integration_shelf.png)

## How Qrack works

When developing `Qrack <https://github.com/unitaryfund/qrack>`\_\_, we wanted to
provide the emulator as open source, free of charge, agnostic to any specific
GPU or hardware accelerator provider, backwards compatible to serve those with
very limited classical computer hardware resources, but (nonetheless) capable of
scaling to supercomputer systems, as secure and free of external dependencies as
possible, and under the reasonably permissive LGPL license, with bindings and
wrappers for third-party libraries provided under even more permissive licenses
like MIT and Apache 2.0. Our hope was that the global floor of minimal access to
cost-competitive quantum workload throughput would never be lower than the
capabilities of Qrack.

When simulating quantum subroutines of varying qubit widths, Qrack will
transparently, automatically, and dynamically transition between GPU-based and
CPU-based simulation techniques for maximal execution speed, to respond to
situations when qubit registers might be too narrow to benefit from the large
parallel processing element count of a GPU (up to maybe roughly 20 qubits,
depending upon the classical hardware platform). Qrack also offers so-called
hybrid stabilizer simulation (with fallback to universal simulation) and
near-Clifford simulation with a greatly reduced memory footprint on Clifford
gate sets with the inclusion of the `RZ` variational Pauli Z-axis rotation gate.
(For more information, see the `QCE'23 report <https://arxiv.org/abs/2304.14969>`\_\_ [^QCEReport] by the Qrack and `Unitary Fund <https://unitary.fund/>`\_\_ teams.)

Particularly for systems that don't rely on GPU acceleration, Qrack offers a
quantum binary decision diagram (QBDD) simulation algorithm option that might
significantly reduce the memory footprint or execution complexity for circuits
with low entanglement, as judged by the complexity of a QBDD to represent the
state. (Qrack's implementation of QBDD is entirely original source code, but it
is based on reports like `this one <https://arxiv.org/abs/2302.04687>`\_\_
[^Wille].) Qrack also offers approximation options aimed at trading off minimal
fidelity reduction for maximum reduction in simulation complexity (as opposed to
models of physical noise), including methods based on the Schmidt decomposition
rounding parameter (SDRP) [^QCEReport] and the near-Clifford rounding parameter
(NCRP).

The Qrack simulator doesn't fit neatly into a single canonical category of
quantum computer simulation algorithm: it optionally and by default leverages
elements of state vector simulation, tensor network simulation, stabilizer and
near-Clifford simulation, and QBDD simulation, often all at once, while it
introduces some novel algorithmic tricks for the Schmidt decomposition of
state vectors in a manner similar to matrix product state (MPS) simulation.

## Demonstrating Qrack with the quantum Fourier transform

The [quantum Fourier transform (QFT)](demos/tutorial_qft) is a building-block
subroutine of many other quantum algorithms. Qrack exhibits unique capability
for many cases of the QFT algorithm, and its worst-case performance is
competitive with other popular quantum computer simulators [^QCEReport]. In this
section, you'll be presented with examples of Qrack's uniquely optimal
performance on the QFT.

In the case of a *trivial* computational basis eigenstate input, Qrack can
simulate basically any QFT width. Below, we pick a random eigenstate
initialization and perform the QFT across a width of 60 qubits, with Catalyst's `qjit <https://docs.pennylane.ai/projects/catalyst/en/latest/code/api/catalyst.qjit.html>`\_\_.

![](../_static/demonstration_assets/qrack/fig1.png)

![](../_static/demonstration_assets/qrack/fig2.png)

![](../_static/demonstration_assets/qrack/fig3.png)

![](../_static/demonstration_assets/qrack/fig4.png)

![](../_static/demonstration_assets/qrack/fig5.png)

![](../_static/demonstration_assets/qrack/fig6.png)

Qrack cross entropy with Lightning: 0.9999997797266185 out of 1.0

## References

```
Daniel Strano, Benn Bollay, Aryan Blaauw, Nathan Shammah, William J. Zeng, Andrea Mari
"Exact and approximate simulation of large quantum circuits on a single GPU"
`arXiv:2304.14969 <https://arxiv.org/abs/2304.14969>`__, 2023.


Robert Wille, Stefan Hillmich, Lukas Burgholzer
"Decision Diagrams for Quantum Computing"
`arXiv:2302.04687 <https://arxiv.org/abs/2302.04687>`__, 2023.
```
