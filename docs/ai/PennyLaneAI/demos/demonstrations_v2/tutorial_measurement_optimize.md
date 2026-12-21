<!-- 由 demo2md.py 从 tutorial_measurement_optimize/demo.py 转换 -->

Measurement optimization

The variational quantum eigensolver (VQE) is the OG variational quantum algorithm. Harnessing
near-term quantum hardware to solve for the electronic structure of molecules, VQE is *the*
algorithm that sparked the variational circuit craze of the last 5 years, and holds great
promise for showcasing a quantum advantage on near-term quantum hardware. It has also inspired
other quantum algorithms such as the [Quantum Approximate Optimization Algorithm (QAOA)](demos/tutorial_qaoa_intro).

To scale VQE beyond the regime of classical computation, however, we need to solve for the
ground state of increasingly larger molecules. A consequence is that the number of
measurements we need to make on the quantum hardware also grows polynomially—a huge bottleneck,
especially when quantum hardware access is limited and expensive.

To mitigate this 'measurement problem', a plethora of recent research dropped over the course of
2019 and 2020 [^yen2020] [^izmaylov2019] [^huggins2019] [^gokhale2020] [^verteletskyi2020] ,
exploring potential strategies to minimize the number of measurements required. In fact, by grouping
commuting terms of the Hamiltonian, we can significantly reduce the number of
measurements needed—in some cases, reducing the number of measurements by up to 90%!

![](/_static/demonstration_assets/measurement_optimize/grouping.png)

In this demonstration, we revisit the VQE algorithm, see first-hand how the required number of
measurements scales as molecule size increases, and finally use these measurement optimization
strategies to minimize the number of measurements we need to make. These techniques are valuable
beyond just VQE, allowing you to add measurement optimization to your toolkit of techniques to
perform variational algorithms more efficiently.

## Revisiting VQE

The study of [variational quantum algorithms](/glossary/variational_circuit) was spearheaded
by the introduction of the [variational quantum eigensolver](demos/tutorial_vqe) (VQE) algorithm in
2014 [^peruzzo2014]. While classical variational techniques have been known for decades to estimate
the ground state energy of a molecule, VQE allowed this variational technique to be applied using
quantum computers. Since then, the field of variational quantum algorithms has evolved
significantly, with larger and more complex models being proposed (such as
[quantum neural networks](demos/quantum_neural_net), [QGANs](demos/tutorial_QGAN), and
[variational classifiers](demos/tutorial_variational_classifier)). However, quantum chemistry
remains one of the flagship use-cases for variational quantum algorithms, and VQE the standard-bearer.

Part of the appeal of VQE lies within its simplicity. A circuit ansatz $U(\\theta)$ is chosen
(typically the Unitary Coupled-Cluster Singles and Doubles
(:func:`~pennylane.templates.subroutines.UCCSD`) ansatz), and the qubit representation of the
molecular Hamiltonian is computed:

where $h_i$ are the terms of the Hamiltonian written as a tensor product of Pauli operators or the identity
acting on wire $n,$ $P_n \\in {I, \\sigma_x, \\sigma_y, \\sigma_z}:$

(The $h_i$ product of Pauli terms is often referred to as a 'Pauli word' in the literature.) The cost
function of the VQE is then simply the expectation value of this Hamiltonian on the state obtained
after running the variational quantum circuit:

By using a classical optimizer to *minimize* this quantity, we can estimate
the ground state energy of the Hamiltonian $H:$

In practice, when we are using quantum hardware to compute these expectation values we expand out
the Hamiltonian as its summation, resulting in separate expectation values that need to be calculated for each term:

```
\text{cost}(\theta) = \langle 0 | U(\theta)^\dagger \left(\sum_i c_i h_i\right) U(\theta) | 0 \rangle
                    = \sum_i c_i \langle 0 | U(\theta)^\dagger h_i U(\theta) | 0 \rangle.


How do we compute the qubit representation of the molecular Hamiltonian? This is a more


transformations.

For more details on this process, check out the [demos/tutorial_quantum_chemistry](demos/tutorial_quantum_chemistry)
tutorial.
```

## The measurement problem

For small molecules, the VQE algorithm scales and performs exceedingly well. For example, for the
Hydrogen molecule $\\text{H}_2,$ the final Hamiltonian in its qubit representation
has 15 terms that need to be measured. Let's obtain the Hamiltonian from
`PennyLane's dataset library <https://pennylane.ai/datasets/qchem/h2-molecule>`_\_
to verify the number of terms. In this tutorial, we use the :func:`~.pennylane.data.load`
function to download the dataset of the molecule.

