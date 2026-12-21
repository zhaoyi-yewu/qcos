<!-- 由 demo2md.py 从 tutorial_vqe_qng/demo.py 转换 -->

Accelerating VQEs with quantum natural gradient

This tutorial showcases how one can apply quantum natural gradients (QNG) [^stokes2019] [^yamamoto2019]
to accelerate the optimization step of the Variational Quantum Eigensolver (VQE) algorithm [^peruzzo2014].
We will implement two small examples: estimating the ground state energy of a single-qubit VQE
problem, which we can visualize using the Bloch sphere, and the hydrogen molecule.

Before going through this tutorial, we recommend that readers refer to the
[QNG tutorial](demos/tutorial_quantum_natural_gradient) and
[VQE tutorial](demos/tutorial_vqe) for overviews
of quantum natural gradient and the variational quantum eigensolver algorithm, respectively.
Let's get started!

## Single-qubit VQE example

The first step is to import the required libraries and packages:

For this simple example, we consider the following single-qubit Hamiltonian: $\\sigma_x + \\sigma_z.$

We define the device:

For the variational ansatz, we use two single-qubit rotations, which the user may recognize
from a previous [tutorial](demos/tutorial_qubit_rotation) on qubit rotations.

We then define our cost function which supports the computation of
block-diagonal or diagonal approximations to the Fubini-Study metric tensor [^stokes2019]. This tensor is a
crucial component for optimizing with quantum natural gradients.

To analyze the performance of quantum natural gradient on VQE calculations,
we set up and execute optimizations using the `GradientDescentOptimizer` (which does not
utilize quantum gradients) and the `QNGOptimizer` that uses the block-diagonal approximation
to the metric tensor.

To perform a fair comparison, we fix the initial parameters for the two optimizers.

We will carry out each optimization over a maximum of 500 steps. As was done in the VQE
tutorial, we aim to reach a convergence tolerance of around $10^{-6}.$
We use a step size of 0.01.

First, we carry out the VQE optimization using the standard gradient descent method.

We then repeat the process for the optimizer employing quantum natural gradients:

Visualizing the results
^^^^^^^^^^^^^^^^^^^^^^^

For single-qubit examples, we can visualize the optimization process in several ways.

For example, we can track the energy history:

Or we can visualize the optimization path in the parameter space using a contour plot.
Energies at different grid points have been pre-computed, and they can be downloaded by
clicking :download:`here<../_static/demonstration_assets/vqe_qng/param_landscape.npy>`.

Discretize the parameter space

Here, the blue regions indicate states with lower energies, and the red regions indicate
states with higher energies. We can see that the `QNGOptimizer` takes a more direct
route to the minimum in larger strides compared to the path taken by the `GradientDescentOptimizer`.

Lastly, we can visualize the same optimization paths on the Bloch sphere using routines
from `QuTiP <http://qutip.org/>`\_\_. The result should look like the following:

![](/_static/demonstration_assets/vqe_qng/opt_paths_bloch.png)

where again the black markers and line indicate the path taken by the `QNGOptimizer`,
and the green markers and line indicate the path taken by the `GradientDescentOptimizer`.
Using this visualization method, we can clearly see how the path using the `QNGOptimizer` tightly
"hugs" the curvature of the Bloch sphere and takes the shorter path.

Now, we will move onto a more interesting example: estimating the ground state energy
of molecular hydrogen.

## Hydrogen VQE Example

To construct our system Hamiltonian, we can use `PennyLane Datasets <https://pennylane.ai/datasets>`\_\_ to obtain the dataset for a $\\text{H}\_2$ molecule.

For our ansatz, we use the circuit from the
[VQE tutorial](demos/tutorial_vqe)
but expand out the arbitrary single-qubit rotations to elementary
gates (RZ-RY-RZ).

Note that the qubit register has been initialized to $|1100\\rangle,$ which encodes for
the Hartree-Fock state of the hydrogen molecule described in the minimal basis.
Again, we define the cost function to be the following QNode that measures `expval(H)`:

For this problem, we can compute the exact value of the
ground state energy via exact diagonalization. We provide the value below using the dataset.

We now set up our optimizations runs.

As was done with our previous VQE example, we run the standard gradient descent
optimizer.

Next, we run the optimizer employing quantum natural gradients. We also need to make the
Hamiltonian coefficients non-differentiable by setting `requires_grad=False`.

Visualizing the results
^^^^^^^^^^^^^^^^^^^^^^^

To evaluate the performance of our two optimizers, we can compare: (a) the
number of steps it takes to reach our ground state estimate and (b) the quality of our ground
state estimate by comparing the final optimization energy to the exact value.

We see that by employing quantum natural gradients, it takes fewer steps
to reach a ground state estimate and the optimized energy achieved by
the optimizer is lower than that obtained using vanilla gradient descent.

## References

```
Stokes, James, *et al.*, "Quantum Natural Gradient".
`arXiv preprint arXiv:1909.02108 (2019).
<https://arxiv.org/abs/1909.02108>`__


Yamamoto, Naoki, "On the natural gradient for variational quantum eigensolver".
`arXiv preprint arXiv:1909.05074 (2019).
<https://arxiv.org/abs/1909.05074>`__


Alberto Peruzzo, Jarrod McClean *et al.*, "A variational eigenvalue solver on a photonic

<https://www.nature.com/articles/ncomms5213?origin=ppub>`__
```
