<!-- 由 demo2md.py 从 tutorial_qgrnn/demo.py 转换 -->

This demonstration investigates quantum graph
recurrent neural networks (QGRNN), which are the quantum analogue of a
classical graph recurrent neural network, and a subclass of the more
general quantum graph
neural network ansatz. Both the QGNN and QGRNN were introduced in
`this paper (2019) <https://arxiv.org/abs/1909.12264>`\_\_.

A graph is defined as a set of *nodes* along with a set of
**edges**, which represent connections between nodes.
Information can be encoded into graphs by assigning numbers
to nodes and edges, which we call **weights**.
It is usually convenient to think of a graph visually:

In recent years, the concept of a
`graph neural network <https://arxiv.org/abs/1812.08434>`\_\_ (GNN) has been
receiving a lot of attention from the machine learning community.
A GNN seeks
to learn a representation (a mapping of data into a
low-dimensional vector space) of a given graph with feature vectors assigned
to nodes and edges. Each of the vectors in the learned
representation preserves not only the features, but also the overall
topology of the graph, i.e., which nodes are connected by edges. The
quantum graph neural network attempts to do something similar, but for
features that are quantum-mechanical; for instance, a
collection of quantum states.

This result implies that we can think about *quantum circuits* with
graph-theoretic properties. Recall that the time-evolution operator
with respect to some Hamiltonian $H$ is defined as:

Thus, we have a clean way of taking quadratic Hamiltonians and turning
them into unitaries (quantum circuits) that preserve the same correspondence to a graph.
In the case of the Ising Hamiltonian, we have:

```
U_{\text{Ising}} \ = \ e^{-it \hat{H}_{\text{Ising}} (\boldsymbol\theta)} \ = \ \exp \Big[ -it
\Big( \displaystyle\sum_{(i, j) \in E} \theta_{ij}^{(1)} Z_{i} Z_{j} \ + \
\displaystyle\sum_{i} \theta_{i}^{(2)} Z_{i} \ + \ \displaystyle\sum_{i} X_{i} \Big) \Big]
```

In general, this kind of unitary is very difficult to implement on a quantum computer.
However, we can approximate it using the `Trotter-Suzuki decomposition <https://en.wikipedia.org/wiki/Time-evolving_block_decimation#The_Suzuki-Trotter_expansion>`\_\_:

```
\exp \Big[ -it \Big( \displaystyle\sum_{(i, j) \in E} \theta_{ij}^{(1)} Z_{i} Z_{j} \ + \
\displaystyle\sum_{i} \theta_{i}^{(2)} Z_{i} \ + \ \displaystyle\sum_{i} X_{i} \Big) \Big]
\ \approx \ \displaystyle\prod_{k \ = \ 1}^{t / \Delta} \Bigg[ \displaystyle\prod_{j \ = \
1}^{Q} e^{-i \Delta \hat{H}_{\text{Ising}}^{j}(\boldsymbol\theta)} \Bigg]
```

where $\\hat{H}\_{\\text{Ising}}^{j}(\\boldsymbol\\theta)$ is the $j$-th term of the
Ising Hamiltonian and $\\Delta$ is some small number.

This circuit is a specific instance of the **Quantum Graph
Recurrent Neural Network**, which in general is defined as a variational ansatz of
the form

```
U_{H}(\boldsymbol\mu, \ \boldsymbol\gamma) \ = \ \displaystyle\prod_{i \ = \ 1}^{P} \Bigg[
\displaystyle\prod_{j \ = \ 1}^{Q} e^{-i \gamma_j H^{j}(\boldsymbol\mu)} \Bigg],
```

for some parametrized quadratic Hamiltonian, $H(\\boldsymbol\\mu).$

Since the QGRNN ansatz is equivalent to the
approximate time evolution of some quadratic Hamiltonian, we can use it
to learn the dynamics of a quantum system.

Continuing with the Ising model example, let's imagine we have some system
governed by $\\hat{H}\_{\\text{Ising}}(\\boldsymbol\\alpha)$ for an unknown set of
target parameters,
$\\boldsymbol\\alpha$ and an unknown interaction graph $G.$ Let's also
suppose we have access to copies of some
low-energy, non-ground state of the target Hamiltonian, $|\\psi_0\\rangle.$ In addition,
we have access to a collection of time-evolved states,
${ |\\psi(t_1)\\rangle, \\ |\\psi(t_2)\\rangle, \\ ..., \\ |\\psi(t_N)\\rangle },$ defined by:

