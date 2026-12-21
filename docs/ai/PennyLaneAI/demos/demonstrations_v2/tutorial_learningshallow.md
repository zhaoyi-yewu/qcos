<!-- 由 demo2md.py 从 tutorial_learningshallow/demo.py 转换 -->

We now want to locally invert it. That is, we want to apply a second unitary
$V_0$ such that $\\text{tr}\_{\\neq 0} \\left[V_0 U (|0 \\rangle \\langle 0|)^{\\otimes n} U^\\dagger V^\\dagger_0\\right] = |0 \\rangle \\langle 0|\_0,$
where we trace out all but wire `0`.
For that, we just follow the light-cone of the qubit that we want to invert
and perform the inverse operations in reverse order in $V_0.$

After performing $U^\\text{test}$ and the inversion of qubit
$0$, $V_0,$ we find the reduced state $|0 \\rangle \\langle 0|$ on the correct qubit.

Local inversions are not unique and finding one is easier than finding global inversions.
But constructing a global inversion from all possible local inversions is highly non-trivial
(as it constitutes a variant of the `quantum marginal problem <https://arxiv.org/abs/1404.1085>`\_).
However, the circuit sewing technique introduced in [^Huang] lets us circumvent that problem and construct
a global inversion from just a single local inversion per qubit.

To do that, we construct the other local inversions in the same way as before by just following
back the light-cones of the respective qubits. In general these would have to be learned, more on that later. Here we just
reverse-engineer them from knowing $U^\\text{test}.$

## Circuit Sewing

So how does knowing local inversions ${V_0, V_1, V_2, V_3}$ help us with solving the original goal of finding a global inversion $U V = \\mathbb{1}?$
The authors introduce a clever trick that they coin `circuit sewing`. It works by swapping out the decoupled qubit with an ancilla register and restoring ("repairing") the unitary on the remaining wires.
Let us walk through this process step by step.

We already saw how to decouple qubit $0$ in `local_inversion()` above. We continue by swapping out
the decoupled wire with an ancilla qubit and "repairing" the circuit by applying $V^\\dagger_0.$
(This is called "repairing" because $V_1$ can now decouple qubit 1, which would not be possible in general without that step.)
We label all ancilla wires by `[n + 0, n + 1, .. 2n-1]` to have an easy 1-to-1 correspondence and we see that qubit `1` is successfully decoupled.
For completeness, we also check that the swapped out qubit (now moved to wire `n + 0`) is decoupled still.

We can continue this process for all qubits. Let us be tedious and do all steps one by one.

We continue to show that the swapped out wires remain decoupled, as well as the qubit we are currently decoupling.

After one final swap and repair, we arrive at a state where all original qubits are decoupled. We just need to move them back to their original position
with a global SWAP.
But not just that, we also now know that, globally, the original $U^\\text{test}$ is inverted.

Everything after `U_test()` in `V_dagger_test` constitutes $(V^\\text{sew})^\\dagger.$

It is such that the action of $U^\\text{test}$ on $|0 \\rangle^{\\otimes n}$ is reverted when tracing out the ancilla qubits.
From the paper we know that, in fact, the action of the sewn $V^\\text{sew}$ overall is

$U$ acts on the first `n` qubits, whereas $U^\\dagger$ acts on the `n` ancilla qubits.

Putting on blindfolds and assuming we don't know the circuit structure of $U^\\text{target},$ we set up a variational Ansatz for the local inversions $V_i$ with the following structure.

Next, we are going to run optimizations for each $V_i$ to find a local inversion.
For that we need some boilerplate code, see our [demo](demos/tutorial_How_to_optimize_QML_model_using_JAX_and_Optax)
on optimizing quantum circuits in jax.

As a cost function, we perform state tomography after applying $U^\\text{target}$ and our Ansatz $V_i.$
Our aim is to bring the state on qubit `i` back to the north pole of the Bloch sphere, and we specify our cost function accordingly.

We can now run the optimization. We see that in that case it suffices to use the random initial values from above for each optimization.

For consistency, we check the resulting coordinates of qubit `i` on the Bloch sphere.

We see that they are all approximately inverting the circuit as the resulting state is close to $|0\\rangle$ (associated with coordinates $(x, y, z) = (0, 0, 1)$).
With these local inversions, we can sew together again a unitary that globally inverts the circuit.

The final test confirms that $V^\\text{sew}$ approximately inverts $U^\\text{target}$ on the system wires.

## Conclusion

We saw how one can construct a global inversion from sewing together local inversions. This is a powerful new technique
that may find applications in different domains of quantum computing.
The technique cleverly circumvents the
quantum marginal problem of constructing a global inversion from local ones compatible with each other.

The authors use this technique to prove that constant depth quantum circuits are learnable (i.e. can be reconstructed) in a variety of different scenarios.

```
For this, the circuit sewing works in the exact same way. The main difference is that the local inversions are now full inversions in the sense of
$\text{tr}_{\neq 0}\left[V_i U\right] = \mathbb{1}_i$ (whereas before we just had $V_i U |0 \rangle^{\otimes n} = |0 \rangle^{\otimes n},$ which is a simpler case).
The authors show that a sufficient condition for full inversion is achieved by minimizing


In the paper, the authors suggest to brute-force search the whole space of possible $V_i$ and post-select those for which the distance to $P_i$ is small.
The terms are evaluated by randomly sampling input (product) states $|\phi_j\rangle$ and computing expectation values of $\langle \phi_j | V^\dagger_i U^\dagger P_i U V_i |\phi_j\rangle.$
In particular, samples for all possible candidates of $V_i$ are generated.
Another possibility is to perform state tomography of the single qubit states and compare that with the input state.
Either way, the circuit sewing after obtaining the learned local inversions is the same as described above.
```
