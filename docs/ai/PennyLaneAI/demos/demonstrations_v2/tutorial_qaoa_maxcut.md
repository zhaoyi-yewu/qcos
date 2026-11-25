<!-- 由 demo2md.py 从 tutorial_qaoa_maxcut/demo.py 转换 -->

Operators

```
We specify the number of qubits (vertices) with ``n_wires`` and
compose the unitary operators using the definitions
above. $U_B$ operators act on individual wires, while $U_C$
operators act on wires whose corresponding vertices are joined by an edge in
the graph. We also define the graph using
the list ``graph``, which contains the tuples of vertices defining
each edge in the graph.

We will need a way to convert a bitstring, representing a sample of multiple qubits
in the computational basis, to integer or base-10 form.

Circuit
~~~~~~~
Next, we create a quantum device with 4 qubits.

We also require a quantum node which will apply the operators according to the angle parameters,
and return the expectation value of $\sum_{\text{edge} (j,k)}\sigma_z^{j}\sigma_z^k$
for the cost Hamiltonian $C.$
We set up this node to take the parameters ``gammas`` and ``betas`` as inputs, which determine
the number of layers (repeated applications of $U_BU_C$) of the circuit via their length.
We also give the node a keyword argument ``return_samples``. If set to ``False`` (default), the
expectation value of the cost Hamiltonian is returned.
Once optimized, the same quantum node can be used for sampling an approximately optimal bitstring
by setting ``return_samples=True``.

Optimization
```

Finally, we optimize the objective over the
angle parameters $\\boldsymbol{\\gamma}$ (`params[0]`) and $\\boldsymbol{\\beta}$
(`params[1]`) and then sample the optimized
circuit multiple times to yield a distribution of bitstrings. The optimal partitions
($z=0101$ or $z=1010$) should be the most frequently sampled bitstrings.
We perform a maximization of $C$ by minimizing $-C,$ following the convention
that optimizations are cast as minimizations in PennyLane.

For `n_layers=1`, we find an objective function value of around $C=3.$
In the case where we set `n_layers=2`, we recover the optimal
objective function $C=4.$

## Plotting the results

We can plot the distribution of measurements obtained from the optimized circuits. As
expected for this graph, the partitions 0101 and 1010 are measured with the highest frequencies,
and in the case where we set `n_layers=2` we obtain one of the optimal partitions with
100% certainty.

## Resource Estimation

In this section we use the :mod:`estimator <pennylane.estimator>` module to estimate the resources for QAOA.
We begin by defining the unitary operators $U_B$ and $U_C$. For the purpose of
resource estimation, we don't need to know the concrete value of the input parameters
($\\beta$, $\\gamma$); instead we need to specify the `precision`, which informs how
accurately the single qubit rotation operators would get further compiled to hardware native gates.

The :class:`~.pennylane.estimator.ops.op_math.symbolic.Prod` class represents a product of
operators, we can leverage it to account for the number of times the gate is applied.
We can now estimate the resources required for a single execution (shot) of the QAOA circuit.

Set base parameters:

Awesome! We were able to estimate the cost for a single circuit execution. Now we need to take
sampling into account. Recall that we sample each circuit 20 times per optimization loop. We
also repeated the optimization loop 30 times to ensure we converged on the optimal parameters.
This means we sampled the circuit 600 times! We can easily scale up our resource estimates
with one line of code.

Constructing the circuit this way makes it tailored for resource estimation, allowing us to scale
up our workflows without worrying about the exponential performance bottlenecks that are common
with circuit simulation. Here we push the capabilities for a large scale example:

Set base parameters:

PennyLane's resource estimation functionality makes it easy to cost out large scale workflows
with *hundreds* of qubits and *trillions* of gates!
