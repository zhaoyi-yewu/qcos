<!-- 由 demo2md.py 从 tutorial_unitary_designs/demo.py 转换 -->

Now we define our function and compute the average over the dodecahedron:

This is exactly the value we expect. What happens if we try to do this using
only a 3-design, the cube?

The first 8 points of the dodecahedron are a cube

This clearly differs from the true value. We need a design with $t=4$
or better in order to compute this average, and when such a design is
available, we may save significant computational time.

Unitary designs
^^^^^^^^^^^^^^^

We've learned now that spherical designs are sets of evenly-spaced points, and
saw how they can be used as a shortcut to evaluate the average of a
polynomial up to a given degree $t.$ However, there was nothing quantum
about this; there weren't even any complex numbers involved. A *unitary
design* extends this concept from evenly-distributed points to
evenly-distributed unitaries. More formally, instead of averaging polynomials
over spheres, we consider polynomials that are functions of the entries of
unitary matrices [^Dankert], [^Gross].

```
Let $P_{t,t}(U)$ be a polynomial with homogeneous degree at most $t$ in
$d$ variables in the entries of a unitary matrix $U,$ and degree
$t$ in the complex conjugates of those entries. A unitary
$t$-design is a set of $K$ unitaries $\{U_k\}$ such that


    \frac{1}{K} \sum_{k=1}^{K} P_{t,t}(U_k) = \int_{\mathcal{U}(d)}
    P_{t,t} (U) d\mu(U)
```

We stress again that this expression is **exact**. The unitaries in a unitary
design are a representative set of points that are "evenly spaced" across the
unitary group. With just a subset of the full group, we can evaluate complex
expressions that would be otherwise intractable.

A surprising result about unitary designs is that they exist for all possible
combinations of $t$ and $d$ [^Roy]. There are some known lower
bounds for the number of unitaries required; for example, a 2-design in
dimension $d$ has at least $d^4 - 2d^2 + 2$ elements [^Gross],
[^Roy]. However, actually finding the sets (and in particular, finding ones
with minimal size), is a challenging problem [^Bannai], though very recently
some constructions have been put forward [^Nakata].

```
Applying the elements of a unitary design to a fixed pure state produces a

These are much like spherical designs, but they live in a complex vector
space. If you've ever studied the characterization of quantum systems, you


   The vectors of the simplest SIC-POVM in dimension 2, plotted on a Bloch sphere.
```

## Unitary $t$-designs in action

Unitary designs come into play in applications that require randomization, or
sampling of random unitaries—essentially, they can be used as a stand-in for
the Haar measure. The way in which the unitaries are used in the application may
place restrictions on the value of $t$ that is required; arguably the most
common is the unitary 2-design.

While in general unitary designs are hard to construct, there are well known
results for unitary 1-, 2-, and 3-designs based on familiar objects in quantum
computing. Before we see what those are, let's explore an important use case.

Average fidelity
^^^^^^^^^^^^^^^^
A key application of unitary 2-designs is benchmarking quantum
operations. Suppose we have a noisy quantum channel $\\Lambda$ that should
perform something close to the unitary operation $V.$ What can we say
about the performance of this channel?

One metric of interest is the *fidelity*. Consider the state $|0\\rangle.$
In an ideal case, we apply $V$ and obtain $V|0\\rangle.$ But applying the
channel $\\Lambda$ gives us something a little different. Since it's noisy,
we must consider the state as a density matrix. The action of $\\Lambda$ on
our starting state is $\\Lambda(|0\\rangle \\langle 0|).$ If $\\Lambda$
was perfect, then $\\Lambda(|0\\rangle \\langle 0|) = V|0\\rangle \\langle
0|V^\\dagger$, and the fidelity is

```
F(\Lambda, V) = \langle 0 | V^\dagger \cdot \Lambda(|0\rangle \langle 0|) \cdot V|0\rangle = 1.
```

