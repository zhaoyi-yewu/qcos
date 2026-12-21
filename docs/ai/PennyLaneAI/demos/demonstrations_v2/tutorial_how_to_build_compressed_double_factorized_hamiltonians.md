<!-- 由 demo2md.py 从 tutorial_how_to_build_compressed_double_factorized_hamiltonians/demo.py 转换 -->

In the above expression of $H$, the two-body tensor $g\_{pqrs}$
can be rearranged to define $V\_{pqrs}$ in the `chemist notation <http://vergil.chemistry.gatech.edu/notes/permsymm/permsymm.pdf>`_,
which leads to a one-body offset term $\\sum_{s} V\_{pssq}$. This
allows us to rewrite the Hamiltonian as:

with the transformed one-body terms $T\_{pq} = h\_{pq} - 0.5 \\sum\_{s} g\_{pqss}$.
We can obtain the $V\_{pqrs}$ and $T\_{pq}$ tensors as:

A key feature of this representation is that the modified two-body terms can be factorized
into a sum of low-rank terms, which can be used to efficiently simulate the Hamiltonian [^cdf2].
We will see how to do this with the double-factorization methods in the next section.

## Double factorizing the Hamiltonian

The double factorization of a Hamiltonian can be described as a Hamiltonian manipulation
technique based on decomposing $V\_{pqrs}$ into symmetric tensors $L^{(t)}$
called *factors*, such that $V\_{pqrs} = \\sum_t^T L\_{pq}^{(t)} L\_{rs}^{(t) {\\dagger}}$
and the rank $T \\leq N^2$, where $N$ is the number of orbitals. We can do this
by performing an eigenvalue or a pivoted Cholesky decomposition of the modified two-body
tensor. Moreover, each of the $L^{(t)}$ can be further eigendecomposed as
$L^{(t)}_{pq} = \\sum_{i} U\_{pi}^{(t)} W_i^{(t)} U\_{qi}^{(t)}$ to perform a second
tensor factorization. This enables us to express the two-body tensor $V\_{pqrs}$ in
the following double-factorized form in terms of orthonormal core tensors $Z^{(t)}$
and symmetric leaf tensors $U^{(t)}$ \[^cdf2\]:

where $Z\_{ij}^{(t)} = W_i^{(t)} W_j^{(t)}$. This decomposition is referred
to as the *explicit* double factorization (XDF) and decreases the number of terms
in the qubit basis from $O(N^4)$ to $O(N^3)$, assuming the rank of the
second tensor factorization to be $O(N)$. In PennyLane, this can be done using the
:func:`~pennylane.qchem.factorize` function, where one can choose the decomposition method for
the first tensor factorization (`cholesky`), truncate the resulting factors by discarding
the ones with individual contributions below a specified threshold (`tol_factor`), and
optionally control the ranks of their second factorization (`tol_eigval`) as shown below:

## Performing block-invariant symmetry shift

We can further improve the double-factorization by employing the block-invariant
symmetry shift (BLISS) technique, which modifies the Hamiltonian's action on the
undesired electron-number subspace [^bliss]. It helps decrease the one-norm and
the spectral range of the Hamiltonian. In PennyLane, this symmetry shift can be
done using the :func:`~pennylane.qchem.symmetry_shift` function, which returns
the symmetry-shifted integral tensors and core constant:

Then we can use these shifted terms to obtain a double-factorized representation of
the Hamiltonian that has a lower one-norm than the original one. For instance, we can
compare the improvement in the one-norm of the shifted Hamiltonian over the original one
by accessing the :class:`~.pennylane.estimator.qpe_resources.DoubleFactorization`'s `lamb` attribute:

## Compressing the double factorization

In many practical scenarios, the double factorization method can be further optimized by
performing a numerical tensor-fitting of the decomposed two-body terms to obtain $V^\\prime$
such that the approximation error $||V - V^\\prime||$ remains below a desired threshold
[^cdf]. This is referred to as the *compressed* double factorization (CDF) as it reduces the
number of terms in the factorization of the two-body term from $O(N^3)$ to $O(N)$
and achieves lower approximation errors than the truncated XDF. Compression can be done by
beginning with $O(N)$ random core and leaf tensors and optimizing them based on the
following cost function $\\mathcal{L}$ in a greedy manner:

