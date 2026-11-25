<!-- 由 demo2md.py 从 tutorial_qubit_tapering/demo.py 转换 -->

Qubit tapering

The performance of variational quantum algorithms is considerably limited by the number of qubits
required to represent wave functions. In the context of quantum chemistry, this
limitation hinders the treatment of large molecules with algorithms such as the :doc:`variational quantum eigensolver (VQE) <demos/tutorial_vqe>`. Several approaches have been developed to reduce the qubit requirements for
quantum chemistry calculations. In this tutorial, we demonstrate the symmetry-based qubit
tapering approach which allows reducing the number of qubits required to perform molecular quantum
simulations based on the $\\mathbb{Z}\_2$ symmetries present in molecular Hamiltonians
[^bravyi2017] [^setia2019].

A molecular Hamiltonian in the qubit basis can be expressed as a linear combination of Pauli words
as

where $h_i$ is a real coefficient and $P_i$ is a tensor product of Pauli and
identity operators acting on $M$ qubits

The main idea in the symmetry-based qubit tapering approach is to find a unitary operator $U$
that transforms $H$ to a new Hamiltonian $H'$ which has the same eigenvalues as
$H$

such that each $\\mu_i$ term in the new Hamiltonian always acts trivially, e.g., with an
identity or a Pauli operator, on a set of qubits. This allows tapering-off those qubits from the
Hamiltonian.

For instance, consider the following Hamiltonian

where all terms in the Hamiltonian act on the second qubit with the $X$ operator. It is
straightforward to show that each term in the Hamiltonian commutes with $I_0 X_1$ and the
ground-state eigenvector of $H'$ is also an eigenvector of $I_0 X_1$ with eigenvalues
$\\pm 1.$ We can also rewrite the Hamiltonian as

which gives us

where $|\\psi \\rangle$ is an eigenvector of $H'.$ This means that the Hamiltonian
$H$ can be simplified as

The tapered Hamiltonian $H\_{tapered}$ has the eigenvalues

and

depending on the value of the $\\pm 1$ prefactor. The eigenvalues of the original Hamiltonian
$H$ are

which are thus reproduced by the tapered Hamiltonian.

More generally, we can construct the unitary $U$ such that each $\\mu_i$ term acts with a
Pauli-X operator on a set of qubits
$\\left { j \\right }, j \\in \\left { l, ..., k \\right }$ where $j$ is the qubit label.
This guarantees that each term of the transformed Hamiltonian commutes with each of the Pauli-X
operators applied to the $j$-th qubit:

and the eigenvectors of the transformed Hamiltonian $H'$ are also eigenvectors of each of the
$X^{j}$ operators. Then we can factor out all of the $X^{j}$ operators from the
transformed Hamiltonian and replace them with their eigenvalues $\\pm 1.$ This gives us a
set of tapered Hamiltonians depending on which eigenvalue $\\pm 1$ we chose for each of the
$X^{j}$ operators. For instance, in the case of two tapered qubits, we have four eigenvalue
sectors: $[+1, +1]$, $[-1, +1]$, $[+1, -1],$ $[-1, -1].$ In these tapered
Hamiltonians, the set of $\\left { j \\right }, j \\in \\left { l, ..., k \\right }$ qubits
are eliminated. For tapered molecular Hamiltonians, it is possible to determine the optimal sector
of the eigenvalues that corresponds to the ground state. This is explained in more detail in the
following sections.

The unitary operator $U$ can be constructed as a
`Clifford <https://en.wikipedia.org/wiki/Clifford_gates>`\_\_ operator [^bravyi2017]

where $\\tau$ denotes the generators of the symmetry group of $H$ and
$X^{q}$ operators act on those qubits that will be ultimately tapered off from
the Hamiltonian. The symmetry group of the Hamiltonian is defined as an Abelian group of Pauli words that commute
with each term in the Hamiltonian (excluding $−I$). The
`generators <https://en.wikipedia.org/wiki/Generating_set_of_a_group>`\_\_ of the symmetry group are
those elements of the group that can be combined, along with their inverses, to create any other
member of the group.

Let's use the qubit tapering method and obtain the ground state energy of the `Helium hydride cation <https://en.wikipedia.org/wiki/Helium_hydride_ion>`\_\_ $\\textrm{HeH}^+.$

## Tapering the molecular Hamiltonian

In PennyLane, a [molecular Hamiltonian](demos/tutorial_quantum_chemistry) can be created by specifying the atomic symbols and
coordinates.

This Hamiltonian contains 27 terms where each term acts on up to four qubits.

We can now obtain the symmetry generators and the $X^{j}$ operators that are
used to construct the unitary $U$ operator that transforms the $\\textrm{HeH}^+$
Hamiltonian. In PennyLane, these are constructed by using the
:func:`~.pennylane.symmetry_generators` and :func:`~.pennylane.paulix_ops` functions.