In reality, $\\Lambda$ is not going to implement $V$ perfectly, and
$F < 1.$ More importantly though, all we've computed so far is the fidelity when
the initial state is $|0\\rangle.$ What if the initial state is something
different? What is the fidelity *on average*?

To compute an average fidelity, we must do so with respect to the full set
of Haar-random states. We usually generate random states by applying a
Haar-random unitary $U$ to $|0\\rangle.$ Thus to compute the average
over all such $U$ we must evaluate

```
\bar{F}(\Lambda, V) = \int_{\mathcal{U}} d\mu(U) \langle 0 | U^\dagger V^\dagger \Lambda(U |0\rangle \langle 0| U^\dagger) V U |0\rangle.
```

This is known as *twirling* the channel $\\Lambda.$ Computing the average
fidelity in this way would be a nightmare—we'd have to compute the fidelity
with respect to an infinite number of states!

However, consider the expression in the integral above. We have an inner product
involving two instances of $U,$ and two instances of
$U^\\dagger.$ This means that the expression is a polynomial of degree 2 in
both the elements of $U$ and its complex conjugates—this matches exactly
the definition of a unitary 2-design. This means that if we can find a set of
$K$ unitaries that form a 2-design, we can compute the average fidelity
using only a finite set of initial states:

```
\frac{1}{K} \sum_{j=1}^K \langle 0 | U_j^\dagger V^\dagger \Lambda(U_j |0\rangle \langle 0|
U_j^\dagger) V^\dagger U_j |0\rangle = \int_{\mathcal{U}} d\mu(U) \langle 0
| U^\dagger V^\dagger \Lambda(U |0\rangle \langle 0| U^\dagger) V U |0\rangle
```

This is great, but a question remains: what is the representative set of unitaries?

The Clifford group
^^^^^^^^^^^^^^^^^^

A beautiful result in quantum computing is that some special groups you may
already be familiar with are unitary designs:

- the Pauli group forms a unitary 1-design, and
- the Clifford group forms a unitary 3-design.

By the definition of designs, this means the Clifford group is also a 1-
and 2-design.

The $n$-qubit Pauli group, $\\mathcal{P}(n),$ is the set of all tensor
products of Pauli operations $X$, $Y$, $Z,$ and $I.$ The
$n$-qubit Clifford group, $\\mathcal{C}(n),$ is the *normalizer* of the
Pauli group. In simpler terms, the Clifford group is the set of operations that
send Paulis to Paulis (up to a phase) under conjugation i.e.,

C P C^\\dagger = \\pm P^\\prime, \\quad \\forall P, P^\\prime \\in \\mathcal{P}(n), \\quad C \\in \\mathcal{C}(n).

The Clifford group has some profoundly interesting properties and countless uses
across quantum computing, from circuit compilation to error correcting
codes. For a single qubit, the group is built from just two operations. One is
the Hadamard:

H X H^\\dagger = Z, \\quad H Y H^\\dagger = -Y, \\quad H Z H^\\dagger = X.

This clearly maps Paulis to Paulis (up to a phase). The other is the phase gate $S:$

S X S^\\dagger = Y, \\quad S Y S^\\dagger = -X, \\quad S Z S^\\dagger = Z.

If both $H$ and $S$ map Paulis to Paulis, then products of them do
as well. In group theory terms, the single-qubit Clifford group is
generated by $H$ and $S.$ For example, consider the action of
$HS:$

(HS) X (HS)^\\dagger = -Y, \\quad (HS) Y (HS)^\\dagger = -Z, \\quad (HS) Z (HS)^\\dagger = X.

Since $Y = iXZ,$ it is enough to specify Clifford operations by how they
act on $X$ and $Z.$ For a particular Clifford, there are 6 possible
ways it can transform $X$, namely $\\pm X, \\pm Y,$ or $\\pm Z.$ Once
that is determined, there are four remaining options for the transformation of
$Z,$ leading to 24 elements total.

