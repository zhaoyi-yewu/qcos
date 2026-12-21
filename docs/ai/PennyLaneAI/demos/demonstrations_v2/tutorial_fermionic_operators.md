<!-- 由 demo2md.py 从 tutorial_fermionic_operators/demo.py 转换 -->

Fermionic operators

Fermionic creation and annihilation operators are commonly used to construct
`Hamiltonians <https://codebook.xanadu.ai/H.3>`\_ and other observables of molecules and spin
systems [^surjan]. In this demo, you will learn how to use PennyLane to create fermionic operators
and map them to a qubit representation for use in quantum algorithms.

## Constructing fermionic operators

The fermionic `creation and annihilation <https://en.wikipedia.org/wiki/Creation_and_annihilation_operators>`\_
operators can be constructed in PennyLane similarly to Pauli operators by using
:class:`~.pennylane.FermiC` and :class:`~.pennylane.FermiA` for creation and annihilation operators,
respectively.

We used the compact notations `a0_dag` to denote a creation operator applied to
the $0\\text{th}$ orbital and `a1` to denote an annihilation operator applied to the
$1\\text{st}$ orbital. Once created, these operators can be multiplied or added to each other
to create new operators. A product of fermionic operators will be called a *Fermi word* and a
linear combination of Fermi words will be called a *Fermi sentence*.

In this simple example, we first created the operator $a^{\\dagger}\_0 a_1$ and then created
the linear combination $1.3 a^{\\dagger}\_0 a_1 + 2.4 a_1.$ We can also perform
arithmetic operations between Fermi words and Fermi sentences.

Beyond multiplication, summation, and subtraction, we can exponentiate fermionic operators in
PennyLane to an integer power. For instance, we can create a more complicated operator

```
1.2 \times a_0^{\dagger} + 0.5 \times a_1 - 2.3 \times \left ( a_0^{\dagger} a_1 \right )^2,
```

in the same way that you would write down the operator on a piece of paper:

This Fermi sentence can be mapped to the qubit basis using the
`Jordan-Wigner <https://en.wikipedia.org/wiki/Jordan%E2%80%93Wigner_transformation>`\_
transformation to get a linear combination of Pauli operators.

## Fermionic Hamiltonians

Now that we have nice tools to create and manipulate fermionic operators, we can build some
interesting fermionic Hamiltonians.

A toy model
^^^^^^^^^^^
Our first example is a toy Hamiltonian inspired by the
`Hückel method <https://en.wikipedia.org/wiki/H%C3%BCckel_method>`\_, which is a method for
describing molecules with alternating single and double bonds. Our toy model is a simplified
version of the Hückel Hamiltonian and assumes only two orbitals and a single electron.

```
H = \alpha \left (a^{\dagger}_0 a_0  + a^{\dagger}_1 a_1 \right ) +
    \beta \left (a^{\dagger}_0 a_1  + a^{\dagger}_1 a_0 \right ).
```

This Hamiltonian can be constructed with pre-defined values $\\alpha = 0.01$ and
$\\beta = -0.02.$

The fermionic Hamiltonian can be converted to the qubit Hamiltonian with:

The matrix representation of the qubit Hamiltonian in the computational basis can be diagonalized
to get its eigenpairs.

Hydrogen molecule
^^^^^^^^^^^^^^^^^
The `second quantized <https://en.wikipedia.org/wiki/Second_quantization>`\_ molecular electronic
Hamiltonian is usually constructed as

$$
H = \\sum\_{\\alpha \\in {\\uparrow, \\downarrow } } \\sum\_{pq} c\_{pq} a\_{p,\\alpha}^{\\dagger}
a\_{q, \\alpha} + \\frac{1}{2} \\sum\_{\\alpha, \\beta \\in {\\uparrow, \\downarrow } } \\sum\_{pqrs}
c\_{pqrs} a\_{p, \\alpha}^{\\dagger} a\_{q, \\beta}^{\\dagger} a\_{r, \\beta} a\_{s, \\alpha},
$$

where $\\alpha$ and $\\beta$ denote the electron spin and $p, q, r, s$ are the
orbital indices. The coefficients $c$ are integrals over
molecular orbitals that are obtained from
`Hartree-Fock <https://pennylane.ai/demos/tutorial_differentiable_HF#the-hartree-fock-method>`\_
calculations. These integrals can be computed with PennyLane using the
:func:`~.pennylane.qchem.electron_integrals` function. We can build the molecular Hamiltonian for
the hydrogen molecule as an example. We first define the atom types and the atomic coordinates.

Then we compute the one- and two-electron integrals, which are the coefficients $c$ in the
second quantized molecular Hamiltonian defined above. We also obtain the core constant, which is
later used to calculate the contribution of the nuclear energy to the Hamiltonian.

These integrals are computed over molecular orbitals. Each molecular orbital contains a pair of
electrons with different spins. We have assumed that the spatial distribution of these electron
pairs is the same to simplify the calculation of the integrals. However, to properly account for
all electrons, we need to duplicate the integrals for electrons with the same spin. For example,
the $pq$ integral, which is the integral over the orbital $p$ and the orbital
$q,$ can be used
for both spin-up and spin-down electrons. Then, if we have a $2 \\times 2$ matrix of such
integrals, it will become a $4 \\times 4$ matrix. The code block below simply extends the
integrals by duplicating terms to account for both spin-up and spin-down electrons.

We can now construct the fermionic Hamiltonian for the hydrogen molecule. The one-body terms,
which are the first part in the Hamiltonian above, can be added first. We will use
`itertools <https://docs.python.org/3/library/itertools.html#module-itertools>`\_ to efficiently
create all the combinations we need. Some of these combinations are not allowed because of spin
restrictions and we need to exclude them. You can find more details about
constructing a molecular Hamiltonian in reference [^surjan].

The two-body terms can be added with:

We then simplify the Hamiltonian to remove terms with negligible coefficients and then map it to
the qubit basis.

We also need to include the contribution of the nuclear energy.

This gives us the qubit Hamiltonian which can be used as an input for quantum algorithms. We can
also compute the ground-state energy by diagonalizing the matrix representation of the
Hamiltonian in the computational basis.

## Summary

This demo explains how to create and manipulate fermionic operators in PennyLane, which is as
easy as writing the operators on paper. PennyLane supports several arithmetic operations between
fermionic operators and provides tools for mapping them to the qubit basis. This makes it easy and
intuitive to construct complicated fermionic Hamiltonians such as
[molecular Hamiltonians](demos/tutorial_quantum_chemistry).

## References

```
Peter R. Surjan, "Second Quantized Approach to Quantum Chemistry". Springer-Verlag, 1989.
```
