<!-- 由 demo2md.py 从 tutorial_grovers_algorithm/demo.py 转换 -->

## Preparing the Initial State

To perform the search, we are going to create an n-dimensional system, which has $N = 2^n$
computational basis states, represented via $N$ binary numbers. More specifically,
bit strings with length $n,$ labelled as $x_0,x_2,\\cdots, x\_{N-1}.$
We initialize the system in the uniform superposition over all states, i.e.,
the amplitudes associated with each of the $N$ basis states are equal:

This can be achieved by applying a Hadamard gate to all the wires. We can inspect the circuit using
:class:`~.pennylane.Snapshot` to see how the states change on each step. Let us check the probability of finding
a state in the computational basis for a 2-qubit circuit, writing the following functions and
QNodes:

Let's use a bar plot to better visualize the initial state amplitudes:

As expected, they are equally distributed.

## The Oracle and Grover's diffusion operator

Let's assume for now that only one index satisfies $f(x) = 1$. We are going to call this index $\\omega.$
To access $f(x)$ with an Oracle, we can formulate a unitary operator such that

$$
\\begin{cases}
U\_{\\omega }|x\\rangle =-|x\\rangle &{\\text{for }}x=\\omega {\\text{, that is, }}f(x)=1,\\U\_{\\omega }|x\\rangle =|x\\rangle &{\\text{for }}x\\neq \\omega {\\text{, that is, }}f(x)=0,
\\end{cases}
$$

where and $U\_\\omega$ acts by flipping the phase of the solution state while keeping the remaining states untouched. In other
words, the unitary $U\_\\omega$ can be seen as a reflection around the set of orthogonal states
to $\\vert \\omega \\rangle,$ written as

This can be easily implemented with :class:`~.pennylane.FlipSign`, which takes a binary array and flips the sign
of the corresponding state.

Let us take a look at an example. If we pass the array `[0,0]`, the sign of the state
$\\vert 00 \\rangle = \\begin{bmatrix} 1 \\0 \\0 \\0 \\end{bmatrix}$ will flip:

We can see that the amplitude of the state $\\vert 01\\rangle$ flipped. Now, let us prepare
the Oracle and inspect its action in the circuit.

We can see that the amplitude corresponding to the state $\\vert \\omega \\rangle$ changed.
However, we need an additional step to find the solution, since the probability of measuring any of
the states remains equally distributed. This can be solved by applying the *Grover diffusion*
operator, defined as

$$
U_D = 2| s \\rangle\\langle s| - \\mathbb{I}.
$$

The unitary $U_D$ also acts as a rotation, but this time through the uniform superposition $\\vert s \\rangle.$
Finally, the combination of $U\_{\\omega}$ with $U_D$ rotates the state
$\\vert s \\rangle$ by an angle of
$\\theta =2 \\arcsin{\\tfrac {1}{\\sqrt {N}}}.$ For more geometric insights
about the oracle and the diffusion operator, please refer to this `PennyLane Codebook section </codebook/04-basic-quantum-algorithms/02-the-magic-8-ball/>`\_\_.

![](../_static/demonstration_assets/grovers_algorithm/rotation.gif)

In a 2-qubit circuit, the diffusion operator has a specific shape:

![](../_static/demonstration_assets/grovers_algorithm/diffusion_2_qubits.svg)

Now, we have all the building blocks to implement a single-item search in a 2-qubit circuit. We can
verify in the circuit below that applying the *Grover iterator* $U_D U\_\\omega$ once is enough
to solve the problem.

## Searching for more items in a bigger list

Now, let us consider the generalized problem with large $N,$ accepting $M$ solutions, with
$1 \\leq M \\leq N.$ In this case, the optimal number of Grover iterations to find the solution
is given by $r \\approx \\left \\lceil \\frac{\\pi}{4} \\sqrt{\\frac{N}{M}} \\right \\rceil$\\ [^NandC2000].

For more qubits, we can use the same function for the Oracle to mark the desired states, and the
diffusion operator takes a more general form:

![](../_static/demonstration_assets/grovers_algorithm/diffusion_n_qubits.svg)

which is easily implemented using :class:`~.pennylane.GroverOperator`.

Finally, we have all the tools to build the circuit for Grover's algorithm, as we can see in the
code below. For simplicity, we are going to search for the states
$\\vert 0\\rangle ^{\\otimes n}$ and $\\vert 1\\rangle ^{\\otimes n},$ where
$n = \\log_2 N$ is the number of qubits.

Let us use a bar plot to visualize the probability to find the correct bitstring.

## Conclusion

In conclusion, we have learned the basic steps of Grover's algorithm and how to implement it to search
$M$ items in a list of size $N$ with high probability.

Grover's algorithm in principle can be used to speed up more sophisticated computation, for
instance, when used as a subroutine for problems that require extensive search
and is the basis of a whole family of algorithms, such as the amplitude
amplification technique.

If you would like to learn more about Grover's algorithm, check out `this video <https://www.youtube.com/watch?v=EfUfwVnicP8>`\_\_!