It takes some work, but you can take combinations of $H$ and $S$
and evaluate their action on $X$ and $Z$ (or look at their matrix
representations) until you find all 24 unique elements. The results of
this endeavour are expressed below as strings:

To see for yourself how this set of unitaries is evenly distributed, try
applying each of the Cliffords to the initial state $|0\\rangle,$ and
plot the resulting states on the Bloch sphere. You'll find they are
symmetric and evenly spaced; in fact, they are all eigenstates of $X,$
$Y,$ and $Z.$ Furthermore, under the full group action, the result
is balanced in the sense that each eigenstate is obtained the same number of
times.

The multi-qubit Clifford group can also be
specified by only a small set of generators (in fact, only one more
than is needed for the single-qubit case). Together, $H$, $S,$ and
CNOT (on every possible qubit or pair of qubits) generate the $n$-qubit
group. Be careful though—the size of the group increases exponentially. The
2-qubit group alone has 11520 elements! The size can be worked out in a manner
analogous to that we used above in the single qubit case: by looking at the
combinatorics of the possible ways the gates can map Paulis with only
$X$ and $Z$ to other Paulis.

An experiment
^^^^^^^^^^^^^
The whole idea of unitary designs may sound too good to be true. Can we
*really* compute the exact average fidelity using just 24 operations? In this
section, we put them to the test: we'll compute the average fidelity of an
operation first with experiments using a large but finite amount of Haar-random
unitaries, and then again with only the Clifford group.

Let's set up a noisy quantum channel. To keep things simple, assume it
consists of applying :class:`~.pennylane.SX`, the square-root of
$X$ gate, followed by a few different types of noise. First, write a
quantum function for our ideal experiment:

Next, we apply some noise. We do so by making use of a relatively new feature
in PennyLane called :mod:`quantum function transforms <pennylane.transforms>`. Such transforms work by
modifying the underlying, low-level quantum tapes which queue the quantum
operations. Suppose the noisy channel is composed of the following:

Let's create a transform that applies this noise to any quantum function
*after* the original operations, but before the measurements. We use the
convenient :func:`~.pennylane.transform` decorator:

We can now apply this transform to create a noisy version of our ideal
quantum function:

The strengths of various types of noise

The last part of the experiment involves applying a random unitary matrix
before all the operations, and its inverse right before the measurements. We
can write another transform here to streamline this process:

Finally, in order to perform a comparison, we need a function to compute the
`fidelity <https://en.wikipedia.org/wiki/Fidelity_of_quantum_states>`\_\_
compared to the ideal operation.

Let's now compute the average fidelity, averaging over 50000 Haar-random unitaries:

Now let's repeat the procedure using only Clifford group elements. First, we
write a quantum function that performs a Clifford operation (or its inverse)
based on its string representation.

Next, we write a transform that applies a Clifford in the context of the full
experiment, i.e., apply the Clifford, then the operations, followed by the
inverse of the Clifford.

You may have noticed this transform has exactly the same form as
`conjugate_with_unitary` from above. Only the input type has changed, since
the application of Cliffords here is specified by their string representation.

It's now time to run the experiments:

Let's see how our results compare to the earlier simulation:

Incredible 🤯 🤯 🤯 We were able to compute the average fidelity using only
24 experiments. Furthermore, the mean fidelity obtained from the Clifford
experiments is **exact**; even with 50000 Haar-random experiments, we see
deviations starting a few decimal places in. Consider the resources that would
be saved if you were actually implementing this in a lab! It's not hard to see
why the Clifford group plays such an important role in characterization
procedures.

## Conclusion

In this demo, we've barely scratched the surface of designs and their
applications in quantum computing. While benchmarking is a key application
area, there are many others. The Pauli group as a unitary 1-design has
applications in the construction of private quantum channels [^PQC].
*Approximate* unitary $t$-designs (where the equality in the definition
is replaced by approximately equal up to some finite precision) are also of
interest, as there ways to construct them that are more efficient than those
of exact designs [^Dankert]. In particular, it has been shown that
approximate complex projective 4-designs have applications to the state
discrimination problem [^Ambainis].

