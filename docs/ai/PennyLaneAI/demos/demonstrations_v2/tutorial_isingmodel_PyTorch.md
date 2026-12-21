<!-- 由 demo2md.py 从 tutorial_isingmodel_PyTorch/demo.py 转换 -->

3-qubit Ising model in PyTorch

The interacting spins with variable coupling strengths of an `Ising model <https://en.wikipedia.org/wiki/Ising_model>`\_\_
can be used to simulate various machine learning concepts like `Hopfield networks <https://en.wikipedia.org/wiki/Hopfield_network>`\_\_
and `Boltzmann machines <https://en.wikipedia.org/wiki/Boltzmann_machine>`\_\_
(`Schuld & Petruccione (2018) <https://www.springer.com/gp/book/9783319964232>`\_).
They also closely imitate the underlying mathematics of a subclass of computational problems called
`Quadratic Unconstrained Binary Optimization (QUBO) <https://en.wikipedia.org/wiki/Quadratic_unconstrained_binary_optimization>`\_\_ problems.

Ising models are commonly encountered in the subject area of adiabatic quantum computing. Quantum annealing algorithms
(for example, as performed on a D-wave system) are often used to find low-energy configurations of Ising problems.
The optimization landscape of the Ising model is non-convex, which can make finding global minima challenging.
In this tutorial, we get a closer look at this phenomenon by applying gradient descent techniques to a toy Ising model.

## PennyLane implementation

This basic tutorial optimizes a 3-qubit Ising model using the PennyLane `default.qubit`
device with PyTorch. In the absence of external fields, the Hamiltonian for this system is given by:

where each spin can be in the +1 or -1 spin state and $J\_{ij}$ are the nearest-neighbour coupling strengths.

For simplicity, the first spin can be assumed
to be in the "up" state (+1 eigenstate of Pauli-Z operator) and the coupling matrix can be set to $J = [1,-1].$ The rotation angles for the other two spins are then optimized
so that the energy of the system is minimized for the given couplings.

A three-qubit quantum circuit is initialized to represent the three spins:

The cost function to be minimized is defined as the energy of the spin configuration:

## Sanity check

Let's test the functions above using the $[s_1, s_2, s_3] = [1, -1, -1]$ spin
configuration and the given coupling matrix. The total energy for this Ising model
should be:

## Random initialization

## Optimization

Now we use the PyTorch gradient descent optimizer to minimize the cost:

1. `loss.backward()` computes the gradient of the cost function with respect to all parameters with `requires_grad=True`.
   2\. `opt.step()` performs the parameter update based on this *current* gradient and the learning rate.
   3\. `opt.zero_grad()` sets all the gradients back to zero. It's important to call this before `loss.backward()` to avoid the accumulation of gradients from multiple passes.

   Hence, its standard practice to define the `closure()` function that clears up the old gradient,

The minimum energy is -2 for the spin configuration $[s_1, s_2, s_3] = [1, 1, -1]$
which corresponds to
$(\\phi, \\theta, \\omega) = (0, 0, 0)$ for the second spin and $(\\phi, \\theta, \\omega) = (0, \\pi, 0)$ for
the third spin. Note that gradient descent optimization might not find this global minimum due to the non-convex cost function, as is shown in the next section.

## Local minimum

If the spins are initialized close to the local minimum of zero energy, the optimizer is
likely to get stuck here and never find the global minimum at -2.

|

Try it yourself! Download and run this file with different
initialization parameters and see how the results change.

## Further reading

1. Maria Schuld and Francesco Petruccione. "Supervised Learning with Quantum Computers."
   Springer, 2018.

1. Andrew Lucas. "Ising formulations of many NP problems."
   `arXiv:1302.5843 <https://arxiv.org/pdf/1302.5843>`\_\_, 2014.

1. Gary Kochenberger et al. "The Unconstrained Binary Quadratic Programming Problem: A Survey."
   `Journal of Combinatorial Optimization <https://link.springer.com/article/10.1007/s10878-014-9734-0>`\_\_, 2014.
