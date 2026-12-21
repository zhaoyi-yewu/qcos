<!-- 由 demo2md.py 从 tutorial_classical_shadows/demo.py 转换 -->

Classical shadows

# .. meta::

```
:property="og:description": Learn how to construct classical shadows

:property="og:image": https://pennylane.ai/qml/_static/demonstration_assets/atom_shadow.png
```

![](../_static/demonstration_assets/classical_shadows/atom_shadow.png)

Estimating properties of unknown quantum states is a key objective of quantum
information science and technology.
For example, one might want to check whether an apparatus prepares a particular target state,
or verify that an unknown system is entangled.
In principle, any unknown quantum state can be fully characterized by `quantum state tomography <https://arxiv.org/pdf/quant-ph/0302028.pdf>`\_ [^Mauro2003].
However, this procedure requires accurate expectation values for a set of observables
whose size grows exponentially with the number of qubits.
A potential workaround for these scaling concerns is provided by the classical shadow approximation
introduced in a recent paper by Huang et al. [^Huang2020].

The approximation is an efficient protocol for constructing a *classical shadow*
representation of an unknown quantum state.
The classical shadow can be used to estimate properties such as
quantum state fidelity, expectation values of Hamiltonians, entanglement witnesses, and two-point correlators.

![](../_static/demonstration_assets/classical_shadows/classical_shadow_overview.png)

```
(Image from Huang et al. [^Huang2020].)
```

In this demo, we use PennyLane to obtain classical shadows of a quantum state prepared by
a quantum circuit, and use them to reconstruct the state and estimate expectation values of
observables.

A classical shadow is a collection of $N$ individual snapshots $\\hat{\\rho}\_i.$
Each snapshot is obtained with the following procedure:

1. The quantum state $\\rho$ is prepared with a circuit.
1. A unitary $U$ is randomly selected from the ensemble and applied to $\\rho.$
1. A computational basis measurement is performed.
1. The snapshot is recorded as the observed eigenvalue $1,-1$ for $|0\\rangle,|1\\rangle,$ respectively, and the index of the randomly selected unitary $U.$

To obtain a classical shadow using PennyLane, we design the `calculate_classical_shadow`
function below.
This function obtains a classical shadow for the state prepared by an input
`circuit_template`.

As an example, we demonstrate how to use `calculate_classical_shadow` and
check its performance as the number of snapshots increases.
First, we will create a two-qubit device and a circuit that applies an
`RY` rotation to each qubit.

Observe that the shadow simply consists of two matrices.
Each qubit corresponds to a different column. The first matrix describes
outcome of the measurement
while the second matrix indexes the measurement applied to each qubit.
We now plot the computation times taken to acquire the shadows.

As one might expect, the computation time increases linearly with the number
of snapshots.
This linear scaling is useful for predicting the length of time required to
obtain a sufficient number of snapshots for observable estimation.

Example: Reconstructing a Bell State

______________________________________________________________________

First, we construct a single-shot, `'lightning.qubit'` device and
define the `bell_state_circuit` QNode to construct and measure a Bell state.

Then, construct a classical shadow consisting of 1000 snapshots.

To reconstruct the Bell state we use `shadow_state_reconstruction`.

Note the resemblance to the exact Bell state density matrix.

To measure the closeness we can use the operator norm.

Finally, we see how the approximation improves as we increase the
number of snapshots. We run the estimator 10 times for each $N.$

As expected, when the number of snapshots increases, the state reconstruction
becomes closer to the ideal state.

Next, we can define a function that calculates the number of samples
required to get an error $\\epsilon$ on our estimator for a given set of observables.

Example: Estimating a simple set of observables

______________________________________________________________________

Here, we give an example for estimating multiple observables on a 10-qubit circuit.
We first create a simple circuit

Next, we define our set of observables

O = \\sum\_{i=0}^{n-1} X_i X\_{i+1} + Y_i Y\_{i+1} + Z_i Z\_{i+1}.

With the `shadow_bound` function, we calculate how many shadows we need to
ensure that the absolute error of all individual terms in $O$ satisfies

|\\langle{O_i}\\rangle\_{shadow} - \\langle{O_i}\\rangle\_{exact}| \\leq \\epsilon

for all $1\\leq i \\leq M.$

We verify the bound by considering a grid of errors $\\epsilon_i$ and checking that
$|\\langle{O_i}\\rangle\_{shadow} - \\langle{O_i}\\rangle\_{exact}|$ stays below this value
for the shadow size calculated in `shadow_bound`. First, we get the classical shadow estimate.

create a grid of errors

Then, we calculate the ground truth by changing the device backend.

Finally, we plot the errors $|\\langle{O_i}\\rangle\_{shadow} - \\langle{O_i}\\rangle\_{exact}|$
for all individual terms in $O$. We expect that these errors are always smaller than $\\epsilon.$

The points in the plot indicate the individual errors for all $O_i$ at a given shadow size. The dashed line
represents the error threshold that these points must stay under to satisfy the bound.
As expected, the bound is satisfied for all $O_i$ and the errors decrease with the size of
the shadow.

To conclude, we have shown that classical shadows can be used to reconstruct quantum states and
estimate expectation values of observables. This is but the tip of the iceberg of what is possible
with this technique. In the original work [^Huang2020], the authors estimate fidelities,
calculate entanglement witnesses, and even find a way to approximate the von Neumann entropy.
These applications illustrate the potential power
of classical shadows for the characterization of quantum systems.
