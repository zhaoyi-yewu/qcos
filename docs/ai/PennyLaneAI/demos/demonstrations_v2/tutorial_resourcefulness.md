<!-- 由 demo2md.py 从 tutorial_resourcefulness/demo.py 转换 -->

Resourcefulness of quantum states with Fourier analysis

Resource theories in quantum information ask how "complex" a given quantum state is with respect to a certain
measure of complexity. For example, using the resource of *entanglement*, we can ask how entangled a quantum state is. Other well-known
resources are: *Clifford stabilizerness*, which measures how close a state is from being preparable by a
classically simulatable *Clifford circuit*, and *Gaussianity*, which quantifies the distance of a state from simple *Gaussian states*.
As the name "resourceful" suggests,
these measures of complexity often relate to the "effort" or cost associated with states, whether that be the complexity of classical simulation or the difficulty of preparation in the lab.

It turns out that the resourcefulness of quantum states can be investigated with tools from *generalised Fourier analysis*.
*Fourier analysis* here refers to the well-known technique of computing Fourier coefficients of a function, or in our case,
the amplitudes of a quantum state. *Generalised* indicates that we don't use the
standard Fourier transform, but a generalisation of its group-theoretic definition (more about this in our demo on [quantum Fourier transforms and groups](demos/tutorial_qft_and_groups)).
`Bermejo, Braccia et al. (2025) <https://arxiv.org/abs/2506.19696>`\_\_ [^Bermejo_Braccia] suggest using generalised Fourier analysis to
compute a quantity that they call the **Generalised Fourier Decomposition (GFD) Purity**,
and use it as a "fingerprint" of a state's resource profile.

To give a sneak peek of the technical details, the idea is to identify the circuits that map resource-free
states to other resource-free states with a mathematical object called a *unitary representation of a group*.
The basis in which these "free" unitaries, and hence the representation, are block-diagonal reveals so-called *irreducible subspaces*
of different "order".
The GFD Purities then serve as a measure of how much of a state "lives" in each of these subspaces.
More resourceful states have large projections in higher-order subspaces and vice versa.

To clarify these concepts, in this demo, we will begin with a didactic example, and see that the standard Fourier
transform can be seen as a special case of this framework: here
the GFD purities are the absolute squares of the standard Fourier coefficients,
which is also known as the *power spectrum* (and GFD Purities can therefore be seen as a "generalised power spectrum") .
We will then use the same concepts to analyse the entanglement fingerprint
of quantum states as a resource, reproducing Figure 2 in [^Bermejo_Braccia].

![](../_static/demonstration_assets/resourcefulness/figure2_paper.png)

Figure 1: The three GFD Purities of different states using 2-qubit entanglement as a resource.
A Bell state, which is maximally entangled, has high contributions in second-order GFD Purities, while
a tensor product state with no entanglement has contributions in the first-order Purities. The interpolation

While the underlying theory is rooted in group theory, this tutorial is aimed at readers who don't know much about groups.
Instead, we will make heavy use of linear algebra!

## Standard Fourier analysis through the lens of resources

The power spectrum as GFD Purities
++++++++++++++++++++++++++++++++++

Let's start by recalling the `standard discrete Fourier transform <https://en.wikipedia.org/wiki/Discrete_Fourier_transform>`\_\_.
Given N real values $x_0,...,x\_{N-1}$, that we can interpret as the values
of a function $f(x)$ over the integers $x \\in {0,...,N-1}$, the discrete Fourier transform
computes the Fourier coefficients

In words, the Fourier coefficients are projections of $f(x)$ onto the *Fourier basis functions*
$e^{\\frac{2 \\pi i}{N} k x}$. Note that we use a normalisation here that is consistent with a unitary transform.

Let's see this equation in action.

We mentioned that the absolute square of the standard Fourier coefficients---the power spectrum---is the simplest example of
GFD Purities, and for this case, we can easily compute our quantity of interest!

Smoothness as a resource
++++++++++++++++++++++++

