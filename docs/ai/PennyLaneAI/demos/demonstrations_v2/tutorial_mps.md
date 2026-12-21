<!-- 由 demo2md.py 从 tutorial_mps/demo.py 转换 -->

The original image is $334 \\times 542$ pixels, that we compress as $334 \\times 50$ pixels in
$U,$ $50$ pixels in $\\Lambda$ and $50 \\times 542$ pixels in $V^\\dagger.$
This is possible because the information density in the image is low, as seen by the distribution of singular values.
Let us visualize this by re-computing the singular values and plotting their distribution (note that they are automatically ordered in descending order).

We are later going to do the same trick with state vectors.
Note that the compressed information is encoded in $U,$ $\\Lambda$ and $V^\\dagger.$
If we want to retrieve the actual image $M$ (or state vector), we still need to reconstruct the full $334 \\times 542$ pixels.
Luckily, as we will later see in the case of MPS, we can retrieve all relevant information efficiently from the compressed components without ever
having to reconstruct the full state vector.

Turn any state into an MPS

```

Formally, any quantum state $|\psi\rangle \in \mathbb{C}^{2^n}$ on $n$ qubits can be written as a matrix product state (MPS).
The goal of this section will be to write an arbitrary state $|\psi\rangle = \sum_{\sigma_1, .., \sigma_n} \psi_{\sigma_1, .., \sigma_n} |\sigma_1 .. \sigma_n\rangle$ in the form


where we decomposed the rank $n$ tensor $\psi_{\sigma_1, .., \sigma_n}$ into a product of matrices $U^{\sigma_j}$
for each value of $\sigma_j$ (equal to $0$ or $1$ for qubits). This is why it is called a **matrix product** state.
While it historically makes sense to treat these indeed as matrices, given a concrete value of $\sigma_j,$ I find it more convenient
to forget about the notion of matrices and just treat them as the collection of rank-3 tensors $\{ U_{\mu_{i-1} \sigma_i \mu_i} \}$
that have two so-called virtual indices, $\mu_{i-1}, \mu_i,$ and one so-called physical index, $\sigma_j.$
Whenever we write $U^{\sigma_j}$ with a superscript, we mean a matrix given a concrete value of $\sigma_j.$ 
In particular, we define $\left(U^{\sigma_j}\right)_{\mu_{i-1} \mu_i} = U_{\mu_{i-1} \sigma_i \mu_i}$ for notational convenience and to make it easier to follow along with the code.

Graphically, this corresponds to splitting up the big rank-$n$ tensor into $n$ smaller tensors, 
similarly to our approach in the example of compressing an image using SVD.

![](../_static/demonstration_assets/mps/psi_to_mps_0.png)

The horizontal connections between the $U$ tensors are the matrix multiplications in the equation above.
They are contractions over the virtual indices. The dangling vertical lines are the
`physical` indices of the original state, $\sigma_i.$

Let us look at a concrete state vector with $n=3$ sites, so $\psi_{\sigma_1 \sigma_2 \sigma_3},$ and decompose it as an MPS.

We rewrite the tensor as a matrix with indices of the first site $\sigma_1$ and the combined indices of all remaining sites, $(\sigma_2 \sigma_3).$
Now that we have a matrix, we can perform SVD to split off the first site. Mathematically, this is


reshape vector to matrix

We multiply the singular values onto $V^\dagger$ and call this the remainder state, $\psi'_{\mu_1, (\sigma_2 \sigma_3)},$
so overall we have


Graphically, this corresponds to the following.

![](../_static/demonstration_assets/mps/psi_to_mps_1.png)

Note that because $\Lambda$ is diagonal, it has the same virtual index on either side.

We keep the $U$ tensors. We want to maintain the convention that they are of the shape ``(virtual_left, physical, virtual_right).``
Because there is no virtual index on the left for the first site, we introduce a dummy index of size ``1``.
This is just to make the bookkeeping of the final MPS a bit simpler, as all tensors have the same shape structure.

This procedure is repeated through all sites. The first step was special in that $U_{\sigma_1 \mu_1}$ is a vector for each value of $\sigma_1.$
When splitting up $\psi'_{\mu_1, (\sigma_2 \sigma_3)}$ we combine the virtual bond with the current site, and have all remaining sites be the other leg of the matrix we create for SVD.
In particular, we do the following.

We again multiply the singular values onto the new $V^\dagger$ and take that as the remainder state $\psi''.$
The state overall now reads


Graphically, this corresponds to 

![](../_static/demonstration_assets/mps/psi_to_mps_2.png)

When the state is normalized, we are done. Otherwise, we can do the procedure one more time, again with a virtual dummy dimension on the right-most site.

Because our state vector was already normalized, the singular value in this last SVD is just ``1``, else it would yield the norm of ``psi``
(a good exercise to confirm by skipping the normalization step in the definition of ``psi`` above).

The collected tensors $U_{\mu_{i-1} \sigma_i \mu_i}$ now make up the Matrix Product State and describe the original state $|\psi\rangle$
by appropriately contracting the virtual indices $\mu_i.$ We can briefly confirm this by reverse engineering the original state. 


![](../_static/demonstration_assets/mps/psi_to_mps_3.png)

Due to the convention of
the indices as ``(virtual_left, physical, virtual_right)``, the contraction is simple and we can use 
`np.tensordot <https://numpy.org/doc/stable/reference/generated/numpy.tensordot.html>`_ with ``axes=1``, indicating matrix-product-like contraction of the left-most and right-most index.
This is another way of thinking of the obtained state as a **matrix product** state.

