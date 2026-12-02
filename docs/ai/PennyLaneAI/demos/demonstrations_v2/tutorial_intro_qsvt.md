<!-- 由 demo2md.py 从 tutorial_intro_qsvt/demo.py 转换 -->

It works! 🎉 💃

Quantum signal processing is a result about multiplication of 2x2 matrices, yet it is the core principle
underlying the QSVT algorithm. If you've made it this far, you're in great shape for the rest to come 🥇

## Transforming matrices encoded in matrices

Time to ask another key question: what if instead of encoding a scalar, we encode an entire matrix $A?$ 🧠
This is trickier since we need to ensure that the larger operator remains unitary. A way to achieve this
is to use a similar construction as in the scalar case:

This operator is a valid unitary regardless of the form of $A;$ it doesn't even have to be a square matrix. We just
need to ensure that $A$ is properly normalized such that its largest singular value is bounded by 1.

Any such method of encoding a matrix inside a larger unitary is known as a **block encoding**. In our construction,
the matrix $A$ is encoded in the top-left block, hence the name. PennyLane supports
the :class:`~pennylane.BlockEncode` operation that follows the construction above. This operation serves to block-encode
both scalars and matrices. Let's test
it out with an example encoding first a square matrix:

square matrix

And also a rectangular matrix

Notice that we haven't really made a reference to quantum computing; everything is just linear algebra.
Told you so! 😈

Quantum kicks in when we construct circuits that implement
a block-encoding unitary. Arguably the hardest thing about QSVT is
implementing block encodings. We don't cover such
methods in detail here, but for reference, a popular approach is to express $A$ as a linear combination of unitaries
and define associated $\\text{PREPARE}$ and $\\text{SELECT}$ operators.
Then the operator

is a block-encoding of $A$ up to a constant factor.

Time for a third key question: Can we use the same strategy as in QSP to
polynomially transform a block-encoded matrix? Because that would be fantastic 😎

For this to be possible, we need to generalize the signal-processing operator
$S(\\phi)$ to higher dimensions. This can be done by using a diagonal unitary where we apply the phase
$e^{i\\phi}$ to the subspace determined by the block,
and the phase $e^{-i \\phi}$ everywhere else. For example, revisiting the square matrix $A$ in
the code above, where $A$ is encoded in a two-dimensional subspace, the corresponding operator is

These are known as **projector-controlled phase gates**, for which we use the symbol $\\Pi(\\phi).$

When $A$ is not square,
we have to be careful and define two operators: one acting on the row subspace and another on the
column subspace. Projector-controlled phase gates are implemented in PennyLane using the
:class:`~pennylane.PCPhase` operation. Here's a simple example:

As you may have guessed, this generalization of QSP does the trick. By cleverly alternating a block-encoding unitary
and the appropriate projector-controlled phase gates, we can polynomially transform the encoded matrix.
The result is the QSVT algorithm.

Mathematically, when the polynomial degree $d$ is even (number of angles is $d + 1$), the QSVT algorithm
states that

The tilde is used in the projector-controlled phase gates to distinguish whether they act on the column or row
subspaces. The polynomial transformation of $A$ is defined in terms of its singular value decomposition

where we use braket notation to denote the left and right singular vectors.
For technical reasons, the sequence looks slightly different when the polynomial degree is odd:

As with QSP, it is possible to use the QSVT sequence to apply any real polynomial transformation up to degree
$d$ when using $d+1$ angles. In fact, as long as we're careful with conventions,
we can use the same angles regardless of the dimensions of $A.$

The QSVT construction is a beautiful result. By using a number of operations that grows linearly with the
degree of the target polynomial, we can transform the singular values of arbitrary block-encoded matrices
without ever having to actually perform singular value decompositions! If the block encoding circuits can be
implemented in polynomial time in the number of qubits, the resulting
quantum algorithm will also run in polynomial time. This is very powerful.

In PennyLane, implementing a quantum circuit for the QSVT transformation is as simple as using :func:`~.pennylane.qsvt`.
Under the hood, it uses :class:`~pennylane.BlockEncode` and :class:`~pennylane.PCPhase` operations to implement QSVT as described
in the equations above. Now let's revisit
our previous example and transform a matrix according to the same Legendre polynomial. We'll use a diagonal matrix
with eigenvalues evenly distributed between -1 and 1, allowing us to easily check the transformation.

Now, let's see how each eigenvalue of $A$ is transformed by QSVT. We will plot the original eigenvalues
and the corresponding eigenvalues of the top-left block of the QSVT matrix.

The :func:`~pennylane.qsvt` operation is tailored for use in simulators and employs standard forms for block encodings
and projector-controlled phase shifts. Advanced users can define their own version of these operators
with explicit quantum circuits, and construct the resulting QSVT algorithm using the :class:`~pennylane.QSVT` template.

## Final thoughts

The original paper introducing the QSVT algorithm [^qsvt] described a series of potential applications,
notably Hamiltonian simulation and solving linear systems of equations. QSVT has also been used as
a unifying framework for different quantum algorithms [^unification].
One of my favourite uses of QSVT is to transform a molecular Hamiltonian by a polynomial approximation of a step function [^lintong].
This sets large eigenvalues to zero, effectively performing a projection onto a low-energy subspace.

The PennyLane team is motivated to create tools that can empower researchers
worldwide to develop the innovations that will define the present and future of quantum computing.
We have designed QSVT support to help you master the concepts and perform rapid prototyping of new ideas.
We look forward to seeing the innovations that will result from your journey.

## References

```
András Gilyén, Yuan Su, Guang Hao Low, Nathan Wiebe,
"Quantum singular value transformation and beyond: exponential improvements for quantum matrix arithmetics",
`Proceedings of the 51st Annual ACM SIGACT Symposium on the Theory of Computing <https://dl.acm.org/doi/abs/10.1145/3313276.3316366>`__, 2019
```

Lin, Lin, and Yu Tong, "Near-optimal ground state preparation",
`Quantum 4, 372 <https://quantum-journal.org/papers/q-2020-12-14-372/>`\_\_, 2020

John M. Martyn, Zane M. Rossi, Andrew K. Tan, and Isaac L. Chuang,
"Grand Unification of Quantum Algorithms",
`PRX Quantum 2, 040203 <https://journals.aps.org/prxquantum/abstract/10.1103/PRXQuantum.2.040203>`\_\_, 2021