We call the low-energy states and the collection of time-evolved states *quantum data*.
From here, we randomly pick a number of time-evolved states
from our collection. For any state that we choose, which is
evolved to some time $t_k,$ we compare it
to

```
U_{\hat{H}_{\text{Ising}}}(\boldsymbol\mu, \ \Delta) |\psi_0\rangle \ \approx \ e^{-i t_k
\hat{H}_{\text{Ising}}(\boldsymbol\mu)} |\psi_0\rangle.
```

This is done by feeding one of the copies of $|\\psi_0\\rangle$ into a quantum circuit
with the QGRNN ansatz, with some guessed set of parameters $\\boldsymbol\\mu$
and a guessed interaction graph, $G'.$
We then use a classical optimizer to maximize the average
"similarity" between the time-evolved states and the states prepared
with the QGRNN.

As the QGRNN states becomes more similar to
each time-evolved state for each sampled time, it follows that
$\\boldsymbol\\mu \\ \\rightarrow \\ \\boldsymbol\\alpha$
and we are able to learn the unknown parameters of the Hamiltonian.

![](../_static/demonstration_assets/qgrnn/qgrnn3.png)

```
A visual representation of one execution of the QGRNN for one piece of quantum data.
```

We now attempt to use the QGRNN to learn the parameters corresponding
to an arbitrary transverse-field Ising model Hamiltonian.

We begin by importing the necessary dependencies:

We also define some fixed values that are used throughout
the simulation.

In this
simulation, we don't have quantum data readily available to pass into
the QGRNN, so we have to generate it ourselves. To do this, we must
have knowledge of the target interaction graph and the target Hamiltonian.

Let us use the following cyclic graph as the target interaction graph
of the Ising Hamiltonian:

We can then initialize the “unknown” target parameters that describe the
target Hamiltonian, $\\boldsymbol\\alpha \\ = \\ {\\alpha^{(1)}, \\ \\alpha^{(2)}}.$
Recall from the introduction that we have defined our parametrized
Ising Hamiltonian to be of the form:

```
\hat{H}_{\text{Ising}}(\boldsymbol\theta) \ = \ \displaystyle\sum_{(i, j) \in E}
\theta_{ij}^{(1)} Z_{i} Z_{j} \ + \ \displaystyle\sum_{i} \theta_{i}^{(2)} Z_{i} \ + \
\displaystyle\sum_{i} X_{i},
```

where $E$ is the set of edges in the interaction graph, and
$X_i$ and $Z_i$ are the Pauli-X and Pauli-Z on the
$i$-th qubit.

For this tutorial, we choose the target parameters by sampling from
a uniform probability distribution ranging from $-2$ to $2,$ with
two-decimal precision.

In theory, these parameters can
be any value we want, provided they are reasonably small enough that the QGRNN can reach them
in a tractable number of optimization steps.
In `matrix_params`, the first list represents the $ZZ$ interaction parameters and
the second list represents the single-qubit $Z$ parameters.

Finally,
we use this information to generate the matrix form of the
Ising model Hamiltonian in the computational basis:

Preparing Quantum Data
^^^^^^^^^^^^^^^^^^^^^^

This state can be obtained by using a decoupled version of the
[Variational Quantum Eigensolver](demos/tutorial_vqe) algorithm (VQE).
Essentially, we choose a
VQE ansatz such that the circuit cannot learn the exact ground state,
but it can get fairly close. Another way to arrive at the same result is
to perform VQE with a reasonable ansatz, but to terminate the algorithm
before it converges to the ground state. If we used the exact ground state
$|\\psi_0\\rangle,$ the time-dependence would be trivial and the
data would not provide enough information about the Hamiltonian parameters.

We can verify that this is a low-energy
state by numerically finding the lowest eigenvalue of the Hamiltonian
and comparing it to the energy expectation of this low-energy state:

We have in fact found a low-energy, non-ground state,
as the energy expectation is slightly greater than the energy of the true ground
state. This, however, is only half of the information we need. We also require
a collection of time-evolved, low-energy states.
Evolving the low-energy state forward in time is fairly straightforward: all we
have to do is multiply the initial state by a time-evolution unitary. This operation
can be defined as a custom gate in PennyLane:

We don't actually generate time-evolved quantum data quite yet,
but we now have all the pieces required for its preparation.

