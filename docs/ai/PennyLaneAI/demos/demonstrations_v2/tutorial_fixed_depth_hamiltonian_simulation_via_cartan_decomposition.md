<!-- 由 demo2md.py 从 tutorial_fixed_depth_hamiltonian_simulation_via_cartan_decomposition/demo.py 转换 -->

## Cartan decomposition

A Cartan decomposition is a bipartition $\\mathfrak{g} = \\mathfrak{k} \\oplus \\mathfrak{m}$ into a vertical subspace
$\\mathfrak{k}$ and an orthogonal horizontal subspace $\\mathfrak{m}.$ In practice, it can be induced by an
involution function $\\Theta$ that fulfills $\\Theta(\\Theta(g)) = g \\ \\forall g \\in \\mathfrak{g}.$ Different
involutions lead to different types of Cartan decompositions, which have been fully classified by Cartan
(see `the classification of symmetric spaces by Cartan <https://en.wikipedia.org/wiki/Symmetric_space#Classification_result>`\_\_).

```
Note that $\mathfrak{k}$ is the small letter k in
`Fraktur <https://en.wikipedia.org/wiki/Fraktur>`__ and a
```

One common choice of involution is the so-called even-odd involution for Pauli words,
$P = P_1 \\otimes P_2 .. \\otimes P_n,$ where $P_j \\in {I, X, Y, Z}.$
It essentially counts whether the number of non-identity Pauli operators in the Pauli word is even or odd.
It is readily available in PennyLane as :func:`~.pennylane.liealg.even_odd_involution`, which
we already imported above.

The vertical and horizontal subspaces are the two eigenspaces of the involution, corresponding to the $\\pm 1$ eigenvalues.
In particular, we have $\\Theta(\\mathfrak{k}) = \\mathfrak{k}$ and $\\Theta(\\mathfrak{m}) = - \\mathfrak{m}.$
So in order to perform the Cartan decomposition $\\mathfrak{g} = \\mathfrak{k} \\oplus \\mathfrak{m},$ we simply
sort the operators by whether or not they yield a plus or minus sign from the involution function.
This is possible because the operators and involution nicely align with the eigenspace decomposition.

We have successfully decomposed the 60-dimensional Lie algebra
into a 24-dimensional vertical subspace and a 36-dimensional subspace.

Note that not every bipartition of a Lie algebra constitutes a Cartan decomposition.
For that, the subspaces need to fulfill the following three commutation relations.

$$
\\begin{align}
[\\mathfrak{k}, \\mathfrak{k}] \\subseteq \\mathfrak{k} & \\text{ (subalgebra)}\\
[\\mathfrak{k}, \\mathfrak{m}] \\subseteq \\mathfrak{m} & \\text{ (reductive property)}\\
[\\mathfrak{m}, \\mathfrak{m}] \\subseteq \\mathfrak{k} & \\text{ (symmetric property)}
\\end{align}
$$

In particular, $\\mathfrak{k}$ is closed under commutation and is therefore a subalgebra, whereas $\\mathfrak{m}$ is not.
This also has the consequence that the associated Lie group $\\mathcal{K} := e^{i \\mathfrak{k}}$ is a subgroup
of the associated Lie group $\\mathcal{G} := e^{i \\mathfrak{g}}.$

We mentioned earlier that we are aiming to do a special case of KAK decomposition where the second unitary $K_2 = K_1^\\dagger.$
This is possible whenever the operator that we want to decompose is in the horizontal subspace $\\mathfrak{m}$, i.e. we want $\\Theta(H) = -H$.
The chosen $H$ and $\\Theta$ fulfill this property, as can be easily verified.

## Cartan subalgebra

With this we have identified the first subgroup, $\\mathcal{K},$ of the KAK decomposition. The other subgroup
is induced by the so-called (horizontal) Cartan subalgebra $\\mathfrak{h}.$ This is a maximal Abelian subalgebra of $\\mathfrak{m}$ and it is not unique.
For the case of Pauli words, we can simply pick any element in $\\mathfrak{m}$ and collect all other operators in $\\mathfrak{m}$
that commute with it.

We then obtain a further split of the vector space $\\mathfrak{m} = \\tilde{\\mathfrak{m}} \\oplus \\mathfrak{h},$
where $\\tilde{\\mathfrak{m}}$ is just the remainder of $\\mathfrak{m}.$ The function
:func:`~.pennylane.liealg.horizontal_cartan_subalgebra` returns some additional information, which we will
not use here.

We now have the Cartan decomposition $\\mathfrak{g} = \\mathfrak{k} \\oplus \\tilde{\\mathfrak{m}} \\oplus \\mathfrak{h}$
and with that all the necessary ingredients for the KAK decomposition.

## Variational KhK decomposition

The KAK decomposition is not constructive in the sense that it proves that there exists such a decomposition, but there is no general way of obtaining
it. In particular, there are no linear algebra subroutines implemented in `numpy` or `scipy` that just compute it for us.
Here, we follow the construction of [^Kökcü] for the special case of $H$ being in the horizontal space and the decomposition
simplifying to $H = K^\\dagger h K$.

The authors propose to find a local extremum of the cost function

where $\\langle \\cdot, \\cdot \\rangle$ is some inner product (in our case, the trace inner product $\\langle A, B \\rangle = \\text{tr}(A^\\dagger B)).$
This construction uses the operator $v = \\sum_j \\pi^j h_j \\in \\mathfrak{h}$
that is such that $e^{i t v}$ is dense in $e^{i \\mathcal{h}}.$
The latter means that for any $e^{i \\mathcal{h}}$ there is a $t \\in \\mathbb{R}$ such that $e^{i t v}$ approximates it.
Let us construct it. To numerically avoid very large vectors, we take $\\pi (\\text{mod} 2),$ which preserves the dense property of $v$.

This procedure has the advantage that we can use an already decomposed ansatz

for the vertical unitary.

Now we just have to define the cost function and find an extremum.
In this case, we are going to use gradient descent to minimize the cost function to a minimum.
We are going to use `jax` and `optax` and write some boilerplate for the optimization procedure.

We can now implement the cost function and find a minimum via gradient descent.

This gives us the optimal values of the parameters $\\theta\_\\text{opt}$ of $K(\\theta\_\\text{opt}) =: K_c.$

The special element $h_0$ from the Cartan subalgebra $\\mathfrak{h}$ is given by
rotating the Hamiltonian by the critical $K_c,$

The fact that $K_c^\\dagger H K_c \\in \\mathfrak{h}$ is crucial for this decomposition to be valid and meaningful.
Otherwise, $h_0$ could be anything and we arrive back at the original problem of decomposing $e^{-i t h_0}$.
Here we know that $h_0$ is composed of elements of an Abelian Lie algebra $\\mathfrak{h}$, such that we can
trivially decompose its unitary as

Overall, this gives us the KhK decomposition of $H,$

This trivially reproduces the original Hamiltonian.

We can now check if the Hamiltonian evolution is reproduced correctly.

Indeed we find that the KAK decomposition that we found reproduces the unitary evolution operator.
Note that this is valid for arbitrary $t,$ such that the Hamiltonian simulation operator has a fixed depth.

```
In the case of Pauli words, we could make use of the well-known commutation relations of Pauli operators and treat the whole calculation semi-analytically
(as is done in [^Kökcü]).
Here, we have chosen the full $2^n$ Hilbert space representation of the involved operators as this is actually faster for the chosen size $n=4$.