where $|\\cdot|_{\\text{F}}$ denotes the Frobenius norm, $\\rho$ is a constant
scaling factor, and $|\\cdot|^\\gamma$ specifies the optional L1 and L2 `regularization <https://en.wikipedia.org/wiki/Regularization_(mathematics)#L1_and_L2_Regularization>`_
that improves the energy variance of the resulting representation. In PennyLane, this
compression can be done by using the `compressed=True` keyword argument in the
:func:`~pennylane.qchem.factorize` function. The regularization term will be included
if the `regularization` keyword argument is set to either `"L1"` or `"L2"`:

While the previous shape output for the factors `(10, 4, 4)` meant we had $10$ two-body
terms in our factorization, the current shape output `(6, 4, 4)` indicates that we have
$6$ terms. This means that the number of terms in the factorization has decreased almost
by half, which is quite significant!

## Constructing the double-factorized Hamiltonian

We can eigendecompose the one-body tensor to obtain similar orthonormal $U^{(0)}$ and
symmetric $Z^{(0)}$ tensors for the one-body term and use the compressed factorization
of the two-body term described in the previous section to express the Hamiltonian in the
double-factorized form as:

This Hamiltonian can be easily mapped to the qubit basis via [Jordan-Wigner transformation](demos/tutorial_mapping) (JWT) using
$a_p^\\dagger a_p = n_p \\mapsto 0.5 * (1 - z_p)$, where $n_p$ is the number
operator and $z_p$ is the Pauli-Z operation acting on the qubit corresponding to
orbital $p$. The mapped form naturally gives rise to a measurement grouping, where
the terms within the basis transformation $U^{(i)}$ can be measured simultaneously.
These can be obtained with the :func:`~pennylane.qchem.basis_rotation` function, which
performs the double-factorization and JWT automatically.

Another advantage of the double-factorized form is the efficient simulation of the Hamiltonian
evolution. Before discussing it in the next section, we note that mapping a two-body term to
the qubit basis will result in two additional one-qubit Pauli-Z terms. We can simplify their
simulation circuits by accounting for these additional terms directly in the one-body tensor
using a correction `one_body_extra`. We can then decompose the corrected one-body terms into
the orthonormal $U^{\\prime(0)}$ and symmetric $Z^{\\prime(0)}$ tensors instead:

We can now specify the Hamiltonian programmatically in the (compressed)
double-factorized form as a `dict` object with the following three keys:
`nuc_constant` ($\\mu$),
`core_tensors` ($\\left[ Z^{\\prime(0)}, Z^{(t_1)}, \\ldots, Z^{(t_T)} \\right]$), and
`leaf_tensors` ($\\left[ U^{\\prime(0)}, U^{(t_1)}, \\ldots, U^{(t_T)} \\right]$):

## Simulating the double-factorized Hamiltonian

To simulate the time evolution of the CDF Hamiltonian,
we will first need to learn how to apply the unitary operations
represented by the exponentiated leaf and core tensors. The former can be done using the
:class:`~.pennylane.BasisRotation` operation, which implements the unitary transformation
$\\exp \\left( \\sum\_{pq}[\\log U]_{pq} (a^\\dagger_p a_q - a^\\dagger_q a_p) \\right)$
using the `Givens rotation networks <https://docs.pennylane.ai/en/stable/code/api/pennylane.math.decomposition.givens_decomposition.html>`_
that can be efficiently implemented on quantum hardware. The `leaf_unitary_rotation`
function below does this for a leaf tensor:

Similarly, the unitary transformation for the core tensors can be applied efficiently
via the `core_unitary_rotation` function defined below. The function uses the
:class:`~.pennylane.RZ` and :class:`~.pennylane.IsingZZ` gates for implementing
the diagonal and entangling phase rotations for the one- and two-body core tensors,
respectively, and :class:`~.pennylane.GlobalPhase` for the corresponding global phases:

We can now use these functions to approximate the evolution operator $e^{-iHt}$ for
a time $t$ with the Suzuki-Trotter product formula, which uses symmetrized products
$S_m$ defined for an order $m \\in [1, 2, 4, \\ldots, 2k \\in \\mathbb{N}]$
and repeated multiple times [^trotter]. In general, this can be easily implemented for
standard non-factorized Hamiltonians using the :class:`~.pennylane.TrotterProduct` operation,
which defines these products recursively, leading to an exponential scaling in its complexity
with the number of terms in the Hamiltonian and making it inefficient for larger system sizes.

The exponential scaling can be improved to a great extent by working with the compressed
double-factorized form of the Hamiltonian as it allows reducing the number of terms in the
Hamiltonian from $O(N^4)$ to $O(N)$. While doing this is not directly supported
in PennyLane in the form of a template, we can still implement the first-order Trotter
step using the following :func:`CDFTrotterStep` function that uses the CDF Hamiltonian
with the `leaf_unitary_rotation` and `core_unitary_rotation` functions defined earlier.
We can then use the :func:`~.pennylane.trotterize` function to implement any higher-order
Suzuki-Trotter products. It is crucial to wrap these steps in :func:`~.pennylane.prod`; this ensures
the sequence of operators are preserved as a single block which prevents
:func:`~.pennylane.trotterize` from re-ordering or reversing the internal terms.

We now use this function to simulate the evolution of the $H_4$ Hamiltonian
described in the compressed double-factorized form for a given number of
steps `n_steps` and starting from a Hartree-Fock state `hf_state`
with the following circuit that applies a second-order Trotter product:

We now test the accuracy of the Hamiltonian simulation by evolving the
Hartree-Fock state analytically ourselves and testing the fidelity
of the `evolved_state` with the `circuit_state`:

As we can see, the fidelity of the evolved state from the circuit is close to
$1.0$, which indicates that the evolution of the CDF Hamiltonian sufficiently
matches that of the original one.

## Conclusion

Compressed double-factorized representation for the Hamiltonians serves three key purposes.
First, it provides for a more compact representation of the Hamiltonian that can be stored
and manipulated easier. Second, it allows more efficient simulations of the Hamiltonian
time evolution because the number of terms is reduced quadratically. Third, the compact
representation can be further manipulated to reduce the one-norm of the Hamiltonian, which
helps reduce the simulation cost when using block encoding or qubitization techniques.
Overall, employing CDF-based Hamiltonians for quantum chemistry problems provides a
relatively promising path to reducing the complexity of fault-tolerant quantum algorithms.

## References

```
Oumarou Oumarou, Maximilian Scheurer, Robert M. Parrish, Edward G. Hohenstein, and Christian Gogolin,
"Accelerating Quantum Computations of Chemistry Through Regularized Compressed Double Factorization",
`Quantum 8, 1371 <https://doi.org/10.22331/q-2024-06-13-1371>`__, 2024.


Jeffrey Cohn, Mario Motta, and Robert M. Parrish,
"Quantum Filter Diagonalization with Compressed Double-Factorized Hamiltonians",
`PRX Quantum 2, 040352 <https://journals.aps.org/prxquantum/abstract/10.1103/PRXQuantum.2.040352>`__, 2021.


Ignacio Loaiza, and Artur F. Izmaylov,
"Block-Invariant Symmetry Shift: Preprocessing technique for second-quantized Hamiltonians to improve their decompositions to Linear Combination of Unitaries",
`arXiv:2304.13772 <https://arxiv.org/abs/2304.13772>`__, 2023.


Sergiy Zhuk, Niall Robertson, and Sergey Bravyi,
"Trotter error bounds and dynamic multi-product formulas for Hamiltonian simulation",
`arXiv:2306.12569 <https://arxiv.org/abs/2306.12569>`__, 2023.
```