Here, we can see that the Hamiltonian involves 15 terms, so we expect to compute 15 expectation values
on hardware. Let's generate the cost function to check this.

Create a 4 qubit simulator

If we evaluate this cost function, we can see that it corresponds to 15 different
executions under the hood—one per expectation value:

How about a larger molecule? Let's try the
`water molecule <https://pennylane.ai/datasets/qchem/h2o-molecule>`\_\_:

Simply going from two atoms in $\\text{H}\_2$ to three in $\\text{H}\_2 \\text{O}$
resulted in over triple the number of qubits required and 1086 measurements that must be made!

We can see that as the size of our molecule increases, we run into a problem: larger molecules
result in Hamiltonians that not only require a larger number of qubits $N$ in their
representation, but the number of terms in the Hamiltonian scales like
$\\mathcal{O}(N^4)!$ 😱😱😱

We can mitigate this somewhat by choosing smaller `basis sets <https://en.wikipedia.org/wiki/Basis_set_(chemistry)>`\_\_ to represent the electronic structure
wavefunction, however this would be done at the cost of solution accuracy, and doesn't reduce the number of
measurements significantly enough to allow us to scale to classically intractable problems.

![](/_static/demonstration_assets/measurement_optimize/n4.png)

```
The number of qubit Hamiltonian terms required to represent various molecules in the specified

<https://pranavgokhale.com/static/Minimizing_State_Preparations_for_VQE.pdf>`__)
```

## Qubit-wise commuting Pauli terms

Back when we summarized the VQE algorithm, we saw that each term of the Hamiltonian is generally represented
as a tensor product of Pauli operators:

Luckily, this tensor product structure allows us to take a bit of a shortcut. Rather than consider
**full commutativity**, we can consider a more strict condition known as **qubit-wise
commutativity** (QWC).

To start with, let's consider single-qubit Pauli operators and the identity. We know that the Pauli operators
commute with themselves as well as the identity, but they do *not* commute with
each other:

```
[\sigma_i, I] = 0, ~~~ [\sigma_i, \sigma_i] = 0, ~~~ [\sigma_i, \sigma_j] = c \sigma_k \delta_{ij}.
```

Now consider two tensor products of Pauli terms, for example $X\\otimes Y \\otimes I$ and
$X\\otimes I \\otimes Z.$ We say that these two terms are qubit-wise commuting, since, if
we compare each subsystem in the tensor product, we see that every one commutes:

```
\begin{array}{ | *1c | *1c | *1c | *1c | *1c |}
  X &\otimes &Y &\otimes &I\\
  X &\otimes &I &\otimes &Z
\end{array} ~~~~ \Rightarrow ~~~~ [X, X] = 0, ~~~ [Y, I] = 0, ~~~ [I, Z] = 0.
```

As a consequence, both terms must commute:

```
Qubit-wise commutativity is a **sufficient** but not **necessary** condition

