<!-- 由 demo2md.py 从 tutorial_eqnn_force_field/demo.py 转换 -->

## Implementation of the VQLM

We start by importing the libraries that we will need.

Let us construct Pauli matrices, which are used to build the Hamiltonian.

We start by considering **rotational invariance** and building an initial state invariant under
rotation, such as the singlet state $|S\\rangle = \\frac{|01⟩−|10⟩}{\\sqrt{2}}.$ A general
$2n$-invariant state can be obtained by taking $n$-fold tensor product.

Next, we need a rotationally equivariant data embedding. We choose to encode a three-dimensional
data point $\\vec{x}\\in \\mathbb{R}^3$ via

where we introduce a trainable encoding angle $\\alpha\_\\text{enc}\\in\\mathbb{R}.$ This encoding
scheme is indeed equivariant since embedding a rotated data point is the same as embedding the
original data point and then letting the rotation act on the qubits:
$\\Phi(r(\\psi,\\theta,\\phi)\\vec{x}) = U(\\psi,\\theta,\\phi) \\Phi(\\vec{x}) U(\\psi,\\theta,\\phi)^\\dagger.$
For this, we have noticed that any rotation on the data level can be parametrized by three angles
$V_g = r(\\psi,\\theta,\\phi),$ which can also be used to parametrize the corresponding
single-qubit rotation $\\mathcal{R}_g = U(\\psi,\\theta,\\phi),$ implemented by the usual
`qp.rot <https://docs.pennylane.ai/en/stable/code/api/pennylane.Rot.html>`_\_
operation. We choose to encode each atom
twice in parallel, resulting in higher expressivity. We can do so by simply using this encoding scheme twice for each
active atom (the two Hydrogens in our case):

Finally, we require an equivariant trainable map and an invariant observable. We take the Heisenberg
Hamiltonian, which is rotationally invariant, as an inspiration. We define a single summand of it,
$H^{(i,j)}(J) = -J\\left( X^{(i)}X^{(j)} + Y^{(i)}Y^{(j)} + Z^{(i)}Z^{(j)} \\right),$ as a
rotationally invariant two-qubit operator and choose

as our observable.

Furthermore, we can obtain an equivariant parametrized operator by exponentiating this Heisenberg
interaction:

where $J\\in\\mathbb{R}$ is a trainable parameter. By combining this exponentiated operator for
different pairs of qubits, we can design our equivariant trainable layer

In the case of a triatomic molecule of two atom types, we need to modify the previous VQLM to
additionally take into account the **invariance under permutations of the same atom types**.

Interchanging two atoms is represented on the data level by simply interchanging the corresponding
coordinates, $V_g = \\sigma(\\vec{x}\_1, \\vec{x}\_2) = (\\vec{x}\_2, \\vec{x}\_1).$ On the Hilbert
space this is represented by swapping the corresponding qubits,
$\\mathcal{R}\_g = U(i,j) = SWAP(i,j).$

The singlet state is not only rotationally invariant but also permutationally invariant under swapping
certain qubit pairs, so we can keep it. The previous embedding scheme for one data point can
be extended for embedding two atoms and we see that this is indeed not only rotationally
equivariant but also equivariant with respect to permutations, since encoding two swapped atoms is
just the same as encoding the atoms in the original order and then swapping the qubits:
$\\Phi\\left( \\sigma(\\vec{x}\_1, \\vec{x}\_2) \\right) = SWAP(i,j) \\Phi(\\vec{x}\_1, \\vec{x}\_2) SWAP(i,j).$
Again, we choose to encode each atom twice as depicted above.

For the invariant observable $O,$ we note that our Heisenberg interaction is invariant under the swapping
of the two involved qubits, therefore we can make use of the same observable as before.

For the equivariant parametrized layer we need to be careful when it comes to the selection of qubit
pairs in order to obtain equivariance, i.e., operations that commute with the swappings. This is
fulfilled by coupling only the qubits with are neighbors with respect to the 1-2-3-4-1 ring topology, leading to the following operation:

In code, we have:

It has been observed that a small amount of **symmetry-breaking** (SB) can improve the convergence
of the VQLM. We implement it by adding a small rotation around the $z$-axis.

When setting up the model, the hyperparameters such as the number of repetitions of encoding and
trainable layers have to be chosen suitably. In this demo, we choose six layers ($D=6$) and
one repetition of trainable gates inside each layer ($B=1$) to reduce long runtimes. Note that this choice differs from the original paper, so the results
therein will not be fully reproduced
within this demo. We start by defining the relevant hyperparameters and the VQLM.

########### Setup ##############

## Simulation for the water molecule

We start by downloading the `dataset <https://zenodo.org/records/2634098>`\_\_, which we have prepared for
convenience as a Python ndarray. In the following, we will load, preprocess and split the data into a
training and testing set, following standard practices.

Load the data

Energy predictions

```

We first inspect the quality of the energy predictions. The exact test energy points are shown in black, while the predictions are in red.
On the left, we see the exact data against the predicted ones (so the red points should be in the diagonal line), while the right plots show the
energy as a scatter plot. The model is able to make fair predictions, especially near the equilibrium position. However, a few points in the higher energy range
could be improved, e.g. by using a deeper model as in the original paper.

Force predictions
~~~~~~~~~~~~~~~~~

As stated at the beginning, we are interested in obtaining the forces to drive MD simulations. Since
we have access to the potential energy surface, the forces are directly available by taking the
gradient


where $\mathcal{X}_{ij}$ contains the $j$ coordinate of the $i$-th atom, and $\Theta$
are the trainable parameters. In our framework, we can simply do the following. We note that we
do not require the mixed terms of the Jacobian, which is why we select the diagonal part using ``numpy.einsum``.

In this series of plots, we can see the predicted forces on the two Hydrogen atoms in the three $x,$ $y$ and $z$ directions. Again, the model
does a fairly good job. The few points which are not on the diagonal can be improved using some tricks, such as incorporating the forces in the loss function.

## Bibliography


   Isabel Nha Minh Le, Oriel Kiss, Julian Schuhmacher, Ivano Tavernelli, Francesco Tacchino,
   "Symmetry-invariant quantum machine learning force fields",
   `arXiv:2311.11362 <https://arxiv.org/abs/2311.11362>`__, 2023.


   Oriel Kiss, Francesco Tacchino, Sofia Vallecorsa, Ivano Tavernelli,
   "Quantum neural networks force fields generation",
   `Mach.Learn.: Sci. Technol. 3 035004 <https://iopscience.iop.org/article/10.1088/2632-2153/ac7d3c>`__, 2022.


   Johannes Jakob Meyer, Marian Mularski, Elies Gil-Fuster, Antonio Anna Mele, Francesco Arzani, Alissa Wilms, Jens Eisert,
   "Exploiting Symmetry in Variational Quantum Machine Learning",
   `PRX Quantum 4,010328 <https://journals.aps.org/prxquantum/abstract/10.1103/PRXQuantum.4.010328>`__, 2023.


   David Wierichs, Richard D. P. East, Martín Larocca, M. Cerezo, Nathan Killoran,
   "Symmetric derivatives of parametrized quantum circuits",
   `arXiv:2312.06752 <https://arxiv.org/abs/2312.06752>`__, 2023.
```