More generally, we can use the adjoint identity introdcued in our [g-sim demo](demos/tutorial_liesim) and perform all computations in the


$S^y_\text{total} = \sum_{j=1}^n Y_j$ and $S^z_\text{total} = \sum_{j=1}^n Z_j$ make up $\mathfrak{su}(2)$ of dimension $3$, but are embedded
```

We see the expected behavior of Suzuki–Trotter product formulas getting worse with an increase in time
while the KAK error is constant zero.

The KAK decomposition is particularly well-suited for smaller systems as the circuit depth is equal to the
dimension of the subspaces, in particular $2 |\\mathfrak{k}| + |\\mathfrak{h}|.$ Note, however,
that these dimensions typically scale exponentially in the system size.

## References

```
Efekan Kökcü, Thomas Steckmann, Yan Wang, J. K. Freericks, Eugene F. Dumitrescu, Alexander F. Kemper
"Fixed Depth Hamiltonian Simulation via Cartan Decomposition"
`arXiv:2104.00728 <https://arxiv.org/abs/2104.00728>`__, 2021.


Moody T. Chu
"Lax dynamics for Cartan decomposition with applications to Hamiltonian simulation"
`doi:10.1093/imanum/drad018 <https://doi.org/10.1093/imanum/drad018>`__, `preprint PDF <https://mtchu.math.ncsu.edu/Research/Papers/Cartan_02.pdf>`__ 2024.
```
