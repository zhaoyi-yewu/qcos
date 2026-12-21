<!-- 由 demo2md.py 从 vqe_parallel/demo.py 转换 -->

VQE with parallel QPUs with Rigetti

*Author: Tom Bromley — Posted: 14 February 2020. Last updated: 29 August 2023.*

This tutorial showcases how using asynchronously-evaluated parallel QPUs can speed up the
calculation of the potential energy surface of molecular hydrogen ($H_2$).

Using a VQE setup, we task two devices from the
`PennyLane-Rigetti <https://docs.pennylane.ai/projects/rigetti/en/latest/>`\_\_ plugin with evaluating
separate terms in the qubit Hamiltonian of $H_2.$ As these devices are allowed to operate
asynchronously, i.e., at the same time and without having to wait for each other,
the calculation can be performed in roughly half the time.

We begin by importing the prerequisite libraries:

This tutorial requires the `pennylane-rigetti` and `dask`
packages, which are installed separately using:

## Finding the qubit Hamiltonians of $H\_{2}$

The objective of this tutorial is to evaluate the potential energy surface of molecular
hydrogen. This is achieved by finding the ground state energy of $H\_{2}$ as we increase
the bond length between the hydrogen atoms.

Each inter-atomic distance results in a different qubit Hamiltonian. Further
details on the mapping from the electronic Hamiltonian of a molecule to a
qubit Hamiltonian can be found in the
[demos/tutorial_quantum_chemistry](demos/tutorial_quantum_chemistry) and [demos/tutorial_vqe](demos/tutorial_vqe)
tutorials.

We begin by downloading a selection of datasets of $H_2$ molecule for
various bond lengths using the
`PennyLane Datasets library <https://pennylane.ai/datasets/qchem/h2-molecule>`\_\_:

We can now extract the qubit Hamiltonians from these datasets for each bond length:

Each Hamiltonian can be written as a linear combination of fifteen tensor products of Pauli
matrices. Let's take a look more closely at one of the Hamiltonians:

Number of terms: 15

Measurement I(0) on wires Wires([0])
Measurement Z(0) on wires Wires([0])
Measurement Z(1) on wires Wires([1])
Measurement Z(0) @ Z(1) on wires Wires([0, 1])
Measurement Y(0) @ X(1) @ X(2) @ Y(3) on wires Wires([0, 1, 2, 3])
Measurement Y(0) @ Y(1) @ X(2) @ X(3) on wires Wires([0, 1, 2, 3])
Measurement X(0) @ X(1) @ Y(2) @ Y(3) on wires Wires([0, 1, 2, 3])
Measurement X(0) @ Y(1) @ Y(2) @ X(3) on wires Wires([0, 1, 2, 3])
Measurement Z(2) on wires Wires([2])
Measurement Z(0) @ Z(2) on wires Wires([0, 2])
Measurement Z(3) on wires Wires([3])
Measurement Z(0) @ Z(3) on wires Wires([0, 3])
Measurement Z(1) @ Z(2) on wires Wires([1, 2])
Measurement Z(1) @ Z(3) on wires Wires([1, 3])
Measurement Z(2) @ Z(3) on wires Wires([2, 3])

For the purposes of this demonstration, we are simulating the QPUs using the
`rigetti.qvm` simulator. To run this demonstration on hardware, simply