Once the operator $U$ is applied, each of the Hamiltonian terms will act on the qubits
$q_2, q_3$ either with the identity or with a Pauli-X operator. For each of these qubits,
we can simply replace the Pauli-X operator with one of its eigenvalues $+1$ or $-1.$
This results in a total number of $2^k$ Hamiltonians, where $k$ is the number of
tapered-off qubits and each Hamiltonian corresponds to one eigenvalue sector. The optimal sector
corresponding to the ground-state energy of the molecule can be obtained by using the
:func:`~.pennylane.qchem.optimal_sector` function.

The optimal eigenvalues are $-1, -1$ for qubits $q_2, q_3,$ respectively. We can now
build the tapered Hamiltonian with the :func:`~.pennylane.taper` function which
constructs the operator $U,$ applies it to the Hamiltonian and finally tapers off the
qubits $q_2, q_3$ by replacing the Pauli-X operators acting on those qubits with the optimal
eigenvalues.

The new Hamiltonian has only 9 non-zero terms acting on only 2 qubits! We can verify that the
original and the tapered Hamiltonian both give the correct ground state energy of the
$\\textrm{HeH}^+$ cation, which is $-2.862595242378$ Ha computed with the full
configuration interaction (FCI) method. In PennyLane, it's possible to build a sparse matrix
representation of Hamiltonians. This allows us to directly diagonalize them to obtain exact values
of the ground-state energies.

Note that a second-quantized Hamiltonian is independent of the number of electrons and its
eigenspectrum contains the energies of the neutral and charged molecules. Therefore, the
smallest eigenvalue returned by :func:`~.pennylane.eigvals` for a molecular Hamiltonian
might correspond to the neutral or charged molecule. While in the case of $\\textrm{HeH}^+,$
qubit tapering allows specifying the optimal sector of the eigenvectors corresponding only to the
correct number of electrons, it is generally guaranteed that the optimal sector covers all
eigenvectors with the correct number of electrons, but may contain additional eigenvectors of
different charge. Therefore, the ground-state energy of the $\\textrm{HeH}^+$ cation is
the smallest eigenvalue of the tapered Hamiltonian.

## Tapering the reference state

The ground state Hartree-Fock energy of $\\textrm{HeH}^+$ can be computed by directly
applying the Hamiltonians to the Hartree-Fock state. For the tapered Hamiltonian, this requires
transforming the Hartree-Fock state with the same symmetries obtained for the original
Hamiltonian. This reduces the number of qubits in the Hartree-Fock state to match that of the
tapered Hamiltonian. It can be done with the :func:`~.pennylane.qchem.taper_hf` function.

Recall that the original Hartree-Fock state for the $\\textrm{HeH}^+$ cation is
$[1 1 0 0].$ We can now generate the qubit representation of these states and compute the
Hartree-Fock energies for each Hamiltonian.

These values are identical to the reference Hartree-Fock energy $-2.8543686493$ Ha.

## VQE simulation

Finally, we can use the tapered Hamiltonian and the tapered reference state to perform a VQE
simulation and compute the ground-state energy of the $\\textrm{HeH}^+$ cation. We build a
tapered variational ansatz [[3]](demos/tutorial_givens_rotations)
that prepares an entangled state by evolving the tapered Hartree-Fock state using the tapered
particle-conserving gates, i.e., the :func:`~.pennylane.SingleExcitation` and
:func:`~.pennylane.DoubleExcitation` operations tapered using
:func:`~.pennylane.qchem.taper_operation`.

We define an optimizer and the initial values of the circuit parameters and optimize the circuit
parameters with respect to the ground state energy.

The computed energy matches the FCI energy, $-2.862595242378$ Ha, while the number of qubits
and the number of Hamiltonian terms are significantly reduced with respect to their original
values.

## Conclusions

Molecular Hamiltonians possess symmetries that can be leveraged to reduce the number of qubits
required in quantum computing simulations. This tutorial introduces a PennyLane functionality that
can be used for qubit tapering based on $\\mathbb{Z}\_2$ symmetries. The procedure includes
obtaining tapered Hamiltonians and tapered reference states that can be used in variational
quantum algorithms such as VQE.

## References

```
Sergey Bravyi, Jay M. Gambetta, Antonio Mezzacapo, Kristan Temme, "Tapering off qubits to


Kanav Setia, Richard Chen, Julia E. Rice, Antonio Mezzacapo, Marco Pistoia, James Whitfield,
"Reducing qubit requirements for quantum simulation using molecular point group symmetries".
`arXiv:1910.14644 <https://arxiv.org/abs/1910.14644>`__
```
