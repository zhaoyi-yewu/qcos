<!-- 由 demo2md.py 从 tutorial_qksd_qsp_qualtran/demo.py 转换 -->

## Quantum Krylov Subspace Diagonalization

QKSD is a notable candidate algorithm for fault-tolerant quantum computing that approximates the
low-lying eigenvalues and eigenstates of a large Hamiltonian by focusing on a smaller subspace of the same
Hamiltonian [^QKSD]. The general steps to perform QKSD are:

- Obtain the Hamiltonian, $\\hat{H}$, describing a system of interest, e.g., a molecule.
- Define a `Krylov subspace <https://en.wikipedia.org/wiki/Krylov_subspace>`\_ $\\mathcal{K}$
  defined by the span of quantum states $| \\psi\_{k = 0, \\dots, D-1} \\rangle$, where $D$ is the Krylov
  dimension and $| \\psi_k \\rangle$ can be efficiently prepared on a quantum computer.
- Project $\\hat{H}$ into the Krylov subspace with a quantum computer, resulting in a new,
  "smaller" Hamiltonian $\\tilde{H}$ whose eigenvalues and eigenstates approximate those of
  $\\hat{H}$.
- Calculate the overlap matrix, $\\tilde{S}$, defined by the inner-products of each element
  of the Krylov subspace.
- Solve the generalized eigenvalue problem:
  $\\tilde{H}c^m = E_m \\tilde{S}c^m$ on a classical computer,
  where $c^m$ are the eigenstates of $\\tilde{H}$.

The result of this generalized eigenvalue problem gives approximations of the low-lying
eigenenergies and eigenstates of the Hamiltonian [^QKSD], including the Krylov ground-state,
$|\\Psi_0\\rangle = \\sum_k c^0_k | \\psi_k \\rangle$.
Such an eigenstate is a linear combination of the states spanning the Krylov subspace and can
be prepared with [QSP](demos/function_fitting_qsp), as we will see
shortly.

Let's now apply the above formalism to a familiar example: the $H_2O$ molecule. We will use
the Jordan-Wigner mapping of the $H_2O$ Hamiltonian with an active space of 4 electrons in 4
molecular orbitals in the cc-pVDZ basis. To save time on this computationally-expensive basis, we
provide pre-calculated coefficients and Pauli words for this Hamiltonian below. It is also possible
to obtain these values for other molecules and basis sets using either
`PennyLane Datasets <https://pennylane.ai/datasets/h2o-molecule>`\_ or the :mod:`pennylane.qchem`
module. We use the pre-calculated results below to create a :class:`~pennylane.ops.Hamiltonian` object.

Next, we will define the Krylov subspace, $\\mathcal{K}$.
We first define the states that span $\\mathcal{K}$:

where $T_k$ is the $k$-th Chebyshev polynomial and $|\\psi_0\\rangle$ is the
Hartree-Fock state. The Chebyshev polynomials are defined by:

Other subspace definitions are possible [^QKSD], but we choose
`Chebyshev polynomials <https://en.wikipedia.org/wiki/Chebyshev_polynomials>`\_
for convenience. The reason for this is that we plan to
prepare the Krylov ground-state using QSP, which directly implements Chebyshev polynomials.
Other types of functions or polynomials would first need to be converted into
Chebyshev polynomials, adding more complexity to our program.

With the states defined, the Krylov subspace of dimension $D$ is then:

After projecting $\\hat{H}$ into $\\mathcal{K}$ and solving the generalized eigenvalue
problem described above, we obtain the Krylov ground-state [^QKSD],

where $c_k^m$ is the $k$-th coefficient of the $m$-th eigenstate of
$\\tilde{H}$. We pre-calculate these coefficients and use them to obtain the
QSP rotation angles that prepare the QKSD ground-state in the section below.

## Using QSP to directly create the QKSD ground-state

