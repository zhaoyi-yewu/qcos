<!-- 由 demo2md.py 从 tutorial_mol_geo_opt/demo.py 转换 -->

Optimization of molecular geometries

Predicting the most stable arrangement of atoms in a molecule is one of the most important tasks
in quantum chemistry. Essentially, this is an optimization problem where the total energy of the
molecule is minimized with respect to the positions of the atomic nuclei. The molecular
geometry obtained from this calculation is in fact the starting point for many simulations of
molecular properties. If the geometry is inaccurate, then any calculations that rely on it may
also be inaccurate.

Since the nuclei are much heavier than the electrons, we can treat them as point particles
clamped to their positions. Under this assumption, the total energy of the molecule $E(x)$
depends on the nuclear coordinates $x,$ which define the potential energy surface.
Solving the stationary problem $\\nabla_x E(x) = 0$ corresponds to molecular geometry
optimization and the optimized nuclear coordinates determine the equilibrium geometry of the
molecule. The figure below illustrates these concepts for the
`trihydrogen cation <https://en.wikipedia.org/wiki/Trihydrogen_cation>`\_. Its equilibrium
geometry in the electronic ground state corresponds to the minimum energy of the potential
energy surface. At this minimum, the three hydrogen atoms are located at the vertices of an
equilateral triangle whose side length is the optimized bond length $d.$

|

![](/_static/demonstration_assets/mol_geo_opt/fig_pes.png)

|

In this tutorial, you will learn how to recast the problem of finding the equilibrium
geometry of a molecule in terms of a general variational quantum algorithm. The
central idea is to consider explicitly that the target electronic Hamiltonian $H(x)$
is a **parametrized** observable that depends on the nuclear coordinates $x.$ This
implies that the objective function, defined by the expectation value of the Hamiltonian
computed in the trial state prepared by a quantum computer, depends on both the quantum
circuit and the Hamiltonian parameters.

## The quantum algorithm in a nutshell

The goal of the variational algorithm is to find the global minimum of
the cost function $g(\\theta, x) = \\langle \\Psi(\\theta) \\vert H(x) \\vert \\Psi(\\theta) \\rangle$
with respect to the circuit parameters $\\theta$ and the
nuclear coordinates $x$ entering the electronic Hamiltonian of the molecule. To that end,
we use a gradient-descent method and follow a **joint** optimization scheme where the gradients of
the cost function with respect to circuit and Hamiltonian parameters are simultaneously computed
at each step. This approach does not require nested optimization of the state
parameters for each set of nuclear coordinates, as occurs in classical algorithms for
molecular geometry optimization, where the energy minimum is searched for along the potential energy
surface of the electronic state [^jensenbook].

In this tutorial we demonstrate how to use PennyLane to implement
quantum optimization of molecular geometries. The algorithm consists of the following steps:

#. Build the parametrized electronic Hamiltonian $H(x)$ of the molecule.

#. Design the variational quantum circuit to prepare the electronic trial state of the
molecule, $\\vert \\Psi(\\theta) \\rangle.$

#. Define the cost function $g(\\theta, x) = \\langle \\Psi(\\theta) \\vert H(x) \\vert
\\Psi(\\theta) \\rangle$.

#. Initialize the variational parameters $\\theta$ and $x.$ Perform a joint

$g(\\theta, x).$ The gradient with respect to the circuit parameters can be obtained

```
   \nabla_x g(\theta, x) = \langle \Psi(\theta) \vert \nabla_x H(x) \vert \Psi(\theta) \rangle.
```

Once the optimization is finalized, the circuit parameters determine the energy of the
electronic state, and the nuclear coordinates determine the equilibrium geometry of the
molecule in this state.

Let's get started! ⚛️

## Building the parametrized electronic Hamiltonian

In this example, we want to optimize the geometry of the trihydrogen cation
$\\mathrm{H}_3^+,$ described in a minimal basis set, where two electrons are shared
between three hydrogen atoms (see figure above). The molecule is specified by providing a list
with the symbols of the atomic species and a one-dimensional array with the initial
set of nuclear coordinates in `atomic units <https://en.wikipedia.org/wiki/Hartree_atomic_units>`_ .

Next, we need to build the parametrized electronic Hamiltonian $H(x).$
We use the Jordan-Wigner transformation [^seeley2012] to represent the fermionic
Hamiltonian as a linear combination of Pauli operators,

