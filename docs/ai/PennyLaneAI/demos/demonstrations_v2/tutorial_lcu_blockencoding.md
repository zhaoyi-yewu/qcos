<!-- 由 demo2md.py 从 tutorial_lcu_blockencoding/demo.py 转换 -->

PennyLane uses a smart Pauli decomposition based on vectorizing the matrix and exploiting properties of
the `Walsh-Hadamard transform <https://en.wikipedia.org/wiki/Hadamard_transform>`\_,
but the cost still scales as ~ $O(n 4^n)$ for $n$ qubits, so be careful.

It's good to remember that many types of Hamiltonians are already compactly expressed
in the Pauli basis, for example in various `Ising models <https://en.wikipedia.org/wiki/Ising_model>`\_
and molecular Hamiltonians using the `Jordan-Wigner transformation <https://en.wikipedia.org/wiki/Jordan%E2%80%93Wigner_transformation>`\_.
This is very useful since we get an LCU decomposition for free.

## Block Encodings

Going from an LCU to a quantum circuit that applies the associated operator is also straightforward
once you know the trick: to prepare, select, and unprepare.

Starting from the LCU decomposition $A = \\sum\_{k=0}^{N-1} \\alpha_k U_k$ with positive, real
coefficients, we define the prepare (PREP) operator:

where $\\lambda$ is a normalization constant defined as $\\lambda = \\sum_k |\\alpha_k|,$
and the select (SEL) operator:

They are aptly named: PREP prepares a state whose amplitudes
are determined by the coefficients of the LCU, and SEL selects which unitary is applied.

Some important details about the equations above:

- $SEL$ acts this way on any state $|\\psi\\rangle$
- We are using $|0\\rangle$ as shorthand to denote the all-zero state for multiple qubits.

The final trick is to combine PREP and SEL to make $A$ appear 🪄:

If you're up for it, it's illuminating to go through the math and show how $A$ comes out on the right
side of the equation.
(Tip: calculate the action of $\\text{PREP}^\\dagger$ on $\\langle 0|,$ not on the output
state after $\\text{SEL} \\cdot \\text{PREP}$).

Otherwise, the intuitive way to understand this equation is that we apply PREP, SEL, and then invert PREP. If
we measure $|0\\rangle$ in the auxiliary qubits, the input state $|\\psi\\rangle$ will be transformed by
$A$ (up to normalization). The figure below shows this as a circuit with four unitaries in SEL.

|

![](../_static/demonstration_assets/lcu_blockencoding/schematic.png)

|

The circuit

is a **block encoding** of $A,$ up to normalization. The reason for this name is that if we write $U$
as a matrix, the operator $A$ is encoded inside a block of $U$ as

This block is defined by the subspace of all states where the auxiliary qubits are in state
$|0\\rangle.$

PennyLane supports the direct implementation of `prepare <https://docs.pennylane.ai/en/stable/code/api/pennylane.StatePrep.html>`\_
and `select <https://docs.pennylane.ai/en/stable/code/api/pennylane.Select.html>`\_
operators. We'll go through them individually and use them to construct a block encoding circuit.
Prepare circuits can be constructed using the :class:`~.pennylane.StatePrep` operation, which takes
the normalized target state as input:

Similarly, select circuits can be implemented using :class:`~.pennylane.Select`, which takes the
target unitaries as input. We specify the control wires directly, but the system wires are inherited
from the unitaries. Since :func:`~.pennylane.pauli_decompose` uses a canonical wire ordering, we
first map the wires to those used for the system register in our circuit:

Based on the controlled operations, the circuit above will flip the measured qubit
if the input is $|1\\rangle$ and leave it unchanged if the
input is $|0\\rangle.$ The output expectation values correspond to these states:

We can now combine these to construct a full LCU circuit. Here we make use of the
:func:`~.pennylane.adjoint` function as a convenient way to invert the prepare circuit. We have
chosen an input matrix that is already normalized, so it can be seen appearing directly in the
top-left block of the unitary describing the full circuit --- the mark of a successful block
encoding.

## Application: Projectors

Suppose we wanted to project our quantum state $|\\psi\\rangle$ onto the state
$|\\phi\\rangle.$ We could accomplish this by applying the projector
$| \\phi \\rangle\\langle \\phi |$ to $|\\psi\\rangle.$ However, we cannot directly apply
projectors as gates in our quantum circuits because they are **not** unitary operations.
We can instead use a simple LCU decomposition which holds for any projector:

$$
| \\phi \\rangle\\langle \\phi | = \\frac{1}{2} \\cdot \\mathbb{I} + \\frac{1}{2} \\cdot (2 \\cdot | \\phi \\rangle\\langle \\phi | - \\mathbb{I})
$$

Both terms in the expression above are unitary (try proving it for yourself). We can now use this
LCU decomposition to block-encode the projector! As an example, let's block-encode the projector
$| 0 \\rangle\\langle 0 |$ that projects a state to the $|0\\rangle$ state:

Note that the second term in our LCU simplifies to a Pauli $Z$ operation. We can now
construct a full LCU circuit and verify that $| 0 \\rangle\\langle 0 |$ is block-encoded in
the top left block of the matrix.

## Final thoughts

LCUs and block encodings are often associated with advanced algorithms that require the full power
of fault-tolerant quantum computers. The truth is that they are basic constructions with
broad applicability that can be useful for all kinds of hardware and simulators. If you're working
on quantum algorithms and applications in any capacity, these are techniques that you should
master, and PennyLane is equipped with the tools to help you get there.
