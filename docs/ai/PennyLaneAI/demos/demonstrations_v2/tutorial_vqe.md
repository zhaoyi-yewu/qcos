<!-- 由 demo2md.py 从 tutorial_vqe/demo.py 转换 -->

A brief overview of VQE

The Variational Quantum Eigensolver (VQE) is a flagship algorithm for quantum chemistry
using near-term quantum computers [^peruzzo2014]. It is an application of the
`Ritz variational principle <https://en.wikipedia.org/wiki/Ritz_method>`\_, where a quantum
computer is trained to prepare the ground state of a given molecule.

The inputs to the VQE algorithm are a molecular Hamiltonian and a
parametrized circuit preparing the quantum state of the molecule. Within VQE, the
cost function is defined as the expectation value of the Hamiltonian computed in the
trial state. The ground state of the target Hamiltonian is obtained by performing an
iterative minimization of the cost function. The optimization is carried out
by a classical optimizer which leverages a quantum computer to evaluate the cost function
and calculate its gradient at each optimization step.

In this tutorial you will learn how to implement the VQE algorithm in a few lines of code.
As an illustrative example, we use it to find the ground state of the hydrogen
molecule, $\\mathrm{H}\_2.$ First, we build the molecular Hamiltonian using a minimal
basis set approximation. Next, we design the quantum circuit preparing the trial
state of the molecule, and the cost function to evaluate the expectation value
of the Hamiltonian. Finally, we select a classical optimizer, initialize the
circuit parameters, and run the VQE algorithm using a PennyLane simulator.

Let's get started!

## Building the electronic Hamiltonian

The first step is to specify the molecule we want to simulate. We will use
the electronic Hamiltonian of the hydrogen molecule. A wide variety of molecular
data, including Hamiltonians, is available on the
`PennyLane Datasets service <https://pennylane.ai/datasets>`\_\_. This data can
be downloaded using the :func:`~.pennylane.data.load` function:

For more details on quantum datasets, check out the
`Quantum Datasets <https://docs.pennylane.ai/en/stable/introduction/data.html>`\_\_
documentation.

The outputs of the function are the Hamiltonian, represented as
a linear combination of Pauli operators, and the number of qubits
required for the quantum simulations. For this example, we use a
`minimal basis set <https://en.wikipedia.org/wiki/STO-nG_basis_sets>`\_
to represent the `molecular orbitals <https://en.wikipedia.org/wiki/Molecular_orbital>`\_.
In this approximation, we have four spin orbitals, which defines the
number of qubits. Furthermore, we use the Jordan-Wigner
transformation [^seeley2012] to perform the fermionic-to-qubit mapping of
the Hamiltonian.

For a more comprehensive discussion on how to build the Hamiltonian of more
complicated molecules, see the tutorial [demos/tutorial_quantum_chemistry](demos/tutorial_quantum_chemistry).

```
You can also manually construct the Hamiltonian using the following code:


    H, qubits = qp.qchem.molecular_hamiltonian(molecule)
```

## Implementing the VQE algorithm

From here on, we can use PennyLane as usual, employing its entire stack of
algorithms and optimizers. We begin by defining the device, in this case PennyLane’s
standard qubit simulator:

Next, we need to define the quantum circuit that prepares the trial state of the
molecule. We want to prepare states of the form,

$$
\\vert \\Psi(\\theta) \\rangle = \\cos(\\theta/2)~|1100\\rangle -\\sin(\\theta/2)~|0011\\rangle,
$$

where $\\theta$ is the variational parameter to be optimized in order to find
the best approximation to the true ground state. In the Jordan-Wigner [^seeley2012] encoding,
the first term $|1100\\rangle$ represents the `Hartree-Fock (HF) state <https://pennylane.ai/blog/2022/09/how-to-use-the-hartree-fock-method-in-pennylane>`\_ where the two electrons in
the molecule occupy the lowest-energy orbitals. The second term $|0011\\rangle$
encodes a double excitation of the HF state where the two particles are excited from
qubits 0, 1 to 2, 3.