With the quantum data defined, we are able to construct the QGRNN and
learn the target Hamiltonian.
Each of the exponentiated
Hamiltonians in the QGRNN ansatz,
$\\hat{H}^{j}\_{\\text{Ising}}(\\boldsymbol\\mu),$ are the
$ZZ$, $Z,$ and $X$ terms from the Ising
Hamiltonian. This gives:

As was mentioned in the first section, the QGRNN has two
registers. In one register, some piece of quantum data
$|\\psi(t)\\rangle$ is prepared and in the other we have
$U\_{H}(\\boldsymbol\\mu, \\ \\Delta) |\\psi_0\\rangle.$ We need a
way to measure the similarity between these states.
This can be done by using the fidelity, which is
simply the modulus squared of the inner product between the states,
$| \\langle \\psi(t) | U\_{H}(\\Delta, \\ \\boldsymbol\\mu) |\\psi_0\\rangle |^2.$
To calculate this value, we use a `SWAP test <https://en.wikipedia.org/wiki/Swap_test>`\_\_ between the registers:

After performing this procedure, the value returned from a measurement of the circuit is
$\\langle Z \\rangle,$ with respect to the `control` qubit.
The probability of measuring the $|0\\rangle$ state
in this control qubit is related to both the fidelity
between registers and $\\langle Z \\rangle.$ Thus, with a bit of algebra,
we find that $\\langle Z \\rangle$ is equal to the fidelity.

Before creating the full QGRNN and the cost function, we
define a few more fixed values. Among these is a "guessed"
interaction graph, which we set to be a
`complete graph <https://en.wikipedia.org/wiki/Complete_graph>`\_\_. This choice is
motivated by the fact that any target interaction graph will be a subgraph
of this initial guess. Part of the idea behind the QGRNN is that
we don’t know the interaction graph, and it has to be learned. In this case, the graph
is learned *automatically* as the target parameters are optimized. The
$\\boldsymbol\\mu$ parameters that correspond to edges that don't exist in
the target graph will simply approach $0.$

Defines some fixed values

With this done, we implement the QGRNN circuit for some given time value:

We have the full QGRNN circuit, but we still need to define a cost function.
We know that
$| \\langle \\psi(t) | U\_{H}(\\boldsymbol\\mu, \\ \\Delta) |\\psi_0\\rangle |^2$
approaches $1$ as the states become more similar and approaches
$0$ as the states become orthogonal. Thus, we choose
to minimize the quantity
$-| \\langle \\psi(t) | U\_{H}(\\boldsymbol\\mu, \\ \\Delta) |\\psi_0\\rangle |^2.$
Since we are interested in calculating this value for many different
pieces of quantum data, the final cost function is the average
negative fidelity\* between registers:

```
\mathcal{L}(\boldsymbol\mu, \ \Delta) \ = \ - \frac{1}{N} \displaystyle\sum_{i \ = \ 1}^{N} |
\langle \psi(t_i) | \ U_{H}(\boldsymbol\mu, \ \Delta) \ |\psi_0\rangle |^2,
```

where we use $N$ pieces of quantum data.

Before creating the cost function, we must define a few more fixed
variables:

We then define the negative fidelity cost function:

Next we set up for optimization.

Defines the new device

All that remains is executing the optimization loop.

With the learned parameters, we construct a visual representation
of the Hamiltonian to which they correspond and compare it to the
target Hamiltonian, and the initial guessed Hamiltonian:

These images look very similar, indicating that the QGRNN has done a good job
learning the target Hamiltonian.

We can also look
at the exact values of the target and learned parameters.
Recall how the target
interaction graph has $4$ edges while the complete graph has $6.$
Thus, as the QGRNN converges to the optimal solution, the weights corresponding to
edges $(1, 3)$ and $(2, 0)$ in the complete graph should go to $0,$ as
this indicates that they have no effect, and effectively do not exist in the learned
Hamiltonian.

We first pick out the weights of edges (1, 3) and (2, 0)
and then remove them from the list of target parameters

Then, we print all of the weights:

The weights of edges $(1, 3)$ and $(2, 0)$
are very close to $0,$ indicating we have learned the cycle graph
from the complete graph. In addition, the remaining learned weights
are fairly close to those of the target Hamiltonian.
Thus, the QGRNN is functioning properly, and has learned the target
Ising Hamiltonian to a high
degree of accuracy!
