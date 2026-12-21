<!-- 由 demo2md.py 从 tutorial_clifford_circuit_simulations/demo.py 转换 -->

Efficient Simulation of Clifford Circuits

Classical simulation of quantum circuits doesn't always require an exponential amount of
computational resources. They can be performed efficiently if there exists a classical
description that enables evolving the quantum state by unitary operations and performing
measurements in a polynomial number of steps [^supremecy_exp1], [^supremecy_exp2]. In this
tutorial, we take a deep dive into learning about Clifford circuits, which are known to be
efficiently simulable by classical computers and play an essential role in the practical
implementation of quantum computation. We will learn how to use PennyLane to simulate these
circuits scaling up to more than thousands of qubits. We also look at the ability to
decompose quantum circuits into a set of universal quantum gates comprising Clifford gates.

## Clifford Group and Clifford Gates

In classical computation, one can define a universal set of logic gate operations such as
`{AND, NOT, OR}` that can be used to perform any boolean function. A similar analogue
in quantum computation is to have a set of quantum gates that can approximate any unitary
transformation up to the desired accuracy. One such universal quantum gate set is the
$\\textrm{Clifford + T}$ set, `{H, S, CNOT, T}`, where the gates `H`, `S`, and
`CNOT` are the generators of the *Clifford group*. The elements of this group are
called *Clifford gates*, which transform *Pauli* words to *Pauli* words under
`conjugation <https://mathworld.wolfram.com/Conjugation.html>`\_\_. This means an
$n$-qubit unitary $C$ belongs to the Clifford group if the conjugates
$C P C^{\\dagger}$ are also Pauli words for all $n$-qubit Pauli words $P.$
We can see this ourselves by conjugating the Pauli `X` operation with the elements of
the universal set defined above:

![](../_static/demonstration_assets/clifford_simulation/pauli-normalizer.jpeg)

Clifford gates can be obtained by combining the generators of the Clifford group along
with their inverses and include the following quantum operations, which are all
supported in PennyLane:

1. Single-qubit Pauli gates: :class:`~.pennylane.I`, :class:`~.pennylane.X`,
   :class:`~.pennylane.Y`, and :class:`~.pennylane.Z`.
1. Other single-qubit gates: :class:`~.pennylane.S` and :class:`~.pennylane.Hadamard`.
1. The two-qubit `controlled` Pauli gates: :class:`~.pennylane.CNOT`,
   :class:`~.pennylane.CY`, and :class:`~.pennylane.CZ`.
1. Other two-qubit gates: :class:`~.pennylane.SWAP` and :class:`~.pennylane.ISWAP`.
1. Adjoints of the above gate operations via :func:`~pennylane.adjoint`.

| Each of these gates can be uniquely described by how they transform the Pauli words. For
example, `Hadamard` conjugates $X$ to $Z$ and $Z$ to $X.$
Similarly, `ISWAP` acting on a subspace of qubits `i` and `j` conjugates $X\_{i}$
to $Z\_{i}Y\_{j}$ and $Z\_{i}$ to $Z\_{j}.$ These transformations can
be presented in tabulated forms called *Clifford tableaus*, as shown below:

![](../_static/demonstration_assets/clifford_simulation/clifford_tableaus.jpeg)

## Clifford circuits and Stabilizer Tableaus

The quantum circuits that consist only of Clifford gates are called *Clifford circuits*
or, more generally, Clifford group circuits. Moreover, the Clifford circuits that
also have single-qubit measurements are known as *stabilizer circuits*. The states
such circuits can evolve to are known as the *stabilizer states*. For example, the
following figure shows the single-qubit stabilizer states:

![](../_static/demonstration_assets/clifford_simulation/clifford-octahedron.jpg)

The octahedron in the Bloch sphere defines the states accessible via single-qubit Clifford gates.

These types of circuits represent extremely important classes of quantum circuits in the
context of quantum error correction and measurement-based quantum computation [^mbmqc_2009].
More importantly, they can be efficiently simulated classically, according to the
*Gottesman-Knill* theorem, which states that any $n$-qubit Clifford circuit with
$m$ Clifford gates can be simulated in time $poly(m, n)$ on a probabilistic
classical computer.

There are several ways for representing $n$-qubit stabilizer states $|\\psi\\rangle$
and tracking their evolution with a $poly(n)$ number of bits. The `CHP` (CNOT-Hadamard-Phase)
formalism, also called the *phase-sensitive* formalism, is one of these methods, where one
efficiently describes the state using a *Stabilizer tableau* structure based on its
`stabilizer` set $\\mathcal{S}.$ The `stabilizers,` represented by the elements `s` in
$\\mathcal{S},$ are n-qubit Pauli words that have the state $|\\psi\\rangle$ as their
$+1$ eigenstate, i.e., $s|\\psi\\rangle = |\\psi\\rangle,$
$\\forall s \\in \\mathcal{S}.$ These are often viewed as virtual `Z` operators, while their
conjugates, termed `destabilizers` (`d`), correspond to virtual `X` operators, forming a
similar set referred to as `destabilizer` set $\\mathcal{D}.$

The stabilizer tableau for an $n$-qubit state is made of binary variables representing
the Pauli words for the `generators` of stabilizer $\\mathcal{S}$ and destabilizer
$\\mathcal{D}$ and their `phases`. These are generally arranged as the following
tabulated structure \[^lowrank_2019\]:

![](../_static/demonstration_assets/clifford_simulation/stabilizer-tableau.jpeg)

