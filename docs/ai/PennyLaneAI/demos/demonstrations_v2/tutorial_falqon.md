<!-- 由 demo2md.py 从 tutorial_falqon/demo.py 转换 -->

Feedback-Based Quantum Optimization (FALQON)

## 

While the
[Quantum Approximate Optimization Algorithm (QAOA)](demos/tutorial_qaoa_intro)
is one of the best-known processes for solving combinatorial optimization problems with quantum computers,
it has a major drawback: convergence isn't guaranteed, as the optimization procedure can become "stuck" in local minima.

![](../_static/demonstration_assets/falqon/global_min_graph.png)

This tutorial explores the **FALQON** algorithm introduced in `a recent paper by Magann et al. <https://arxiv.org/pdf/2103.08619.pdf>`\_\_
It is similar in spirit to QAOA, but uses iterative feedback steps rather than a global optimization
over parameters, avoiding the use of a classical optimizer.

In this demo, we will implement FALQON to solve the MaxClique problem in graph theory, perform benchmarking, and
combine FALQON with QAOA to create a powerful optimization procedure.

## Theory

To solve a combinatorial optimization problem with a quantum computer, a typical strategy is to encode
the solution to the problem as the ground state of a *cost Hamiltonian* $H_c.$ Then, we use some procedure to drive
an initial state into the ground state of $H_c.$
FALQON falls under this broad scheme.

Consider a quantum system governed by a Hamiltonian of the form $H = H_c + \\beta(t) H_d.$ These kinds of
Hamiltonians appear often in the theory of `quantum control <https://quantiki.org/wiki/quantum-control-theory>`\_\_, a
field of inquiry which studies how a quantum system can be driven from one state to another.
The choice of $\\beta(t)$ corresponds to a "driving strategy", which partially determines how the system evolves
with time.

Suppose our objective is to drive some quantum system
to the ground state of $H_c.$ It is a reasonable goal to
construct a quantum control process such that the energy expectation $\\langle H_c \\rangle_t$ decreases with time:

where the product rule and
`the Schrödinger equation <https://en.wikipedia.org/wiki/Schr%C3%B6dinger_equation#Time-dependent_equation>`\_\_ are used to derive the above formula.
If we pick $\\beta(t) = -\\langle i[H_d, H_c] \\rangle_t,$ so that

then $\\langle H_c \\rangle$ is guaranteed to strictly decrease, as desired!
Thus, if we evolve some initial state $|\\psi_0\\rangle$ under the time evolution operator $U$ corresponding to $H,$

where $\\mathcal{T}$ is the `time-ordering operator <https://en.wikipedia.org/wiki/Path-ordering#Time_ordering>`\_\_ and $\\Delta t$ is some small time step,
then the energy expectation will strictly decrease, for a large enough value of $T$. This is exactly the procedure used by FALQON to minimize $\\langle H_c \\rangle.$
In general, implementing a time evolution unitary in a quantum circuit is
difficult, so we use a
`Trotter-Suzuki decomposition <https://en.wikipedia.org/wiki/Time-evolving_block_decimation#The_Suzuki%E2%80%93Trotter_expansion>`\_\_
to perform approximate time evolution. We then have

where $n = T/\\Delta t$ and $\\beta_k = \\beta(k\\Delta t).$
For each layer of the time evolution, the value $\\beta_k$ is required. However,
$\\beta_k$ is dependent on the state of the system at some time. Recall that

We let $A(t) := i\\langle [H_d, H_c] \\rangle_t.$ Our strategy is to obtain the values
$\\beta_k$ recursively, by finding the value of $A(t)$ for the **previous time step**. We then set

This leads to the FALQON algorithm as a recursive process. On step $k,$ we perform the following three substeps:

1. Prepare the state $|\\psi_k\\rangle = U_d(\\beta_k) U_c \\cdots U_d(\\beta_1) U_c|\\psi_0\\rangle.$
1. Measure the expectation value $A_k = \\langle i[H_c, H_d]\\rangle\_{k \\Delta t}.$
1. Set $\\beta\_{k+1} = -A_k.$

We repeat for all $k$ from $1$ to $n,$ where $n$ is a hyperparameter.
At the final step we evaluate $\\langle H_c \\rangle,$
which gives us an approximation for the ground state of $H_c.$

![](../_static/demonstration_assets/falqon/falqon.png)

## Simulating FALQON with PennyLane

To begin, we import the necessary dependencies:

In this demonstration, we will be using FALQON to solve the
`maximum clique (MaxClique) problem <https://en.wikipedia.org/wiki/Clique_problem>`\_\_: finding the
largest complete subgraph of some graph $G.$ For example, the following graph's maximum
clique is coloured in red:

![](../_static/demonstration_assets/falqon/max_clique.png)

We attempt to find the maximum clique of the graph below:

We must first encode this combinatorial problem into a cost Hamiltonian $H_c.$ This ends up being

where each qubit is a node in the graph, and the states $|0\\rangle$ and $|1\\rangle$
represent whether the vertex has been marked as part of the clique, as is the case for `most standard QAOA encoding schemes <https://arxiv.org/abs/1709.03489>`\_\_.
Note that $\\bar{G}$ is the complement of $G:$ the graph formed by connecting all nodes that **do not** share
an edge in $G.$
The factor of $\\frac{3}{4}$ (rather than $3$) comes from a normalization applied
internally by :func:`~pennylane.qaoa.cost.edge_driver`, which is used by
:func:`~pennylane.qaoa.cost.max_clique` to build the edge penalty terms.