Up to this point, the description of the original state in terms of the MPS, made up by the three matrices $U_{\mu_{i-1} \sigma_i \mu_i},$ is exact.
With this construction, the sizes of the virtual bonds grow exponentially from $2$ to $2^{n/2}$ until the middle of the chain (to be confirmed here below).

Just like in the example with images before, we can compress the state by only keeping 
the $\chi$ largest singular values with their respective singular vectors.
This hyper-parameter $\chi$ is the bond dimension we mentioned earlier. It allows us 
to control the amount of entanglement the state can represent between everything that 
is left and right of the bond (more on that later).

A full subroutine from $|\psi\rangle$ to its compressed MPS description is given by the following function ``dense_to_mps`.`
It is convenient to also keep the singular values for each bond to easily change the orthonormality of the tensors, but more on that in the next section on canonical forms.

Let us look at a larger state. First, let us observe how the dimension scales exponentially when we don't truncate the bonds.

When setting a finite bond dimension $\chi \leq 2^{n/2},$ 
we see the virtual bonds grow at the boundaries until reaching 
the maximal bond dimension and staying constant thereafter until 
reaching the other side.

This was all to conceptually understand the relationship between dense vectors and a compressed matrix product state.
We want to use MPS for many sites, where it is often not possible to write down the exponentially large state vector in the first place.
In that case, we would simply start from an MPS description in terms of $n$ $\chi \times 2 \times \chi$ tensors.
Luckily, we can obtain all relevant information without ever reconstructing the full state vector.


Canonical forms
~~~~~~~~~~~~~~~

In the above construction, we unknowingly already baked in a very useful feature of our MPS because all the $U$ matrices from the SVD
are left-orthonormal (highlighted by the pink color in the illustrations of the left-orthonormal $U$ tensors). In particular, they satisfy


which is a compact matrix notation treating $U^{\sigma_i}$ as a matrix for a concrete value of $\sigma_i.$
Making the coefficient in the matrix multiplication explicit we have


Note that we only use the complex conjugation $U^{*}$ instead of Hermitian conjugate $U^\dagger$
because we can just choose the indices to contract over accordingly.

Let us briefly confirm that:

This is a very powerful identity as it tells us that contracting a site of the MPS from the left is just the identity.

![](../_static/demonstration_assets/mps/left_orthonormal.png)

This means that computing the norm, which is just contracting the MPS with itself, becomes trivial.

![](../_static/demonstration_assets/mps/norm_trivial.png)

The fact that we went through the MPS from left to right was a choice.
We could have equivalently gone through the MPS from right to left and obtained a right-canonical state by keeping the right-orthonormal $V^\dagger$ of the decompositions.

When computing expectation values, it is convenient to have the MPS in a mixed canonical form.
Take some single-site observable $O_i$ for which we want to compute the expectation value.
The best way to do this is to have the MPS such that all sites left of site $i$ are left-canonical and all sites right of it are right-canonical.
That way, the contraction $\langle \psi | O | \psi \rangle$ for local expectation values reduces to contractions on just a single site,
because all other contractions are just the identity.
We call that single tensor $\Theta,$ it is all we need to compute the expectation value and we shall see how we can easily obtain it while not having to care about all other sites.

![](../_static/demonstration_assets/mps/mixed_canonical_observable.png)

We can obtain such a mixed canonical form by starting from our left-canonical MPS and going through the sites from right to left, thereby right-canonizing all sites until the observable.
However, if we keep track of the singular values at all times, we can switch any site tensor from left- to right-orthonormal by just multiplying with the singular values.
This is the so-called Vidal form introduced in [^Vidal] and it works like this: Even though we are not going to use them in our representation, it makes sense to introduce the "bare" local $\Gamma$-tensors $\{\Gamma^{\sigma_i}\}$ in terms of


and write the MPS in terms of those bare $\Gamma$-tensors with the singular values connecting them. We can then just sub-select and recombine parts to get either right- or left-canonical tensors in the following manner.

![](../_static/demonstration_assets/mps/vidal.png)

In particular, to compute the expectation value described just above, we need the central tensor that we named $\Theta.$
We are not going to actually store the $\Gamma$-tensors but continue to use the left-orthonormal $U$-tensors.
So all we need to do is construct $\Theta_{\mu_{i-1} \sigma_i \mu_i} = \sum_{\tilde{\mu}_i} U_{\mu_{i-1} \sigma_i \tilde{\mu}_i} \Lambda^{[i]}_{\tilde{\mu}_i \mu_i}.$ This has two advantages: 1) 
we only need to perform one contraction with the singular values from the right and 2) we avoid having to compute any 
inverses of the singular values, which numerically can become messy for very small singular values.