Here, the first and last $n$ rows represent the generators $\\mathcal{d}\_i$
and $\\mathcal{s}\_i$ as `check vectors <https://docs.pennylane.ai/en/latest/code/api/pennylane.pauli.binary_to_pauli.html>`\_\_,
respectively, and they generate the entire Pauli group $\\mathcal{P}\_n$ together.
The last column contains the binary variable `r` corresponding to the phase of each
generator and gives the sign ($\\pm$) for the Pauli word that represents them.

For evolving the state, i.e., replicating the application of the Clifford gates on the state,
we update each generator and the corresponding phase according to the Clifford tableau
described above [#aaronson-gottesman2004]\_. In the :ref:`simulation-section` section,
we will expand on this in greater detail.

## Clifford Simulations in PennyLane

PennyLane has a `default.clifford`
`device <https://docs.pennylane.ai/en/latest/code/api/pennylane.devices.default_clifford.html>`\_
that enables efficient simulation of large-scale Clifford circuits. The device uses the
`stim <https://github.com/quantumlib/Stim>`\_\_ simulator [^stim] as an underlying backend and
can be used to run Clifford circuits in the same way we run any other regular circuits
in the PennyLane ecosystem. Let's look at an example that constructs a Clifford circuit and
performs several measurements.

As observed, the full range of PennyLane measurements like :func:`~pennylane.expval`
and :func:`~pennylane.probs` can be performed analytically with this device. Additionally,
we support all the sample-based measurements on this device, similar to `default.qubit`.
For instance, we can simulate the circuit with $10,000$ shots and compare
the results obtained from sampling with the analytic case:

Benchmarking

```

In our experiments, we will vary the number of qubits to see how it impacts the
execution timings for the circuit both the analytic and finite-shots cases.

These results clearly demonstrate that large-scale analytic and sampling simulations can
be performed using ``default.clifford``. Remarkably, the computation time remains consistent,
particularly when the number of qubits scales up, making it evident that this device
significantly outperforms state vector-based devices like ``default.qubit`` or
``lightning.qubit`` for simulating stabilizer circuits.

Since looking at the tableaus in the matrix form could be difficult to comprehend,
one can opt for using the Pauli representation of the generators of ``destabilizer``
and ``stabilizer`` contained in them. This approach offers a more human-readable
visualization of tableaus and the following methods assist us in achieving it. Let's
generate the stabilizers and destabilizers of the state obtained above.

As previously suggested, the evolution of the stabilizer tableau after the application of
each Clifford gate operation can be understood by learning how the generator set is
transformed based on their Clifford tableaus. For example, the first circuit operation
``qp.X(0)`` has the following tableau:

We now have the two key components for studying the evolution of the stabilizer tableau of the
described circuit - (i) the `generator` set representation to describe the stabilizer state,
and (ii) `tableau` representation for the Clifford gate that is applied to it. However,
in addition to these we would also need a method to access the circuit's state before
and after the application of gate operation. This is achieved by inserting the
:func:`~pennylane.snapshots` in the circuit using the following transform.

We can now access the tableau state via the ``snapshots`` dictionary, where the integer keys
represent each step. The step ``0`` corresponds to the initial all zero $|00\rangle$
state, which is stabilized by the Pauli operators $Z_0$ and $Z_1.$ Evolving
it by a ``qp.X(0)`` would correspond to transforming its stabilizer generators
from $+Z_0$ to $-Z_0,$ while keeping the destabilizer generators the same.

The process worked as anticipated! So, to track and compute the evolved state, one only needs
to know the transformation rules for each gate operation described by their tableau. This makes
the tableau formalism much more efficient than the state vector formalism, where a more
computationally expensive matrix-vector multiplication has to be performed at each step.
Let's examine the remaining operations to confirm this.

## Clifford + T Decomposition

In the *unrolled* quantum circuit, we can see that the non-Clifford rotation gates
:class:`~.pennylane.RX` and :class:`~.pennylane.RY` at the either side of
:class:`~.pennylane.CNOT` has been replaced by the sequence of single-qubit Clifford and
$\textrm{T}$ gates, which depend on their parameter values. In order to ensure that the
performed decomposition is correct, we can compare the measurement results of the unrolled
and original circuits.

Ultimately, one can use this decomposition to perform some basic resource analysis for
fault-tolerant quantum computation, such as calculating the number of non-Clifford
$\textrm{T}$ gate operations as shown below. Generally, increase in the number of
such gates escalates the computational resource demands because the stabilizer formalism
can no longer be directly applied to evolve the circuit. This is due to their influence
on the fault-tolerant thresholds for error correction codes, as outlined in the
`Eastin-Knill <https://en.wikipedia.org/wiki/Eastin%E2%80%93Knill_theorem>`__ theorem.

## Conclusion

## References


    D. Maslov, S. Bravyi, F. Tripier, A. Maksymov, and J. Latone
    "Fast classical simulation of Harvard/QuEra IQP circuits"
    `arXiv:2402.03211 <https://arxiv.org/abs/2402.03211>`__, 2024.


    C. Huang, F. Zhang, M. Newman, J. Cai, X. Gao, Z. Tian, and *et al.*
    "Classical Simulation of Quantum Supremacy Circuits"
    `arXiv:2005.06787 <https://arxiv.org/abs/2005.06787>`__, 2020.


    H. J. Briegel, D. E. Browne, W. Dür, R. Raussendorf, and M. V. den Nest
    "Measurement-based quantum computation"
    `arXiv:0910.1116 <https://arxiv.org/abs/0910.1116>`__, 2009.


    S. Bravyi, D. Browne, P. Calpin, E. Campbell, D. Gosset, and M. Howard
    "Simulation of quantum circuits by low-rank stabilizer decompositions"
    `Quantum 3, 181 <https://quantum-journal.org/papers/q-2019-09-02-181/>`__, 2019.
```
