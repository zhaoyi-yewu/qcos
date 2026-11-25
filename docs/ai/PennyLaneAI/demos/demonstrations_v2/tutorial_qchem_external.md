<!-- 由 demo2md.py 从 tutorial_qchem_external/demo.py 转换 -->

Using PennyLane with PySCF and OpenFermion

The quantum chemistry module in PennyLane, :mod:`qchem  <pennylane.qchem>`, provides built-in
methods to compute molecular integrals, solve Hartree-Fock equations, and construct
[fully-differentiable](demos/tutorial_differentiable_HF) molecular
Hamiltonians. PennyLane also lets you take advantage of various
external resources and libraries to build upon existing tools. In this demo we will show you how
to integrate PennyLane with `PySCF <https://github.com/sunqm/pyscf>`\_ and
`OpenFermion <https://github.com/quantumlib/OpenFermion>`\_ to compute molecular integrals,
construct molecular Hamiltonians, and import initial states.

## Building molecular Hamiltonians

In PennyLane, Hamiltonians for quantum chemistry are built with the
:func:`~.pennylane.qchem.molecular_hamiltonian` function by specifying a backend for solving the
Hartree–Fock equations. The default backend is the differentiable Hartree–Fock solver of the
:mod:`qchem <pennylane.qchem>` module. A molecular Hamiltonian can also be constructed with
non-differentiable backends that use the electronic structure package
`PySCF <https://github.com/sunqm/pyscf>`\_ or the
`OpenFermion-PySCF <https://github.com/quantumlib/OpenFermion-PySCF>`\_ plugin. These
backends can be selected by setting the keyword argument `method='pyscf'` or
`method='openfermion'` in :func:`~.pennylane.qchem.molecular_hamiltonian`. This requires
`PySCF` or `OpenFermion-PySCF` to be installed by the user depending on the desired backend:

For example, the molecular Hamiltonian for a water molecule can be constructed with the `pyscf`
backend as:

This generates a PennyLane :class:`~.pennylane.Hamiltonian` that can be used in a VQE workflow or
converted to a
[sparse matrix](demos/tutorial_adaptive_circuits#sparse-hamiltonians)
in the computational basis.

Additionally, if you have built your electronic Hamiltonian independently using
`OpenFermion <https://github.com/quantumlib/OpenFermion>`\_ tools, it can
be readily converted to a PennyLane observable using the
:func:`~.pennylane.import_operator` function. Here is an example:

## Computing molecular integrals

In order to build a
[molecular Hamiltonian](demos/tutorial_quantum_chemistry), we need
one- and two-electron integrals in the molecular orbital basis. These integrals are used to
construct a fermionic Hamiltonian which is then mapped onto the qubit basis. These molecular
integrals can be computed with the
:func:`~.pennylane.qchem.electron_integrals` function of PennyLane. Alternatively, the integrals
can be computed with the `PySCF <https://github.com/sunqm/pyscf>`\_ package and used in PennyLane
workflows such as building a
[fermionic Hamiltonian](demos/tutorial_fermionic_operators) or
quantum [resource estimation](demos/tutorial_resource_estimation).
Let's use water as an example.

First, we define the PySCF molecule object and run a restricted Hartree-Fock
calculation:

We obtain the molecular integrals `one_ao` and `two_ao` in the basis of atomic orbitals
by following the example `here <https://pyscf.org/quickstart.html#and-2-electron-integrals>`\_:

These integrals are then mapped to the basis of molecular orbitals:

Note that the two-electron integral tensor is represented in
`chemists' notation <http://vergil.chemistry.gatech.edu/notes/permsymm/permsymm.pdf>`\_. To use it
in PennyLane, we need to convert it into the so-called
*physicists' notation*:

Let's now look at an example where these molecular integrals are used to build the fermionic
Hamiltonian of water. To do that we also need to compute the nuclear energy contribution:

We now use the integrals to construct a fermionic Hamiltonian with PennyLane's powerful tools
for creating and manipulating
[fermionic operators](demos/tutorial_fermionic_operators):

The Hamiltonian can be mapped to the qubit basis with the :func:`~.pennylane.jordan_wigner`
function:

## Importing initial states

Simulating molecules with quantum algorithms requires defining an initial state that should have
non-zero overlap with the molecular ground state. A trivial choice for the initial state is the
Hartree-Fock state which is obtained by putting the electrons in the lowest-energy molecular
orbitals. For molecules with a complicated electronic structure, the Hartree-Fock state has
only a small overlap with the ground state, which makes executing quantum algorithms
inefficient.

Initial states obtained from affordable post-Hartree-Fock calculations can be used to make the
quantum workflow more performant. For instance, configuration interaction (CI) and coupled cluster
(CC) calculations with single and double (SD) excitations can be performed using PySCF and the
resulting wave function can be used as the initial state in the quantum algorithm. PennyLane
provides the :func:`~.pennylane.qchem.import_state` function that takes a PySCF solver object,
extracts the wave function and returns a state vector in the computational basis that can be used
in a quantum circuit. Let’s look at an example.

First, we run CCSD calculations for the hydrogen molecule to obtain the solver object.

Then, we use the :func:`~.pennylane.qchem.import_state` function to obtain the
state vector.

You can verify that this state is a superposition of the Hartree-Fock state and a doubly-excited
state.

## Converting fermionic operators

Fermionic operators are commonly used to construct observables for molecules and spin systems.
You can easily convert between fermionic operators created with PennyLane and OpenFermion by using
the :func:`~.pennylane.from_openfermion` and :func:`~.pennylane.to_openfermion` functions. Let's
look at some examples. First, we create a fermionic operator with OpenFermion and convert it to a
PennyLane fermionic operator.

The resulting operator can be used in PennyLane like any other fermionic object. We now take this
PennyLane fermionic operator and convert it back to an OpenFermion operator.

The :func:`~.pennylane.from_openfermion` and :func:`~.pennylane.to_openfermion` functions support
converting several operator types. You can look at the function documentations for more details
and examples.
