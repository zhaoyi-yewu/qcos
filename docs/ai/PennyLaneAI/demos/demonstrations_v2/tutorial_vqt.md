<!-- 由 demo2md.py 从 tutorial_vqt/demo.py 转换 -->

## The Idea

## Simulating the VQT for a 4-Qubit Heisenberg Model

The Heisenberg Hamiltonian is defined as

where $X_i,$ $Y_i$ and $Z_i$ are the Pauli gates
acting on the $i$-th qubit. In addition, $E$ is the set of
edges in the graph $G \\ = \\ (V, \\ E)$ describing the interactions
between the qubits. In this demonstration, we define the interaction graph to
be the cycle graph:

With this, we can calculate the matrix representation of the Heisenberg
Hamiltonian in the computational basis:

With this done, we construct the VQT. We begin by defining some
fixed variables that are used throughout the simulation:

The first step of the VQT is to create the initial density matrix,
$\\rho\_\\theta.$ In this demonstration, we let $\\rho\_\\theta$ be
*factorized*, meaning that it can be written as an uncorrelated tensor
product of $4$ one-qubit density matrices that are diagonal in
the computational basis. The motivation is that in this factorized model,
the number of $\\theta_i$ parameters needed to describe
$\\rho\_\\theta$ scales linearly rather than exponentially with
the number of qubits. For each one-qubit system described by
$\\rho\_\\theta^i,$ we have

From here, all we have to do is define $p_i(\\theta_i),$ which we
choose to be the sigmoid

This is a natural choice for probability function, as it has a range of
$[0, \\ 1],$ meaning that we don’t need to restrict the domain of
$\\theta_i$ to some subset of the real numbers. With the probability
function defined, we can write a method that gives us the diagonal
elements of each one-qubit density matrix, for some parameters
$\\theta:$

Creating the Ansatz Circuit
^^^^^^^^^^^^^^^^^^^^^^^^^^^

To construct the general ansatz, we combine the method we have just
defined with a collection of parametrized coupling gates placed between
qubits that share an edge in the interaction graph. In addition, we
define the depth of the ansatz, and the device on which the simulations
are run:

We can get an idea of what this circuit looks like by printing out a
test circuit:

Recall that the final cost function depends not only on the expectation
value of the Hamiltonian, but also the von Neumann entropy of the state,
which is determined by the collection of $p_i(\\theta_i)$\\ s. Since
the entropy of a collection of multiple uncorrelated subsystems is the
same as the sum of the individual values of entropy for each subsystem,
we can sum the entropy values of each one-qubit system in the factorized
space to get the total:

The Cost Function
^^^^^^^^^^^^^^^^^

We then pass this function, along with the ansatz and the entropy
function into the final cost function:

We then create the function that is passed into the optimizer:

The last step is to define the optimizer, and execute the optimization
method. We use the "Constrained Optimization by Linear Approximation"
(`COBYLA <https://en.wikipedia.org/wiki/COBYLA>`\_\_) optimization method,
which is a gradient-free optimizer. We observe that for this algorithm, COBYLA
has a lower runtime than its gradient-based counterparts, so we utilize it
in this demonstration:

We can now check to see how well our optimization method performed by
writing a function that reconstructs the transformed density
matrix of some initial state, with respect to lists of
$\\theta$ and $\\phi$ parameters:

We then display the prepared state by plotting a heatmap of the
entry-wise absolute value of the density matrix:

Numerical Calculations
^^^^^^^^^^^^^^^^^^^^^^

Finally, we can plot a heatmap of the target density matrix:

The two images look very similar, which suggests that we have
constructed a good approximation of the thermal state! Alternatively, if
you prefer a more quantitative measure of similarity, we can calculate
the trace distance between the two density matrices, which is defined
as

and is a metric on the space of density matrices:

The closer to zero, the more similar the two states are. Thus, we
have found a close approximation of the thermal state
of $H$ with the VQT!