The quantum circuit to prepare the trial state $\\vert \\Psi(\\theta) \\rangle$ is
schematically illustrated in the figure below.

|

![](/_static/demonstration_assets/variational_quantum_eigensolver/sketch_circuit.png)

|

In this figure, the gate $G^{(2)}$ corresponds to the
:class:`~.pennylane.DoubleExcitation` operation, implemented in PennyLane
as a `Givens rotation <https://en.wikipedia.org/wiki/Givens_rotation>`\_, which couples
the four-qubit states $\\vert 1100 \\rangle$ and $\\vert 0011 \\rangle.$
For more details on how to use the excitation operations to build
quantum circuits for quantum chemistry applications see the
tutorial [demos/tutorial_givens_rotations](demos/tutorial_givens_rotations).

Implementing the circuit above using PennyLane is straightforward. First, we use the
:func:`~.pennylane.qchem.hf_state` function to generate the vector representing the Hartree-Fock state.

The `hf` array is used by the :class:`~.pennylane.BasisState` operation to initialize
the qubit register. Then, we just act with the :class:`~.pennylane.DoubleExcitation` operation
on the four qubits. The next step is to compute the expectation value
of the molecular Hamiltonian in the trial state prepared by the circuit.
We do this using the :func:`~.pennylane.expval` function. The decorator syntax allows us to
run the cost function as an executable QNode with the gate parameter $\\theta:$

We can now define our error function simply as the expected value calculated above:

Now we proceed to minimize the cost function to find the ground state of
the $\\mathrm{H}\_2$ molecule. To start, we need to define the classical optimizer.
The library `optax` offers different `optimizers <https://optax.readthedocs.io/en/latest/api.html>`\_\_.
Here we use a basic gradient-descent optimizer.
We carry out the optimization over a maximum of 100 steps aiming to reach a
convergence tolerance of $10^{-6}$ for the value of the cost function.

We initialize the circuit parameter $\\theta$ to zero, meaning that we start
from the Hartree-Fock state.

Let's plot the values of the ground state energy of the molecule
and the gate parameter $\\theta$ as a function of the optimization step.

In this case, the VQE algorithm converges after thirteen iterations. The optimal
value of the circuit parameter $\\theta^\* = 0.208$ defines the state

$$
\\vert \\Psi(\\theta^\*) \\rangle = 0.994~\\vert 1100 \\rangle - 0.104~\\vert 0011 \\rangle,
$$

which is precisely the ground state of the $\\mathrm{H}\_2$ molecule in a
minimal basis set approximation.

## Conclusion

In this tutorial, we have implemented the VQE algorithm to find the ground state
of the hydrogen molecule. We used a simple circuit to prepare quantum states of
the molecule beyond the Hartree-Fock approximation. The ground-state energy
was obtained by minimizing a cost function defined as the expectation value of the
molecular Hamiltonian in the trial state.

The VQE algorithm can be used to simulate other chemical phenomena.
In the tutorial [demos/tutorial_chemical_reactions](demos/tutorial_chemical_reactions), we use VQE to explore the
potential energy surface of molecules to simulate chemical reactions.
Another interesting application is to probe the lowest-lying states of molecules
in specific sectors of the Hilbert space. For example, see the tutorial
[demos/tutorial_vqe_spin_sectors](demos/tutorial_vqe_spin_sectors). Furthermore, the algorithm presented here can be
generalized to find the equilibrium geometry of a molecule as it is demonstrated in the
tutorial [demos/tutorial_mol_geo_opt](demos/tutorial_mol_geo_opt).

## References

```
Alberto Peruzzo, Jarrod McClean *et al.*, "A variational eigenvalue solver on a photonic

<https://www.nature.com/articles/ncomms5213?origin=ppub>`__


Jacob T. Seeley, Martin J. Richard, Peter J. Love. "The Bravyi-Kitaev transformation for

<https://aip.scitation.org/doi/abs/10.1063/1.4768229>`__
```