```
H(x) = \sum_j h_j(x) \prod_i^{N} \sigma_i^{(j)}.
```

The expansion coefficients $h_j(x)$ carry the dependence on the coordinates $x,$
the operators $\\sigma_i$ represent the Pauli group ${I, X, Y, Z},$ and
$N$ is the number of qubits required to represent the electronic wave function.

We define the function `H(x)` to build the parametrized Hamiltonian
of the trihydrogen cation using the
:func:`~.pennylane.qchem.molecular_hamiltonian` function.

## The variational quantum circuit

Here, we describe the second step of the quantum algorithm: define the quantum circuit
to prepare the electronic ground-state $\\vert \\Psi(\\theta)\\rangle$ of the
$\\mathrm{H}\_3^+$ molecule.

Six qubits are required to encode the occupation number of the molecular spin-orbitals.
To capture the effects of electronic correlations [^kohanoff2006], we need to prepare
the $N$-qubit system in a superposition of the Hartree-Fock state
$\\vert 110000 \\rangle$ with other states that differ by a double- or single-excitation.
For example, the state $\\vert 000011 \\rangle$ is obtained by exciting two particles
from qubits 0, 1 to 4, 5. Similarly, the state $\\vert 011000 \\rangle$ corresponds to a
single excitation from qubit 0 to 2. This can be done using the single-excitation and
double-excitation gates $G$ and $G^{(2)}$ [^qchemcircuits] implemented
in the form of Givens rotations in PennyLane. For more details see the tutorial
[demos/tutorial_givens_rotations](demos/tutorial_givens_rotations).

In addition, we use an adaptive algorithm [^geo_opt_paper] to select the excitation
operations included in the variational quantum circuit. The algorithm proceeds as follows:

#. Generate the indices of the qubits involved in all single- and
double-excitations.
For example, the indices of the singly-excited state $\\vert 011000 \\rangle$

#. Construct the circuit using all double-excitation gates. Compute the gradient

#. Include the selected double-excitation gates and repeat the process for the
single-excitation gates.

#. Build the final variational quantum circuit by including the selected gates.

For the $\\mathrm{H}\_3^+$ molecule in a minimal basis set we have a total of eight
excitations of the reference state. After applying the adaptive algorithm the final
quantum circuit contains only two double-excitation operations that act on the qubits
`[0, 1, 2, 3]` and `[0, 1, 4, 5]`. The circuit is illustrated in the figure below.

|

![](/_static/demonstration_assets/mol_geo_opt/fig_circuit.png)

|

To implement this quantum circuit, we use the
:func:`~.pennylane.qchem.hf_state` function to generate the
occupation-number vector representing the Hartree-Fock state

The `hf` array is used by the :class:`~.pennylane.BasisState` operation to initialize
the qubit register. Then, the :class:`~.pennylane.DoubleExcitation` operations are applied
First, we define the quantum device used to compute the expectation value.
In this example, we use the `default.qubit` simulator:

This circuit prepares the trial state

```
\vert\Psi(\theta_1, \theta_2)\rangle =
\mathrm{cos}(\theta_1)\mathrm{cos}(\theta_2)\vert110000\rangle -
\mathrm{cos}(\theta_1)\mathrm{sin}(\theta_2)\vert000011\rangle -
\mathrm{sin}(\theta_1)\vert001100\rangle,
```

where $\\theta_1$ and $\\theta_2$ are the circuit parameters that need to be
optimized to find the ground-state energy of the molecule.

## The cost function and the nuclear gradients

The third step of the algorithm is to define the cost function
$g(\\theta, x) = \\langle \\Psi(\\theta) \\vert H(x) \\vert\\Psi(\\theta) \\rangle.$ It
evaluates the expectation value of the parametrized Hamiltonian $H(x)$ in the
trial state $\\vert\\Psi(\\theta)\\rangle.$

We minimize the cost function $g(\\theta, x)$ using a gradient-based
method, and compute the gradients with respect to both the
circuit parameters $\\theta$ and the nuclear coordinates $x.$
The circuit gradients are computed analytically using the automatic differentiation
techniques available in PennyLane. The nuclear gradients are evaluated
by taking the expectation value of the gradient of the electronic Hamiltonian,

```
\nabla_x g(\theta, x) = \langle \Psi(\theta) \vert \nabla_x H(x) \vert \Psi(\theta) \rangle.
```