Finally, the local observable expectation value simply becomes


or, graphically, the following.

![](../_static/demonstration_assets/mps/final_expval.png)

The canonical form essentially allows us to treat local operations locally and remove all redundancy on other sites. This will come in handy later when we look at simulating quantum circuits with MPS.
It also enables the very powerful density matrix renormalization group (DMRG) algorithm. Here, one constructs the ground state of a Hamiltonian by iteratively sweeping through the MPS back and forth, solving
the eigenvalue problem locally at each site (with all other sites "frozen"). This works extremely well in practice and is hence still one of the workhorses of classical quantum simulation to this day. For a very good review
on DMRG with MPS, see [^Schollwoeck].


Entanglement and area laws
```

Entanglement is best quantified via bipartitions of states. In particular, separating a full system $|\\psi\\rangle$ and a sub-system $\\rho\_\\text{sub},$ the von Neumann entanglement entropy is given by

In an MPS, the singular values of the bonds naturally encode the entanglement of bipartitions between all sites left vs all sites right of the bond.
In particular, the von Neumann entanglement entropy at bond $i$ is given by

Given a bond dimension $\\chi,$ the maximal entanglement entropy we can obtain is for the all-equal distribution of singular values, $\\Lambda_i^2 \\equiv 1/\\chi.$
The entanglement entropy is thus bounded by

This is the area law of entanglement for one-dimensional systems. A "volume" in one spatial dimension is a line, and its surface area, $\\partial V,$ two points, so constant in the system size (see note below).

```
Ground states of local and gapped Hamiltonians are known to satisfy the area law of entanglement.
This law states that the entanglement entropy of a sub-system grows with its surface area $\partial V$ instead of its volume $V.$
For one-dimensional systems, the volume is just a line and its surface area just a constant. The entanglement


Projected entangled pair states (PEPS) are the natural generalization of MPS to regular 2D or 3D grids as well as more general graph connectivities and are known to fulfill the

PEPS with a square subsystem of volume $L \times L$ and bond dimension $\chi,$ the entanglement entropy between the square and the rest of the system is bounded by
$\log(\chi^L) = L \log(\chi)$, which is proportional to the circumference $\propto L,$ and not its area.
```

We've set the bond dimension to `30` kind of arbitrarily, and saw that we are pretty close to the exact result
(note that exact here refers to the simulation method, not the ground state energy of the VQE result itself).
But when dealing with systems of sizes where we don't have the means to compare to an exact result, how do know
that our simulation results make sense, and are not scrambled by the errors introduced by a small bond dimension?

The answer is **finite-size scaling** (sometimes also called bond dimension scaling or just extrapolation). This is a standard method
in tensor network simulations and originates from condensed matter physics and quantum phase transitions.
The idea is to run the same simulation with an increasing bond dimension and check that it saturates and converges to an extrapolated value.
In spirit, this is similar to [zero noise extrapolation](demos/tutorial_diffable-mitigation).

We choose a range of bond dimensions and plot the results for the simulation against them, keeping in mind that
the maximum bond dimension of a system of $n$ qubits is $2^{\\frac{n}{2}}.$

We see that already for $\\chi = 32$ we have pretty accurate results.
We might even get away with $\\chi = 16$ for some qualitative simulations at the cost of some approximation error.

Setting the bond dimension is an important part of performing MPS simulations. Finite-size scaling is a
quantitative tool to orient ourselves and choose a suitable bond dimension for our simulations.
We can extrapolate the exact result for every simulation run,
but this is of course more expensive as it requires multiple executions at different bond dimensions, and is not guaranteed to converge.
Sometimes we are also just happy to get a cheap qualitative result for large systems that may or may not be 100% accurate.

## References

```
Alberto Baiardi, Markus Reiher
"The Density Matrix Renormalization Group in Chemistry and Molecular Physics: Recent Developments and New Challenges"
`arXiv:1910.00137 <https://arxiv.org/abs/1910.00137>`__, 2019.


Siddhartha Patra, Saeed S. Jahromi, Sukhbinder Singh, Roman Orus
"Efficient tensor network simulation of IBM's largest quantum processors"
`arXiv:2309.15642 <https://arxiv.org/abs/2309.15642>`__, 2023.


H. C. Jiang, Z. Y. Weng, T. Xiang
"Accurate determination of tensor network state of quantum lattice models in two dimensions"
`arXiv:0806.3719 <https://arxiv.org/abs/0806.3719>`__, 2008.


Guifre Vidal
"Efficient classical simulation of slightly entangled quantum computations"
`arXiv:quant-ph/0301063 <https://arxiv.org/abs/quant-ph/0301063>`__, 2003.


Ulrich Schollwoeck
"The density-matrix renormalization group in the age of Matrix Product States"
`arXiv:1008.3477 <https://arxiv.org/abs/1008.3477>`__, 2010.
```