But what kind of resource are we dealing with here? In other words, what
measure of complexity gets higher when a function has large higher-order Fourier coefficients?

Well, let us look for the function with the *least* resource! For this we can just
work backwards: define a Fourier spectrum that only has a contribution in the lowest order coefficient,
and apply the inverse Fourier transform to look at the function it corresponds to.

The function with the least resource is constant! This makes sense: We know that the decay of the Fourier coefficients
is related to the number of continuous derivatives it has, which in turn is the technical definition of "smoothness".
A constant function is maximally smooth---it does not wiggle at all. In other words,
the resource of the standard Fourier transform is non-smoothness, and a resource-free function is constant.

As argued above,
the set of resource-free vectors corresponds to constant functions, $f(0) = ... = f(N-1)$, or uniform vectors
that have the same entry everywhere.

2. Identify free unitary transformations

______________________________________________________________________

Next, we need to identify a set of unitary matrices (think: quantum circuits) that, when multiplied by the resource-free vectors,
map to another resource-free vector. Which matrices map uniform vectors to uniform vectors?
The permutation matrices! These are matrices that, by definition,
swap the entries of the vector, but do not change their magnitude.

3. Identify a group representation

______________________________________________________________________

This is the most difficult step, which sometimes requires a lot of group-theoretic knowledge. Essentially, we have to associate
the unitary transformations, or at least a subset of them, with a *unitary representation of a group*.

```
A representation is a matrix-valued function $R(g), g \in G$ on a group $G$ with the
```

Without dwelling further, we simply recognise that the *circulant* permutation matrices---those that shift vector
entries by $s$ positions---can be shown to
form a unitary representation for the group $g \\in G = Z_N$. This representation is called the *regular representation*.
Every circulant matrix hence gets associated with one x-value.

```
The "cyclic" group $Z_N$
```

Here is the circulant permutation matrix that shifts entries in `f_vec` by two positions:

4. Find the basis that block-diagonalises the representation

______________________________________________________________________

This was quite a bit of group jargon, but for a good reason: We are now guaranteed that there is
a basis change that block-diagonalises *all* circulant permutation matrices, or more generally,
all resource-free unitaries $R(g)$ identified in Step 2. If you know group theory,
then you will recognise that the blocks reveal the *irreducible representations* of the group.
In more general linear algebra language, the blocks form different *irreducible subspaces* which we need in order to compute
the GFD Purities in the next step.

In our toy case, and as for all *Abelian* groups, the blocks are 1-dimensional, and the basis
change *diagonalises* every matrix of the representation. And, this is the crucial point, the basis change
is nothing other than the discrete Fourier transform!

In matrix notation, the Fourier transform implemented in `f_hat` looks as follows:

$$
F = \\frac{1}{\\sqrt{N}} \\begin{bmatrix}
1&1&1&1&\\cdots &1 \\
1&\\omega&\\omega^2&\\omega^3&\\cdots&\\omega^{N-1} \\
1&\\omega^2&\\omega^4&\\omega^6&\\cdots&\\omega^{2(N-1)}\\ 1&\\omega^3&\\omega^6&\\omega^9&\\cdots&\\omega^{3(N-1)}\\
\\vdots&\\vdots&\\vdots&\\vdots&\\ddots&\\vdots\\
1&\\omega^{N-1}&\\omega^{2(N-1)}&\\omega^{3(N-1)}&\\cdots&\\omega^{(N-1)(N-1)}
\\end{bmatrix}
$$

Let's quickly check that multiplying `f_vec` with this matrix produces the Fourier coefficients computed above.
For convenience, we get the matrix from scipy, but have to normalise it.

Now, where are we? We wanted to show that our group-theoretic claim is true:
Expressing any circulant matrix `P` in the Fourier basis---or multiplying it with the basis change matrix `F`---
diagonalises it.

In fact, the Fourier transform is sometimes *defined* as the basis change that diagonalises the regular representation!
For other representations, however, we need other basis transforms.