$X\otimes X$ are not qubit-wise commuting, but do commute (have a go verifying this!).
```

Once we have identified a qubit-wise commuting pair of Pauli terms, it is also straightforward to
find the gates to rotate the circuit into the shared eigenbasis. To do so, we simply rotate
each qubit one-by-one depending on the Pauli operator we are measuring on that wire:

```
+------------------+-------------------------------+
|    Observable    | Rotation gate                 |
+==================+===============================+
| $X$        | $RY(-\pi/2) = H$        |
+------------------+-------------------------------+
| $Y$        | $RX(\pi/2)=HS^{-1}=HSZ$ |
+------------------+-------------------------------+
| $Z$        | $I$                     |
+------------------+-------------------------------+
| $I$        | $I$                     |
+------------------+-------------------------------+
```

Therefore, in this particular example:

- Wire 0: we are measuring both terms in the $X$ basis, apply the Hadamard gate
- Wire 1: we are measuring both terms in the $Y$ basis, apply a $RX(\\pi/2)$ gate
- Wire 2: we are measuring both terms in the $Z$ basis (the computational basis), no gate needs to be applied.

Let's use PennyLane to verify this.

First, let's naively use two separate circuit evaluations to measure
the two QWC terms.

Now, let's use our QWC approach to reduce this down to a *single* measurement
of the probabilities in the shared eigenbasis of both QWC observables:

We're not quite there yet; we have only calculated the probabilities of the variational circuit
rotated into the shared eigenbasis—the $|\\langle \\phi_n |\\psi\\rangle|^2.$ To recover the
*expectation values* of the two QWC observables from the probabilities, recall that we need one
final piece of information: their eigenvalues $\\lambda\_{A, n}$ and $\\lambda\_{B, n}.$

We know that the single-qubit Pauli operators each have eigenvalues $(1, -1),$ while the identity
operator has eigenvalues $(1, 1).$ We can make use of `np.kron` to quickly
generate the eigenvalues of the full Pauli terms, making sure that the order
of the eigenvalues in the Kronecker product corresponds to the tensor product.

Compare this to the result when we used two circuit evaluations. We have successfully used a
single circuit evaluation to recover both expectation values!

Luckily, PennyLane automatically performs this QWC grouping under the hood. We simply
return the two QWC Pauli terms from the QNode:

Behind the scenes, PennyLane is making use of our built-in
:mod:`qp.pauli <pennylane.pauli>` module, which contains functions for diagonalizing QWC
terms:

Here, the first line corresponds to the basis rotations that were discussed above, written in
terms of `RX` and `RY` rotations. Check out the :mod:`qp.pauli <pennylane.pauli>`
documentation for more details on its provided functionality and how it works.

Given a Hamiltonian containing a large number of Pauli terms,
there is a high likelihood of there being a significant number of terms that qubit-wise commute. Can
we somehow partition the terms into **fewest** number of QWC groups to minimize the number of measurements
we need to take?

## Putting it all together

So, we now have a strategy for minimizing the number of measurements we need to perform
for our VQE problem:

1. Determine which terms of the Hamiltonian are qubit-wise commuting, and use

1. Construct the complement QWC graph.

1. Use a graph colouring heuristic algorithm to determine a graph colouring for the complement graph

   qubit-wise commuting group of Hamiltonian terms.

1. Generate and evaluate the circuit ansatz (with additional rotations) per
   QWC grouping, extracting probability distributions.

1. Finally, post-process the probability distributions with the observable eigenvalues

Luckily, the PennyLane `pauli` module makes this relatively easy. Let's walk through
the entire process using the provided grouping functions.

Steps 1-3 (finding and grouping QWC terms in the Hamiltonian) can be done via the
:func:`qp.pauli.group_observables <pennylane.pauli.group_observables>` function:

The `grouping_type` argument allows us to choose how the commuting terms
are determined (more on that later!) whereas `method` determines the colouring
heuristic (in this case, `"rlf"` refers to Recursive Largest First, a variant of largest first colouring heuristic).

If we want to see what the required rotations and measurements are, we can use the
:func:`qp.pauli.diagonalize_qwc_groupings <pennylane.pauli.diagonalize_qwc_groupings>`
function:

However, this isn't strictly necessary—recall previously that the QNode
has the capability to *automatically* measure qubit-wise commuting observables!

Finally, we don't need to go through this process manually every time; if our cost function can be
written in the form of an expectation value of a Hamiltonian (as is the case for most VQE and QAOA
problems), we can use the option `grouping_type="qwc"` in :class:`~.pennylane.Hamiltonian` to
automatically optimize the measurements.

## Beyond VQE

Wait, hang on. We dove so deeply into measurement grouping and optimization, we forgot to check
how this affects the number of measurements required to perform the VQE on $\\text{H}\_2 \\text{O}!$
Let's use our new-found knowledge to see what happens.

We went from 1086 required measurements/circuit evaluations to 320 (just over *one thousand*
down to *three hundred* 😱😱😱).

As impressive as this is, however, this is just the beginning of the optimization.

While finding qubit-wise commutating terms is relatively straightforward, with a little
extra computation we can push this number down even further. Recent work has explored
the savings that can be made by considering *full* commutativity [^yen2020], unitary
partitioning [^izmaylov2019], and Fermionic basis rotation grouping [^huggins2019].
Work has also been performed to reduce the classical overhead associated with measurement
optimization, allowing the classical measurement grouping to be performed in linear time
[^gokhale2020]. For example, recall that qubit-wise commutativity is only a subset of
full commutativity; if we consider full commutativity instead, we can further reduce the
number of groups required.

Finally, it is worth pointing out that, as the field of variational quantum algorithms grows, this
problem of measurement optimization no longer just applies to the VQE algorithm (the algorithm it
was born from). Instead, there are a multitude of algorithms that could benefit from these
measurement optimization techniques (QAOA being a prime example).

So the next time you are working on a variational quantum algorithm and the number
of measurements required begins to explode—stop, take a deep breath 😤, and consider grouping
and optimizing your measurements.

```
Qubit-wise commuting group information for a wide variety of molecules has been
pre-computed, and is available for download in
```
