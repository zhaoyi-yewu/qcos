<!-- 由 demo2md.py 从 tutorial_block_encoding/demo.py 转换 -->

Block encoding with matrix access oracles

Prominent quantum algorithms such as quantum phase estimation and quantum singular value
transformation sometimes need to use **non-unitary** matrices inside quantum circuits. This is problematic
because quantum computers can only perform unitary evolutions 🔥. Block encoding is a technique
that solves this problem by embedding a non-unitary operator as a sub-block of a larger unitary
matrix 🧯.

In previous demos we have discussed methods for `simulator-friendly <https://pennylane.ai/demos/tutorial_intro_qsvt#transforming-matrices-encoded-in-matrices>`\_
encodings and block encodings using [linear combination of unitaries](demos/tutorial_lcu_blockencoding)
(LCU) decompositions. In this tutorial we explore another general block encoding framework that can be
very efficient for sparse and structured matrices: block encoding with matrix access oracles.

![](../_static/demonstration_assets/block_encoding/thumbnail_Block_Encodings_Matrix_Oracle.png)

A general circuit for block encoding an arbitrary matrix $A \\in \\mathbb{C}^{N \\times N}$ with
$N = 2^{n}$ can be constructed as shown in the figure below, if we have access to the oracles
$U_A$ and $U_B:$

![](../_static/demonstration_assets/block_encoding/general_circuit.png)

Where the $H^{\\otimes n}$ operation is a Hadamard transformation on $n$ qubits. The
$U_A$ operation is an oracle which encodes the matrix element $A\_{i,j}$ into the the
amplitude of the ancilla qubit. The $U_B$ oracle ensures that we iterate over every
combination of $(i,j).$

Finding an optimal quantum gate decomposition that implements $U_A$ and $U_B$ is not
always possible. We now explore two different approaches for constructing these oracles that can be
very efficient for matrices with specific structure or sparsity.

## Block encoding structured matrices

In order to better understand the oracle access framework, let us first define $U_A$ and $U_B$
for the exact block-encoding of $A.$ The $U_A$ oracle is responsible for encoding the
matrix entries of $A$ into the amplitude of an auxiliary qubit $|0\\rangle\_{\\text{anc}}:$

```
U_A |0\rangle_{\text{anc}} |i\rangle |j\rangle = |A_{i,j}\rangle_{\text{anc}} |i\rangle |j\rangle,
```

where

```
|A_{i,j}\rangle_{\text{anc}} \equiv A_{i,j}|0\rangle_{\text{anc}} + \sqrt{1 - |A_{i,j}|^2}|1\rangle_{\text{anc}}.
```

The $U_B$ oracle is responsible for ensuring proper indexing of each entry in $A$
and for this algorithm, it simplifies to be the :class:`~.pennylane.SWAP` gate:

The naive approach is to construct $U_A$ using a sequence of multi-controlled $Ry(\\alpha)$
rotation gates with rotation angles computed as $\\alpha = \\text{arccos}(A\_{i,j}).$ It turns out
that this requires $O(N^{4})$ gates and is very inefficient. A more efficient approach is the
Fast Approximate BLock Encodings (FABLE) technique [^fable], which
uses the oracle access framework and some clever approximations 🧠. The level of approximation in FABLE
can be adjusted to simplify the resulting circuit. For matrices with specific structures, FABLE provides an
efficient circuit *without* reducing accuracy.

The FABLE circuit is constructed from a set of single $Ry$ rotation and C-NOT gates. We can remove
the need for multi-controlled rotations using a special transformation of the angles (see [^fable] for details).
The rotation angles, $(\\theta_1, ..., \\theta_n),$ are obtained from a transformation of the elements
of the block-encoded matrix.

The angles $\\alpha$ are obtained from the matrix elements of the matrix $A$ as
$\\alpha_1 = \\text{arccos}(A\_{00}), ...,$ and $M$ is the transformation matrix that can
be obtained with the :func:`~.pennylane.templates.state_preparations.mottonen.compute_theta`
function of PennyLane.

The :class:`~.pennylane.FABLE` circuit is implemented in PennyLane and
can be easily used to block encode matrices of any given shape. Here, we manually construct the
circuit for a structured $4 \\times 4$ matrix.

We also compute the rotation angles.

The next step is to identify and prepare the qubit registers used in the oracle access framework.
There are three registers :code:`"ancilla"`, :code:`"wires_i"`, :code:`"wires_j"`. The
:code:`"ancilla"` register will always contain a single qubit, this is the auxiliary qubit where we
apply the rotation gates mentioned above. The :code:`"wires_i"` and :code:`"wires_j"` registers are
the same size for this algorithm and need to be able to encode $A$ itself, so they will both
have $2$ qubits for our matrix.

Finally, we obtain the control wires for the C-NOT gates and a wire map that we later use to
translate the control wires into the wire registers we prepared.

We now construct the $U_A$ and $U_B$ oracles as well as the operator representing the
tensor product of Hadamard gates.

We construct the circuit using these oracles and draw it.