```
Please refer to the `Rigetti website <https://rigetti.com/>`__ for an up-to-date
```

We must also define a circuit to prepare the ground state, which is a superposition of the
Hartree-Fock ($|1100\\rangle$) and doubly-excited ($|0011\\rangle$) configurations.
The simple circuit below is able to prepare states of the form $\\alpha |1100\\rangle +
\\beta |0011\\rangle$ and hence encode the ground state wave function of the hydrogen molecule. The
circuit has a single free parameter, which controls a Y-rotation on the third qubit.

The ground state for each inter-atomic distance is characterized by a different Y-rotation angle.
The values of these Y-rotations can be found by minimizing the ground state energy as outlined in
[demos/tutorial_vqe](demos/tutorial_vqe). In this tutorial, we load pre-optimized rotations and focus on
comparing the speed of evaluating the potential energy surface with sequential and parallel
evaluation. These parameters can be downloaded by clicking :download:`here <../_static/demonstration_assets/vqe_parallel/RY_params.npy>`.

## Calculating the potential energy surface

The most vanilla execution of these 10 energy surfaces is using the standard PennyLane functionalities by executing the QNodes.
Internally, this creates a measurement for each term in the Hamiltonian that are then sequentially computed.

We can parallelize the individual evaluations using `dask` in the following way: We take the 15 terms of the Hamiltonian and
distribute them to the 15 devices in `devs`. This evaluation is delayed using `dask.delayed` and later computed
in parallel using `dask.compute`, which asynchronously executes the delayed objects in `results`.

We can now compute all 10 samples from the energy surface sequentially, where each execution is making use of
parallel device execution. Curiously, in this example the overhead from doing so outweighs the speed-up
and the execution is slower than standard execution using `qp.expval`. For different circuits and
different Hamiltonians, however, parallelization may provide significant speed-ups.

We can improve this procedure further by optimizing the measurement. Currently, we are measuring each term of the Hamiltonian
in a separate measurement. This is not necessary as there are sub-groups of commuting terms in the Hamiltonian that can be measured
simultaneously. We can utilize the grouping function :func:`~.pennylane.pauli.group_observables` to generate few measurements that
are executed in parallel:

Evaluating the potential energy surface sequentially
1 / 10: Sequential execution; Running for inter-atomic distance 0.3 Å
2 / 10: Sequential execution; Running for inter-atomic distance 0.5 Å
3 / 10: Sequential execution; Running for inter-atomic distance 0.7 Å
4 / 10: Sequential execution; Running for inter-atomic distance 0.9 Å
5 / 10: Sequential execution; Running for inter-atomic distance 1.1 Å
6 / 10: Sequential execution; Running for inter-atomic distance 1.3 Å
7 / 10: Sequential execution; Running for inter-atomic distance 1.5 Å
8 / 10: Sequential execution; Running for inter-atomic distance 1.7 Å
9 / 10: Sequential execution; Running for inter-atomic distance 1.9 Å
10 / 10: Sequential execution; Running for inter-atomic distance 2.1 Å
Evaluation time: 39.33 s

Evaluating the potential energy surface in parallel
1 / 10: Parallel execution; Running for inter-atomic distance 0.3 Å
2 / 10: Parallel execution; Running for inter-atomic distance 0.5 Å
3 / 10: Parallel execution; Running for inter-atomic distance 0.7 Å
4 / 10: Parallel execution; Running for inter-atomic distance 0.9 Å
5 / 10: Parallel execution; Running for inter-atomic distance 1.1 Å
6 / 10: Parallel execution; Running for inter-atomic distance 1.3 Å
7 / 10: Parallel execution; Running for inter-atomic distance 1.5 Å
8 / 10: Parallel execution; Running for inter-atomic distance 1.7 Å
9 / 10: Parallel execution; Running for inter-atomic distance 1.9 Å
10 / 10: Parallel execution; Running for inter-atomic distance 2.1 Å
Evaluation time: 73.42 s

Evaluating the potential energy surface in parallel with measurement optimization
1 / 10: Parallel execution and measurement optimization; Running for inter-atomic distance 0.3 Å
2 / 10: Parallel execution and measurement optimization; Running for inter-atomic distance 0.5 Å
3 / 10: Parallel execution and measurement optimization; Running for inter-atomic distance 0.7 Å
4 / 10: Parallel execution and measurement optimization; Running for inter-atomic distance 0.9 Å
5 / 10: Parallel execution and measurement optimization; Running for inter-atomic distance 1.1 Å
6 / 10: Parallel execution and measurement optimization; Running for inter-atomic distance 1.3 Å
7 / 10: Parallel execution and measurement optimization; Running for inter-atomic distance 1.5 Å
8 / 10: Parallel execution and measurement optimization; Running for inter-atomic distance 1.7 Å
9 / 10: Parallel execution and measurement optimization; Running for inter-atomic distance 1.9 Å
10 / 10: Parallel execution and measurement optimization; Running for inter-atomic distance 2.1 Å
Evaluation time: 26.51 s

Speed up: 1.48

![](/_static/demonstration_assets/vqe_parallel/vqe_parallel_001.png)