Only using QKSD to calculate one-particle or two-particle reduced density matrices
results in a quadratic scaling of the number of expectation
values that need to be measured with respect to the Krylov dimension, $D$ [^Oumarou].
Instead, reference [^Oumarou] shows that it is possible to reduce this to constant scaling by preparing
$|\\Psi_0\\rangle$ via QSP and measuring individual terms of the Hamiltonian.
The QSP circuit we will use, $U\_\\text{QSP}$, is defined as a series of alternating
block-encoding, $U\_\\text{BE}$, and rotation operators, $S$, such that
[^qspref] [^Oumarou] :

This QSP circuit prepares a Chebyshev polynomial of the block-encoded Hamiltonian:

With specific rotation angles, $\\phi$, $U\_\\text{QSP}$ implements the
Chebyshev polynomial corresponding to the Krylov ground-state:

For more details about implementing polynomials of block-encoded Hamiltonians, block-encoding
operators, and rotation operators, see the
[Intro to QSVT demo](demos/tutorial_intro_qsvt).

Measuring the reduced density matrices

```

The elements of the one-particle reduced density matrix, $\gamma_{pq}$, are obtained by
measuring the expectation value of the fermionic one-particle excitation operators acting on
the Krylov ground-state [^Oumarou]. That is,


where $a^{\dagger}$ and $a$ are the creation and annihilation operators, respectively.
The indices $p$ and $q$ determine in which orbital particles are added or removed. 

We can obtain these expectation values by measuring the right observables and post-processing
the result according to reference [^Oumarou]. Specifically, we use the Jordan-Wigner mapping of
the fermionic one-particle excitation operators and measure the resulting Pauli word observables.
By measuring each Pauli word, $P$ and a product of the Pauli word and a reflection around 0,
$R_0P$, we obtain:  


These measurements can then be combined according to [^Oumarou]


giving the value of $\gamma_{pq}$ for the Hamiltonian in the Jordan-Wigner mapping. Note 
that it is also possible to obtain the two-particle reduced density matrix,
$\Gamma_{pqrs}$, by following the same protocol for fermionic two-particle excitation
operators, $a^{\dagger}_p a^{\dagger}_q a_r a_s$.

Now let's see how to build the QSP circuit and measurements in PennyLane.

Defining the QSP circuit
~~~~~~~~~~~~~~~~~~~~~~~~

To define the QSP circuit, we first create a function to implement the rotations, $S$. The
block-encoding, $U_\text{BE}$, will be implemented via the :class:`~pennylane.PrepSelPrep`
class. We then create a QSP template to alternate between $U_\text{BE}$ and $S$.
Alternating between these operations
will prepare a Chebyshev polynomial of the input block-encoded matrix.

Since QSP can only produce fixed-parity real Chebyshev polynomials [^qspref] and our QKSD ground-state has
complex polynomials, we also create a template that combines the real and imaginary parts of the
polynomial.

Additionally, we require a template to perform the $R_0$ reflection for our measurements.

We will also need to split even- and odd-parity polynomial terms, which is captured in the
final circuit below. Since we have split the polynomial and implemented each part via a separate QSP
circuit, we will also need to split the rotation angles that implement each of these polynomials.
The final circuit below accepts a separate argument for odd/even and real/imaginary angles:
``odd_real``, ``odd_imag``, ``even_real``, and ``even_imag``.

We also define an argument for an input observable, ``obs``, and an argument defining whether to
measure the reflection of the observable, ``measure_reflection``. 

With these building blocks in place, we can now define the overarching QNode
that will apply the QSP circuit to the reference state $|\psi_0\rangle$
and return measurements of the elements of
the one-particle reduced density matrix:

We can now use this circuit to build one-particle and two- particle reduced density matrices.
We can obtain the Jordan-Wigner mapping of the fermionic operators via PennyLane using the
:func:`~pennylane.fermi.from_string` and :func:`~pennylane.jordan_wigner` functions as follows:

For this demo, we used a Krylov subspace dimension of $D=15$ and pre-computed QSP angles
that implement the corresponding sum of Chebyshev polynomials $\sum_{k=0}^{D-1}c_k^0 T_k(\hat{H})$.
For a given polynomial it is possible to obtain the QSP angles using :func:`~pennylane.poly_to_angles`.

The angles below will produce the QKSD ground-state $|\Psi_0\rangle$ via QSP. Since QSP
can only produce fixed-parity real Chebyshev polynomials [^qspref] and our QKSD ground-state has
mixed-parity complex polynomials, we split them and apply separately.

We then measure the QSP circuit using these angles and post-process according to
the equations above:

## Analyzing with Qualtran

We can analyze the resources and flow of this program by using the Qualtran call graph.
We first convert the PennyLane circuit to a Qualtran bloq using :func:`~pennylane.to_bloq` and
then use the call graph to count the required gates:

We can then use Qualtran tools to analyze and process the gate counts of the circuit. Below,
we use the ``call_graph`` to obtain a breakdown of the gates used, applying the
``generalize_rotation_angle`` generalizer to neatly group all rotations for clearer viewing:

As explained in [^Oumarou],
increasing $D$ improves the accuracy of the Krylov minimal energy
compared to the true ground state energy. This extra accuracy is paid for by requiring additional gates.
Let's see how the number of gates increases with increasing Krylov subspace dimension. We can
increase the Krylov subspace dimension by increasing the number of terms in our Chebyshev polynomial,
captured in this demo via the angles variables. Let's try $D=20$
by setting the number of terms in these angles to 20. As the resource estimation is independent of
the exact angle values, we are able to set them randomly instead of recomputing them formally:

We then repeat the gate counts and see they have increased:

We can plot how the number of gates increases with the Krylov dimension to see if it is linear
as described in reference [^Oumarou]. Below we plot how the ``Toffoli``, ``CNOT``, and ``X`` 
gate count increase with the Krylov dimension:

As expected, the gate counts increase linearly with the Krylov subspace dimension.

We can also show the call graph of the circuit, a diagrammatic representation of how each operation
in the circuit calls other operations. This can be useful to understand how a circuit works or 
which sections are resource-intensive.

The first layer of this circuit, before decomposing the operations, contains many
``RZ`` gates controlled on two qubits with different angles. As we saw above, we can group similar
operations together and simplify the view. To this end, we first write a custom Qualtran generalizer
that will combine controlled-``RZ`` gates:

We can then use this generalizer to draw our call graph using Qualtran's ``show_call_graph``


    graph, sigma = bloq.call_graph(generalizer=generalize_ccrz)
    show_call_graph(qpe_bloq, max_depth=1)

![](../_static/demonstration_assets/qksd_qsp_qualtran/generalize_ccrz_call_graph.svg)

## References


    Guang Hao Low, Isaac L. Chuang
    "Hamiltonian Simulation by Qubitization",
    `arXiv:1610.06546 <https://arxiv.org/abs/1610.06546v3>`__, 2019.


    Oumarou Oumarou, Pauline J. Ollitrault, Cristian L. Cortes, Maximilian Scheurer, Robert M. Parrish, Christian Gogolin
    "Molecular Properties from Quantum Krylov Subspace Diagonalization"
    `arXiv:2501.05286 <https://arxiv.org/abs/2501.05286>`__, 2025.


    Nobuyuki Yoshioka, Mirko Amico, William Kirby, Petar Jurcevic, Arkopal Dutt, Bryce Fuller, Shelly Garion,
    Holger Haas, Ikko Hamamura, Alexander Ivrii, Ritajit Majumdar, Zlatko Minev, Mario Motta, Bibek Pokharel,
    Pedro Rivero, Kunal Sharma, Christopher J. Wood, Ali Javadi-Abhari, and Antonio Mezzacapo
    "Diagonalization of large many-body Hamiltonians on a quantum processor",
    `arXiv:2407.14431 <https://arxiv.org/abs/2407.14431>`__, 2024.
```