We use the :func:`finite_diff` function to compute the gradient of
the Hamiltonian using a central-difference approximation. Then, we evaluate the expectation
value of the gradient components $\\frac{\\partial H(x)}{\\partial x_i}.$ This is implemented by
the function `grad_x`:

## Optimization of the molecular geometry

Finally, we proceed to minimize our cost function to find the ground state equilibrium
geometry of the $\\mathrm{H}\_3^+$ molecule. As a reminder,
the circuit parameters and the nuclear coordinates will be jointly optimized at
each optimization step. This approach does not require nested VQE
optimization of the circuit parameters for each set of nuclear coordinates.

First, we initialize the circuit parameters $\\theta.$ The angles
$\\theta_1$ and $\\theta_2$ are set to zero so that the
initial state $\\vert\\Psi(\\theta_1, \\theta_2)\\rangle$
is the Hartree-Fock state.

The initial set of nuclear coordinates $x,$ defined at
the beginning of the tutorial, was computed classically within the Hartree-Fock
approximation using the GAMESS program [^ref_gamess]. This is a natural choice
for the starting geometry that we are aiming to improve due to the electronic
correlation effects included in the trial state $\\vert\\Psi(\\theta)\\rangle.$

We carry out the optimization over a maximum of 36 steps.
The circuit parameters and the nuclear coordinates are optimized until the
maximum component of the nuclear gradient $\\nabla_x g(\\theta,x)$ is
less than or equal to $10^{-5}$ Hartree/Bohr. Typically, this is the
convergence criterion used for optimizing molecular geometries in
quantum chemistry simulations.

store the values of the cost function

Next, we plot the values of the ground state energy of the molecule
and the bond length as a function of the optimization step.

|
Notice that despite the fact that the ground-state energy is already converged
within chemical accuracy ($0.0016$ Ha) after the first iteration, more
optimization steps are required to find the equilibrium bond length of the
molecule.

The figure below animates snapshots of the atomic structure of the
trihydrogen cation as the quantum algorithm was searching for the equilibrium
geometry. For visualization purposes, the initial nuclear coordinates were
generated by perturbing the HF geometry. The quantum algorithm
is able to find the correct equilibrium geometry of the $\\mathrm{H}\_3^+$
molecule where the three H atoms are located at the vertices of an equilateral triangle.

|

![](/_static/demonstration_assets/mol_geo_opt/fig_movie.gif)

|

To summarize, we have shown how the scope of variational quantum algorithms can be
extended to perform quantum simulations of molecules involving both the electronic and
the nuclear degrees of freedom. The joint optimization scheme described here
is a generalization of the usual VQE algorithm where only the electronic
state is parametrized. Extending the applicability of the variational quantum algorithms to
target parametrized Hamiltonians could be also relevant to simulate the optical properties of
molecules where the fermionic observables depend also on the electric field of the
incoming radiation [^pulay].

## References

```
F. Jensen. "Introduction to computational chemistry".
(John Wiley & Sons, 2016).


Jacob T. Seeley, Martin J. Richard, Peter J. Love. "The Bravyi-Kitaev transformation for

(2012).
<https://aip.scitation.org/doi/abs/10.1063/1.4768229>`__


Jorge Kohanoff. "Electronic structure calculations for solids and molecules: theory and


J.M. Arrazola, O. Di Matteo, N. Quesada, S. Jahangiri, A. Delgado, N. Killoran.
"Universal quantum circuits for quantum chemistry". arXiv:2106.13839, (2021)


M.W. Schmidt, K.K. Baldridge, J.A. Boatz, S.T. Elbert, M.S. Gordon, J.H. Jensen,
S. Koseki, N. Matsunaga, K.A. Nguyen, S.Su, *et al.* "General atomic and molecular

<https://onlinelibrary.wiley.com/doi/10.1002/jcc.540141112>`__


A. Delgado, J.M. Arrazola, S. Jahangiri, Z. Niu, J. Izaac, C. Roberts, N. Killoran.
"Variational quantum algorithm for molecular geometry optimization".
arXiv:2106.13840, (2021)


P. Pulay.
"Analytical derivative methods in quantum chemistry".
`Advances in Chemical Sciences (1987)
<https://onlinelibrary.wiley.com/doi/10.1002/9780470142943.ch4>`__
```