Finally, we compute the matrix representation of the circuit and print its top-left block to
compare it with the original matrix.

You can easily confirm that the circuit block encodes the original matrix defined above. Note that
the dimension of $A$ should be $2^n$ where $n$ is an integer. For matrices with
an arbitrary size, we can add zeros to reach the correct dimension. The padding will be
automatically applied in :class:`~.pennylane.FABLE` implemented in
PennyLane.

The interesting point about the FABLE method is that we can eliminate those rotation gates that
have an angle smaller than a defined threshold. This leaves a sequence of C-NOT gates that in
most cases cancel each other out. You can confirm that two C-NOT gates applied to the same wires
cancel each other. Let's now remove all the rotation gates that have an angle smaller than
$0.01$ and draw the circuit.

Compressing the circuit by removing some of the rotations is an approximation. We can now remove
the C-NOT gates that cancel each other out and see how good this approximation is in the case
of our example. We will make a small modification to $U_A$ so that it removes those
C-NOT gates that cancel each other out.

You can see that the compressed circuit is equivalent to the original circuit. This happens
because our original matrix is highly structured and many of the rotation angles are zero.
However, this is not always true for an arbitrary matrix. Can you construct another matrix that
allows a significant compression of the block encoding circuit without affecting the accuracy?

## Block encoding sparse matrices

The quantum circuit for the oracle $U_A,$ presented above, accesses every entry of
$A$ and thus requires $~ O(N^2)$ gates to implement the oracle [^fable]. In the
special cases where $A$ is structured and sparse, we can generate a more efficient quantum
circuit representation for $U_A$ and $U_B$ [^sparse] by only keeping track of the
non-zero entries of the matrix.

Let $b(i,j)$ be a function such that it takes a column index $j$ and returns the
row index for the $i^{th}$ non-zero entry in that column of $A.$ Note, in this
formulation, the $|i\\rangle$ qubit register now refers to the number of non-zero entries
in $A.$ For sparse matrices, this can be much smaller than $N,$ thus saving us many
qubits. We use this to define $U_A$ and $U_B.$

Like in the structured approach, the $U_A$ oracle is responsible for encoding the matrix
entries of $A$ into the amplitude of the ancilla qubit. However, we now use $b(i,j)$
to access the row index of the non-zero entries:

```
U_A |0\rangle_{\text{anc}} |i\rangle |j\rangle = |A_{b(i,j),j}\rangle_{\text{anc}} |i\rangle |j\rangle,
```

In this case the $U_B$ oracle is responsible for implementing the $b(i,j)$ function
and taking us from the column index to the row index in the qubit register:

Let's work through an example. Consider the sparse matrix given by:

where $\\alpha,$ $\\beta$ and $\\gamma$ are real numbers. The following code block
prepares the matrix representation of $A$ for an $8 \\times 8$ sparse matrix.

Once again we identify and prepare the qubit registers used in the oracle access framework.

The :code:`"ancilla"` register will still contain a single qubit, the target for the
controlled rotation gates. The :code:`"wires_i"` register needs to be large enough to binary
encode the maximum number of non-zero entries in any column or row. Given the structure of
$A$ defined above, we have at most 3 non-zero entries, thus this register will have 2
qubits. Finally, the :code:`"wires_j"` register will be used to encode $A$ itself, so it
will have 3 qubits. We prepare the wires below:

The $U_A$ oracle for this matrix is constructed from controlled rotation gates, similar to
the FABLE circuit.

The $U_B$ oracle is defined in terms of the so-called `Left` and `Right` shift operators.
They correspond to the modular arithmetic operations $+1$ or $-1$ respectively [^sparse].

We now construct our circuit to block encode the sparse matrix and draw it.

Finally, we compute the matrix representation of the circuit and print its top-left block to
compare it with the original matrix.

You can confirm that the circuit block encodes the original sparse matrix defined above.
Note that if we wanted to increase the dimension of $A$ (for example $16 \\times 16$),
then we need only to add more wires to the `j` register in the device and in :code:`UB`.

## Conclusion

Block encoding is a powerful technique in quantum computing that allows us to implement a
non-unitary operation in a quantum circuit by embedding the operation in a larger unitary gate.
In this tutorial, we reviewed two important block encoding methods with code examples using
PennyLane. This allows you to use PennyLane to explore and benchmark several block encoding
approaches for a desired problem. The efficiency of the block encoding methods typically depends
on the sparsity and structure of the original matrix. We hope that you can use these tips and
tricks to find a more efficient block encoding for your matrix!

## References

```
Daan Camps, Roel Van Beeumen,
"FABLE: fast approximate quantum circuits for block-encodings",
`arXiv:2205.00081 <https://arxiv.org/abs/2205.00081>`__, 2022


Daan Camps, Lin Lin, Roel Van Beeumen, Chao Yang,
"Explicit quantum circuits for block encodings of certain sparse matrices",
`arXiv:2203.10236 <https://arxiv.org/abs/2203.10236>`__, 2022
```