Furthermore, unitary designs are not the only designs that you'll encounter
in quantum computing. The familiar Hadamard gate is just a 2-dimensional
example of a broader family of *Hadamard designs*, on which there has been
extensive research [^Seberry]. Some sets of `mutually orthogonal Latin squares <https://en.wikipedia.org/wiki/Mutually_orthogonal_Latin_squares>`\_\_
have a direct correspondence with mutually unbiased bases, which are optimal
quantum measurements [^Gaeta], as well as complex projective designs; and Latin
squares themselves have direct correspondence with affine and projective
planes, bringing us full circle back to the Fano plane from which we began.

![](/_static/demonstration_assets/unitary_designs/affine-latin.svg)

An affine plane, Hadamard matrix, and a depiction of mutually orthogonal Latin squares.

## References

```
C. J. Colbourn and J. H. Dinitz (2006) *Handbook of Combinatorial Designs,
Second Edition*.  Chapman & Hall/CRC.
```

P. Delsarte, J.M. Goethals, J.J. Seidel (1977) *Spherical Codes and Designs*. Geometriae
Dedicata 6 363-388.

R. H. Hardin and N. J. A. Sloane (1992) *New spherical 4-designs*. Discrete
Mathematics, 106-107 (255-264). `(PDF)    <https://www.sciencedirect.com/science/article/pii/0012365X9290552Q>`\_\_.

A. Ambainis and J. Emerson (2007) \*Quantum t-designs: t-wise independence

Computational Complexity 129-140.
`(arXiv) <https://arxiv.org/abs/quant-ph/0701126>`\_\_.

A. Klappenecker and M. Roetteler (2005) *Mutually unbiased bases, spherical
designs, and frames.* Proceedings of SPIE Vol. 5914.

C. Dankert, R. Cleve, J. Emerson, and E. Levine (2009) *Exact and
Approximate Unitary 2-Designs: Constructions and Applications.* Phys. Rev. A 80, 012304.
`(arXiv) <https://arxiv.org/abs/quant-ph/0606161>`\_\_.

C. Dankert (2005) *Efficient Simulation of Random Quantum States and
Operators.* MSc Thesis, University of Waterloo. `(arXiv)    <https://arxiv.org/abs/quant-ph/0512217>`\_\_.

D. Gross, K. Audenaert, and J. Eisert (2007) \*Evenly distributed unitaries:

`(arXiv) <https://arxiv.org/abs/quant-ph/0611002>`\_\_.

A. Roy and A. J. Scott (2009) *Unitary designs and codes*. Des. Codes Cryptogr. 53 13-31.
`(arXiv) <https://arxiv.org/abs/0809.3813>`\_\_.

E. Bannai, M. Nakahara, D. Zhao, and Y. Zhu (2019) \*On the explicit constructions of

`(arXiv) <https://arxiv.org/abs/1906.04583>`\_\_.

Y. Nakata et al. (2021) \*Quantum circuits for exact unitary t-designs and

<https://arxiv.org/abs/2102.12617>\`\_\_.

A. Ambainis, M. Mosca, A. Tapp, and R. de Wolf (2000) *Private Quantum Channels*. Proc.
41st FOCS, 547-553. `(PDF) <https://homepages.cwi.nl/~rdewolf/publ/qc/AMTW00.pdf>`\_\_.

J. Seberry and M. Yamada (1992) *Hadamard matrices, sequences, and block
designs.* Contemporary Design Theory – A Collection of Surveys
(D. J. Stinson and J. Dinitz, Eds.), John Wiley and Sons, 431-560.
`(PDF) <http://mathscinet.ru/files/YamadaSeberry1992.pdf>`\_\_.

M. Gaeta, O. Di Matteo, A. B. Klimov, and H. de Guise (2014) \*Discrete phase-space

`(arXiv) <https://arxiv.org/abs/1408.6742>`\_\_.