In addition to defining $H_c,$ we also require a driver Hamiltonian $H_d$ which does not commute
with $H_c.$ The driver Hamiltonian's role is similar to that of the mixer Hamiltonian in QAOA.
To keep things simple, we choose a sum over Pauli $X$ operations on each qubit:

These Hamiltonians come nicely bundled together in the PennyLane QAOA module:

One of the main ingredients in the FALQON algorithm is the operator $i [H_d, H_c].$ In
the case of MaxClique, we can write down the commutator $[H_d, H_c]$ explicitly:

There are two distinct commutators that we must calculate, $[X_k, Z_j]$ and $[X_k, Z_i Z_j].$
This is straightforward as we know exactly what the
`commutators of the Pauli matrices <https://en.wikipedia.org/wiki/Pauli_matrices#Commutation_relations>`\_\_ are.
We have:

where $\\delta\_{kj}$ is the `Kronecker delta <https://en.wikipedia.org/wiki/Kronecker_delta>`\_\_. Therefore it
follows from substitution into the above equation and multiplication by $i$ that:

This new operator has quite a few terms! Therefore, we write a short method which computes it for us, and returns
a :class:`~.pennylane.Hamiltonian` object. Note that this method works for any graph:

For general graphs, the commutator $i[H_d, H_c]$ can also be computed

```
    cost_h, driver_h = qaoa.max_clique(graph, constrained=False)
```

We then define a method which returns a FALQON ansatz corresponding to a particular cost Hamiltonian, driver
Hamiltonian, and $\\Delta t.$ This involves multiple repetitions of the "FALQON layer" defined above. The
initial state of our circuit is an even superposition:

Finally, we implement the recursive process, where FALQON is able to determine the values
of $\\beta_k,$ feeding back into itself as the number of layers increases. This is
straightforward using the methods defined above:

Note that we return both the list of $\\beta_k$ values, as well as the expectation value of the cost Hamiltonian
for each step.

We can now run FALQON for our MaxClique problem! It is important that we choose $\\Delta t$ small enough
such that the approximate time evolution is close enough to the real time evolution, otherwise the expectation
value of $H_c$ may not strictly decrease. For this demonstration, we set $\\Delta t = 0.03,$
$n = 40,$ and $\\beta_1 = 0.$ These are comparable to the hyperparameters chosen in the original paper.

We can then plot the expectation value of the cost Hamiltonian over the
iterations of the algorithm:

The expectation value decreases!

To get a better understanding of the performance of the FALQON algorithm,
we can create a graph showing the probability of measuring each possible bit string.
We define the following circuit, feeding in the optimal values of $\\beta_k:$

Running this circuit gives us the following probability distribution:

The bit string occurring with the highest probability is the state $|28\\rangle = |11100\\rangle.$
This corresponds to nodes $0$, $1$, and $2,$ which is precisely the maximum clique.
FALQON has solved the MaxClique problem 🤩.

## Benchmarking FALQON

After seeing how FALQON works, it is worth considering how well FALQON performs according to a set of benchmarking
criteria on a batch of graphs. We generate graphs randomly using the
`Erdos-Renyi model <https://en.wikipedia.org/wiki/Erd%C5%91s%E2%80%93R%C3%A9nyi_model>`__, where we start with
the complete graph on $n$ vertices and then keep each edge with probability $p.$ We then find the maximum
cliques on these graphs using the
`Bron-Kerbosch algorithm <https://en.wikipedia.org/wiki/Bron%E2%80%93Kerbosch_algorithm>`__. To benchmark FALQON,
the relative error in the estimated minimum energy

makes a good figure of merit.

Final results for $r_A$, along with $\\beta,$ are plotted below,
with the number of FALQON layers on the horizontal axis. We have averaged over $50$ random graphs per node
size, for sizes $n = 6, 7, 8, 9,$ with probability $p = 0.1$ of keeping an edge. Running FALQON for
$40$ steps, with $\\Delta t = 0.01,$ produces:

![](../_static/demonstration_assets/falqon/bench.png)

The relative error decreases with the number of layers (as we expect from the construction) and graph size (suggesting the errors grows
more slowly than the minimum energy).
The exception is $n = 9,$ where the step size has become too large
and the Trotter-Suzuki decomposition breaks down.
The rate of decrease also slows down. Even though the algorithm will converge to the ground state, it won't always get
there in a few time steps!

We can now use the PennyLane QAOA module to create a QAOA circuit corresponding to the MaxClique problem. For this
demonstration, we set the depth to $5:$

Now all we have to do is run FALQON for $5$ steps to get our initial QAOA parameters.
We set $\\Delta t = 0.02:$

Finally, we run our QAOA optimization procedure. We set the number of QAOA executions to $40:$

To conclude, we can check how well FALQON/QAOA solved the optimization problem. We
define a circuit which outputs the probabilities of measuring each bit string, and
create a bar graph:

The state $|112\\rangle = |1110000\\rangle$ occurs with highest probability.
This corresponds to nodes $0$, $1,$ and $2$ of the graph, which is
the maximum clique! We have successfully combined FALQON and QAOA to solve a combinatorial
optimization problem 🎉.

## References

Magann, A. B., Rudinger, K. M., Grace, M. D., & Sarovar, M. (2021). Feedback-based quantum optimization. arXiv preprint `arXiv:2103.08619 <https://arxiv.org/abs/2103.08619>`\_\_.