5. Find a basis for each subspace

______________________________________________________________________

What we actually wanted to accomplish with the (block-)diagonalisation was to find the subspaces associated with each block.
According to standard linear algebra, a basis for such a subspace can be found by selecting the rows of the basis change matrix
`F` whose indices correspond to the indices of a block in `P_F`.

In [^Bermejo_Braccia], these basis vectors were
called $w^{(i)}\_{\\alpha, j}$, where $\\alpha$ indicates the block, $j$ refers to the multiplicity
of that block (which can potentially be repeated, a technical detail we will not worry about any further here), and
$i$ indexes the basis vectors.
For example, the single basis vector spanning the 1-dimensional subspace that corresponds to the third 1-dimensional block
in `P_F` would be:

6. Compute the GFD Purities

______________________________________________________________________

We can now compute the GFD Purities according to Eq. (5) in [^Bermejo_Braccia].

$$
\\mathcal{P}_{\\alpha, j}(v) = \\sum_i | \\langle w^{(i)}_{\\alpha, j}, v \\rangle |^2,
$$

where $v$ is the vector whose
resource fingerprint we want to determine.

For example, the GFD Purity for the third block (or "frequency") for the vector `f_vec` would be calculated as follows:

What did we just do? We wrote a discrete function as a vector and computed the magnitude of its projection onto
a subspace spanned by a row of `F`, the matrix that moves into the Fourier basis. This is exactly what we
did when computing the power spectrum. We have indeed just made the recipe for computing the power
spectrum more complicated. To confirm this, let's verify that the third entry of the power spectrum
is the third GFD Purity.

We now have a very different perspective on the power spectrum $|\\hat{f}(k)|^2$: It is a projection of the function
$f$ into irreducible subspaces revealed by moving into the basis that block-diagonalises circulant matrices.
The advantage of this perspective is that it easily generalises to other resources, groups and vector spaces,
as long as we can follow Steps 1-6.

Let's now try to compute entanglement fingerprints, or "generalised power spectra" of quantum states.

```
Before moving on, we want to remark that the example of "non-smoothness" as a resource should be read as a pedagogical, and not rigorous, introduction to the idea of the GFD framework.
For example, a subtlety arises when we speak of "high" and "low-order" frequencies. Commonly, GFD purities are ordered by taking into account the size of their associated blocks in the block-diagonalisation of representations.
However, in our Fourier transform example, we were working with *Abelian groups*, where all blocks are of dimension 1. 
To derive the order of frequencies a more complicated theoretical construction is required, which exceeds the scope of this demo.
```

Wait, this is not a block-diagonal matrix, even if we'd shuffle the rows and columns. What is happening here?

Unfortunately, the non-entangling unitary matrices only have a *single* block of size $2^n \\times 2^n$.
Technically speaking, the representation is *irreducible* over the Hilbert space $H$.
As a consequence, the invariant subspace is $H$ itself, and the single GFD Purity is simply the purity of
the state $|\\psi\\rangle$, which is 1.
This, of course, is not a very informative fingerprint---one that is much too coarse!

However, we have freedom to define the vector spaces for the fingerprint.
It turns out that considering the space $B(H)$ of bounded linear operators, in which density matrices live, leads to
a much more nuanced generalised Fourier spectrum. Although this space contains matrices, it is a vector space in the technical sense.
This requires some mental gymnastics, but we can think of flattening all density matrices, and turning
operators acting *on* density matrices into other operators that act on the flattened 1-dimensional vectors. In fact,
this is exactly what we will do in all numerical simulations.

So, let us walk the steps from above once more, but this time with density matrices.
Prior to that, we turn the example states into density matrices.

Next, we follow the recipe to compute the GFD Purities.

1. **Identify free vectors**.
   Our free vectors are still product states, only that now we represent them as density matrices $\\rho = \\bigotimes_j \\rho_j$.
   But to use the linear algebra tricks from before, we have

   For example:

create a random quantum state

2. **Identify free unitary transformations**.
   The free operations are still given by non-entangling unitaries, but

   We can also vectorise this operation by defining the matrix $U\_{\\mathrm{vec}} = U \\otimes U^\*$.
   We then have that $|\\rho'\\rangle \\rangle = U\_{\\mathrm{vec}} |\\rho\\rangle \\rangle$.
   To demonstrate:

vectorise U

3. **Identify a group representation**.
   This "adjoint action" is indeed a valid representation of
   $G = SU(2) \\times \\dots \\times SU(2)$, called the *defining representation*. However, it is a different one from before,

1. **Find the basis that block-diagonalises the representation**.
   To find this basis, we compute the eigendecomposition of an arbitrary linear combination

Let's test this basis change with one of the vectorized unitaries:

But `Uvec_diag` does not look block diagonal. What happened here?
Well, it *is* block-diagonal, but we have to reorder the columns and rows of the final matrix to make this visible.
This takes a bit of pain, which we outsource to a utility function that can be found
`here <https://github.com/PennyLaneAI/demos/blob/master/demonstrations_v2/tutorial_resourcefulness/utils.py>`\_\_:

The reordering made the block structure visible. You can check that now any vectorized non-entangling matrix `Uvec`
has the same block structure if we change the basis via `Qinv @ Uvec @ Q`.

But we need one last cosmetic modification that will help us below: We want to turn `Q` into a unitary transformation.
This can be done using a Singular Value Decomposition.

Having found the basis that block-diagonalises the resource-free unitaries, we can
proceed with our recipe.

5. **Find a basis for each subspace**.
   As mentioned before, the basis of a subspace corresponding to a block are just the rows of the unitary basis change

1. **Compute the GFD Purities**
   As before, the GFD Purity calculation can be performed by changing a vector `v` into the

We are finally in a position to compute the entanglement fingerprints of the states defined above.

vectorise the density matrices

Note that the GFD Purities of quantum states are normalised, and can therefore be interpreted as probabilities.

We can now reproduce Figure 2 in [^Bermejo_Braccia] by aggregating the GFD Purities
by the corresponding block's size:

The point here is that while multipartite entanglement can get complex very quickly as we
add qubits (due to the exponential increase in possible correlations),
our generalized Fourier analysis still provides a clear, intuitive fingerprint of a state's entanglement structure.
Even more intriguingly, just as smoothness guides how we compress classical
signals (by discarding higher-order frequencies), the entanglement fingerprint suggests ways of how we might compress quantum states,
discarding information in higher-order purities to simplify quantum simulations and measurements.

## Bonus section

If your head is not spinning yet, let's ask a final, and rather instructive, question.
What basis have we actually changed into in the above example of multi-partite entanglement?
It turns out that `Q` changes into the Pauli basis!
To see this, we take the Pauli basis matrices, vectorise them and compare each one with the
subspace basis vectors in `Q`.

The basis vector for the first 1-dimensional subspace corresponding to the 1x1 block
is orthogonal to all Pauli basis vectors but "II":

What about a vector in the 3x3 blocks?

These subspaces correspond to operators acting non-trivially on a single qubit only!

We can verify that the last block corresponds to those fully supported over two qubits.

When one thinks about this a little more, it is not surprising that `Q` changes into our favourite quantum computing
basis. The Pauli basis has a structure
that considers the qubits separately, and entanglement is likewise related to subsystems of qubits that interact. However,
recognising the generalised Fourier basis as the Pauli basis provides an intuition for the subspaces and their order:
GFD purities measure how much of a state lives in a given subset of qubits!

## References

```
Bermejo, Pablo, Paolo Braccia, Antonio Anna Mele, Nahuel L. Diaz, Andrew E. Deneris, Martin Larocca, and M. Cerezo. "Characterizing quantum resourcefulness via group-Fourier decompositions." arXiv preprint arXiv:2506.19696 (2025).
```
