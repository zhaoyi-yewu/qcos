<!-- 由 demo2md.py 从 ml_classical_shadows/demo.py 转换 -->

Machine learning for quantum many-body problems

Storing and processing a complete description of an $n$-qubit quantum mechanical
system is challenging because the amount of memory required generally scales exponentially
with the number of qubits. The quantum community has recently addressed this challenge by using
the [classical shadow](demos/tutorial_classical_shadows) formalism, which allows us to build more
concise classical descriptions of quantum states using randomized single-qubit measurements.
It was argued in Ref. [^preskill] that combining classical shadows with classical machine learning
enables using learning models that efficiently predict properties of the quantum systems, such as
the expectation value of a Hamiltonian, correlation functions, and entanglement entropies.

![](/_static/demonstration_assets/ml_classical_shadows/class_shadow_ml.png)

Combining machine learning and classical shadows

In this demo, we describe one of the ideas presented in Ref. [^preskill] for using classical
shadow formalism and machine learning to predict the ground-state properties of the
2D antiferromagnetic Heisenberg model. We begin by learning how to build the Heisenberg model,
calculate its ground-state properties, and compute its classical shadow. Finally, we demonstrate
how to use [kernel-based learning models](demos/tutorial_kernels_module) to predict ground-state
properties from the learned classical shadows. So let's get started!

## Building the 2D Heisenberg model

We define a two-dimensional antiferromagnetic `Heisenberg model <https://en.wikipedia.org/wiki/Quantum_Heisenberg_model>`\_\_ as a square
lattice, where a spin-1/2 particle occupies each site. The antiferromagnetic
nature and the overall physics of this model depend on the couplings
$J\_{ij}$ present between the spins, as reflected in the Hamiltonian
associated with the model:

Here, we consider the family of Hamiltonians where all the couplings $J\_{ij}$
are sampled uniformly from [0, 2]. We build a coupling matrix $J$ by providing
the number of rows $N_r$ and columns $N_c$ present in the square lattice.
The dimensions of this matrix are $N_s \\times N_s,$ where $N_s = N_r \\times N_c$
is the total number of spin particles present in the model.

For this demo, we study a model with four spins arranged on the nodes of
a square lattice. We require four qubits for simulating this model;
one qubit for each spin. We start by building a coupling matrix `J_mat`
using our previously defined function.

We can now visualize the model instance by representing the coupling matrix as a
`networkx` graph:

![](/_static/demonstration_assets/ml_classical_shadows/spin_lattice.png)

Hamiltonian =
1.920034606671837 * (X(0) @ X(1)) + 1.920034606671837 * (Y(0) @ Y(1)) + 1.920034606671837 * (Z(0) @ Z(1)) + 1.399024099899152 * (X(0) @ X(2)) + 1.399024099899152 * (Y(0) @ Y(2)) + 1.399024099899152 * (Z(0) @ Z(2)) + 1.9997345852477584 * (X(1) @ X(3)) + 1.9997345852477584 * (Y(1) @ Y(3)) + 1.9997345852477584 * (Z(1) @ Z(3)) + 0.44013459956570355 * (X(2) @ X(3)) + 0.44013459956570355 * (Y(2) @ Y(3)) + 0.44013459956570355 * (Z(2) @ Z(3))

The expectation value of each such operator $\\hat{C}_{ij}$ with respect to
the ground state $|\\psi_{0}\\rangle$ of the model can be used to build
the correlation matrix $C:$

We then build a circuit that initializes the qubits into the ground
state and measures the expectation value of the provided set of observables.

Finally, we execute this circuit to obtain the exact correlation matrix
$C.$ We compute the correlation operators $\\hat{C}\_{ij}$ and
their expectation values with respect to the ground state $|\\psi_0\\rangle.$

Once built, we can visualize the correlation matrix:

![](/_static/demonstration_assets/ml_classical_shadows/exact_correlation_matrix.png)

Now that we have built the Heisenberg model, the next step is to construct
a [classical shadow](demos/tutorial_classical_shadows) representation for its ground state. To construct an
approximate classical representation of an $n$-qubit quantum state $\\rho,$
we perform randomized single-qubit measurements on $T$-copies of
$\\rho.$ Each measurement is chosen randomly among the Pauli bases
$X$, $Y,$ or $Z$ to yield random $n$ pure product
states $|s_i\\rangle$ for each copy:

Each of the $|s_i^{(t)}\\rangle$ provides us with a snapshot of the
state $\\rho,$ and the $nT$ measurements yield the complete
set $S\_{T},$ which requires just $3nT$ bits to be stored
in classical memory. This is discussed in further detail in our previous
demo about [classical shadows](demos/tutorial_classical_shadows).

To prepare a classical shadow for the ground state of the Heisenberg
model, we simply reuse the circuit template used above and reconstruct
a `QNode` utilizing a device that performs single-shot measurements.

Now, we define a function to build the classical shadow for the quantum
state prepared by a given $n$-qubit circuit using $T$-copies
of randomized Pauli basis measurements

First five measurement outcomes =
\[[-1. 1. -1. 1.]
[ 1. 1. -1. -1.]
[-1. 1. 1. -1.]
[-1. 1. -1. -1.]
[ 1. 1. -1. 1.]\]
First five measurement bases =
\[[2 2 1 0]
[1 2 0 2]
[2 1 1 0]
[0 0 1 0]
[2 0 2 1]\]

To see how well the reconstruction works for different values of $T,$
we look at the `fidelity <https://en.wikipedia.org/wiki/Fidelity_of_quantum_states>`\_
of the actual quantum state with respect to the reconstructed quantum state from
the classical shadow with $T$ copies. On average, as the number of copies
$T$ is increased, the reconstruction becomes more effective with average
higher fidelity values (orange) and lower variance (blue). Eventually, in the
limit $T\\rightarrow\\infty,$ the reconstruction will be exact.

![](/_static/demonstration_assets/ml_classical_shadows/fidel_snapshot.png)

Fidelity of the reconstructed ground state with different shadow sizes $T$

Now we estimate the correlation matrix $C^{\\prime}$ from the
classical shadow approximation of the ground state.

This time, let us visualize the deviation observed between the exact correlation
matrix ($C$) and the estimated correlation matrix ($C^{\\prime}$)
to assess the effectiveness of classical shadow formalism.

![](/_static/demonstration_assets/ml_classical_shadows/error_correlation_matrix.png)

There are multiple ways in which we can combine classical shadows and
machine learning. This could include training a model to learn
the classical representation of quantum systems based on some system
parameter, estimating a property from such learned classical representations,
or a combination of both. In our case, we consider the problem of using
[kernel-based models](demos/tutorial_kernel_based_training) to learn the ground-state representation of the
Heisenberg model Hamiltonian $H(x_l)$ from the coupling vector $x_l,$
where $x_l = [J\_{i,j} \\text{ for } i < j].$ The goal is to predict the
correlation functions $C\_{ij}:$

Here, we consider the following kernel-based machine learning model \[^neurtangkernel\]:

where $\\lambda > 0$ is a regularization parameter in cases when
$K$ is not invertible, $\\sigma_T(x_l)$ denotes the classical
representation of the ground state $\\rho(x_l)$ of the Heisenberg
model constructed using $T$ randomized Pauli measurements, and
$K\_{ij}=k(x_i, x_j)$ is the kernel matrix with
$k(x, x^{\\prime})$ as the kernel function.

Similarly, estimating an expectation value on the predicted ground state
$\\sigma_T(x_l)$ using the trained model can then be done by
evaluating:

We train the classical kernel-based models using $N = 70$
randomly chosen values of the coupling matrices $J.$

imports for ML methods and techniques

First, to build the dataset, we use the function `build_dataset` that
takes as input the size of the dataset (`num_points`), the topology of
the lattice (`Nr` and `Nc`), and the number of randomized
Pauli measurements ($T$) for the construction of classical shadows.
The `X_data` is the set of coupling vectors that are defined as a
stripped version of the coupling matrix $J,$ where only non-duplicate
and non-zero $J\_{ij}$ are considered. The `y_exact` and
`y_clean` are the set of correlation vectors, i.e., the flattened
correlation matrix $C,$ computed with respect to the ground-state
obtained from exact diagonalization and classical shadow representation
(with $T=500$), respectively.

((100, 4), (100, 16), (100, 16))

For the Gaussian kernel, the hyperparameter
$\\gamma = N^{2}/\\sum\_{i=1}^{N} \\sum\_{j=1}^{N} ||x_i-x_j||^{2}\_{2} > 0$
is chosen to be the inverse of the average Euclidean distance
$x_i$ and $x_j.$ The kernel is implemented using the
radial-basis function (rbf) kernel in the `sklearn` library.

For the above two defined kernel methods, we obtain the best learning
model by performing hyperparameter tuning using cross-validation for
the prediction task of each $C\_{ij}.$ For this purpose, we
implement the function `fit_predict_data`, which takes input as the
correlation function index `cij`, kernel matrix `kernel`, and internal
kernel mapping `opt` required by the kernel-based regression models
from the `sklearn` library.

We perform the fitting and prediction for each $C\_{ij}$ and print
the output in a tabular format.

Correlation Gaussian kernel Neural Tangent kernel
C_00 | [-0. 0.] [-0. 0.]
C_01 | [0.08691 0.0676 ] [0.11507 0.07552]
C_02 | [0.10751 0.0736 ] [0.11646 0.08599]
C_03 | [0.0937 0.04272] [0.09628 0.06695]
C_10 | [0.08691 0.0676 ] [0.11507 0.07552]
C_11 | [-0. 0.] [-0. 0.]
C_12 | [0.1159 0.05131] [0.12794 0.0696 ]
C_13 | [0.11679 0.0802 ] [0.11901 0.10352]
C_20 | [0.10751 0.0736 ] [0.11646 0.08599]
C_21 | [0.1159 0.05131] [0.12794 0.0696 ]
C_22 | [-0. 0.] [-0. 0.]
C_23 | [0.09494 0.07095] [0.11708 0.07366]
C_30 | [0.0937 0.04272] [0.09628 0.06695]
C_31 | [0.11679 0.0802 ] [0.11901 0.10352]
C_32 | [0.09494 0.07095] [0.11708 0.07366]
C_33 | [-0. 0.] [-0. 0.]

![](/_static/demonstration_assets/ml_classical_shadows/model_comparison.png)

## References

H. Y. Huang, R. Kueng, G. Torlai, V. V. Albert, J. Preskill, "Provably

`arXiv:2106.12627 [quant-ph] <https://arxiv.org/abs/2106.12627>`\_\_ (2021)

A. Jacot, F. Gabriel, and C. Hongler. "Neural tangent kernel:
Convergence and generalization in neural networks". `NeurIPS, 8571–8580    <https://proceedings.neurips.cc/paper/2018/file/5a4be1fa34e62bb8a6ec6b91d2462f5a-Paper.pdf>`\_\_ (2018)
