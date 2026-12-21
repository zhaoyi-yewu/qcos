<!-- 由 demo2md.py 从 tutorial_haar_measure/demo.py 转换 -->

In order to plot these on the Bloch sphere, we'll need to do one more
step, and convert the quantum states into Bloch vectors.

With this done, let's find out where our "uniformly random" states ended up:

You can see from this plot that even though our parameters were sampled from a
uniform distribution, there is a noticeable amount of clustering around the poles
of the sphere. Despite the input parameters being uniform, the output is very
much *not* uniform. Just like the regular sphere, the measure is larger near
the equator, and if we just sample uniformly, we won't end up populating that
area as much. To take that into account we will need to sample from the proper
Haar measure, and weight the different parameters appropriately.

For a single qubit, the Haar measure looks much like the case of a sphere,
minus the radial component. Intuitively, all qubit state vectors have length
1, so it makes sense that this wouldn't play a role here. The parameter that
we will have to weight differently is $\\theta,$ and in fact the
adjustment in measure is identical to that we had to do with the polar axis of
the sphere, i.e., $\\sin \\theta.$ In order to sample the $\\theta$
uniformly at random in this context, we must sample from the distribution
$\\hbox{Pr}(\\theta) = \\sin \\theta.$ We can accomplish this by setting up
a custom probability distribution with
`rv_continuous <https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.rv_continuous.html#scipy.stats.rv_continuous>`\_\_
in `scipy`.

We see that when we use the correct measure, our qubit states are now
much better distributed over the sphere. Putting this information together,
we can now write the explicit form for the single-qubit Haar measure:

d\\mu_2 = \\sin \\theta d\\theta \\cdot d\\omega \\cdot d\\phi.

Show me more math!

```

While we can easily visualize the single-qubit case, this is no longer
possible when we increase the number of qubits. Regardless, we can still
obtain a mathematical expression for the Haar measure in arbitrary
dimensions. In the previous section, we expressed the Haar measure in terms of
a set of parameters that can be used to specify the unitary group
$U(2).$ Such a parametrization is not unique, and in fact there are
multiple ways to *factorize*, or decompose an $N$-dimensional unitary
operation into a set of parameters.

Many of these parametrizations come to us from the study of photonics.  Here,
arbitrary operations are broken down into elementary operations involving only
a few parameters which correspond directly to parameters of the physical
apparatus used to implement them (beamsplitters and phase shifts). Rather than
qubits, such operations act on modes, or *qumodes*. They are expressed as
elements of the $N$-dimensional `special unitary group
<https://en.wikipedia.org/wiki/Special_unitary_group>`__. This group, written
as $SU(N),$ is the continuous group consisting of all $N \times N$
unitary operations with determinant 1 (essentially like $U(N),$ minus
a potential global phase).


    Elements of $SU(N)$ and $U(N)$ can still be considered as
    multi-qubit operations in the cases where $N$ is a power of 2, but

    operations. (In PennyLane, this can be done by feeding the unitaries to


   If you haven't had many opportunities to work in terms of qumodes, the
   `Strawberry Fields documentation
   <https://strawberryfields.ai/photonics/concepts/photonics.html>`__ is a


For example, we saw already above that for $N=2,$ we can write


   U(\phi, \theta, \omega) = \begin{pmatrix} e^{-i(\phi + \omega)/2}
                       \cos(\theta/2) & -e^{i(\phi - \omega)/2} \sin(\theta/2)
                       \\ e^{-i(\phi - \omega)/2} \sin(\theta/2) & e^{i(\phi +
                       \omega)/2} \cos(\theta/2) \end{pmatrix}.


This unitary can be factorized as follows: 


   U(\phi, \theta, \omega) =
       \begin{pmatrix}
         e^{-i\omega/2} & 0 \\ 0 & e^{i\omega/2}
       \end{pmatrix}
       \begin{pmatrix}
         \cos(\theta/2) & -\sin(\theta/2) \\ \sin(\theta/2) & \cos(\theta/2)
       \end{pmatrix}
      \begin{pmatrix}
         e^{-i\phi/2} & 0 \\ 0 & e^{i\phi/2}
       \end{pmatrix}

The middle operation is a beamsplitter; the other two operations are phase
shifts.  We saw earlier that for $N=2,$ $d\mu_2 = \sin\theta
d\theta d\omega d\phi$---note how the parameter in the beamsplitter
contributes to the measure in a different way than those of the phase
shifts. As mentioned above, for larger values of $N$ there are multiple
ways to decompose the unitary. Such decompositions rewrite elements in
$SU(N)$ acting on $N$ modes as a sequence of operations acting
only on 2 modes, $SU(2),$ and single-mode phase shifts.  Shown below are
three examples [^deGuise2018], [^Clements2016], [^Reck1994]:

![](/_static/demonstration_assets/haar_measure/unitaries.png)

In these graphics, every wire is a different mode. Every box represents an
operation on one or more modes, and the number in the box indicates the number
of parameters.  The boxes containing a ``1`` are simply phase shifts on
individual modes. The blocks containing a ``3`` are $SU(2)$ transforms
with 3 parameters, such as the $U(\phi, \theta, \omega)$ above. Those
containing a ``2`` are $SU(2)$ transforms on pairs of modes with 2
parameters, similar to the 3-parameter ones but with $\omega = \phi.$

Although the decompositions all produce the same set of operations, their
structure and parametrization may have consequences in practice.  The first [^deGuise2018]
has a particularly convenient form that leads to a recursive definition
of the Haar measure. The decomposition is formulated recursively such that an
$SU(N)$ operation can be implemented by sandwiching an $SU(2)$
transformation between two $SU(N-1)$ transformations, like so:

|

![](/_static/demonstration_assets/haar_measure/sun.svg)

|

The Haar measure is then constructed recursively as a product of 3
terms. The first term depends on the parameters in the first $SU(N-1)$
transformation; the second depends on the parameters in the lone $SU(2)$
transformation; and the third term depends on the parameters in the other
$SU(N-1)$ transformation.

$SU(2)$ is the "base case" of the recursion—we simply have the Haar measure
as expressed above.

|

![](/_static/demonstration_assets/haar_measure/su2_haar.svg)

|

Moving on up, we can write elements of $SU(3)$ as a sequence of three
$SU(2)$ transformations. The Haar measure $d\mu_3$ then consists
of two copies of $d\mu_2,$ with an extra term in between to take into
account the middle transformation.

|

![](/_static/demonstration_assets/haar_measure/su3_haar.svg)

|

For $SU(4)$ and upwards, the form changes slightly, but still follows
the pattern of two copies of $d\mu_{N-1}$ with a term in between.

|

![](/_static/demonstration_assets/haar_measure/su4_premerge.svg)

|

For larger systems, however, the recursive composition allows for some of the
$SU(2)$ transformations on the lower modes to be grouped. We can take
advantage of this and aggregate some of the parameters:

|

![](/_static/demonstration_assets/haar_measure/su4_triangle_merge.svg)

|

This leads to one copy of $d\mu_{N-1},$ which we'll denote as
$d\mu_{N-1}^\prime,$ containing only a portion of the full set of terms
(as detailed in [^deGuise2018], this is called a *coset measure*).

|

![](/_static/demonstration_assets/haar_measure/su4_haar.svg)

|

Putting everything together, we have that


   d\mu_N = d\mu_{N-1}^\prime \times \sin \theta_{N-1}
   \sin^{2(N-2)}\left(\frac{\theta_{N-1}}{2}\right) d\theta_{N-1} d\omega_{N-1} \times d\mu_{N-1}

The middle portion depends on the value of $N,$ and the parameters
$\theta_{N-1}$ and $\omega_{N-1}$ contained in the $(N-1)$'th
$SU(N)$ transformation. This is thus a convenient, systematic way to
construct the $N$-dimensional Haar measure for the unitary group. As a
final note, even though unitaries can be parametrized in different ways, the
underlying Haar measure is *unique*. This is a consequence of it being an
invariant measure, as will be shown later.

Haar-random matrices from the $QR$ decomposition
```

Nice-looking math aside, sometimes you just need to generate a large number of
high-dimensional Haar-random matrices. It would be very cumbersome to sample
and keep track of the distributions of so many parameters; furthermore, the
measure above requires you to parametrize your operations in a fixed way.
There is a much quicker way to perform the sampling by taking a (slightly
modified) `QR decomposition <https://en.wikipedia.org/wiki/QR_decomposition>`\_\_ of complex-valued
matrices. This algorithm is detailed in [^Mezzadri2006], and consists of the
following steps:

1. Generate an $N \\times N$ matrix $Z$ with complex numbers $a+bi$

   (this is sampling from the distribution known as the *Ginibre ensemble*).

1. Compute a QR decomposition $Z = QR.$

1. Compute the diagonal matrix $\\Lambda = \\hbox{diag}(R\_{ii}/|R\_{ii}|).$

1. Compute $Q^\\prime = Q \\Lambda,$ which will be Haar-random.

Let's check that this method actually generates Haar-random unitaries
by trying it out for $N=2$ and plotting on the Bloch sphere.

As expected, we find our qubit states are distributed uniformly over the
sphere. This particular method is what's implemented in packages like
`scipy`'s `unitary_group <https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.unitary_group.html>`\_\_
function.

Now, it's clear that this method works, but it is also important to
understand *why* it works. Step 1 is fairly straightforward—the base of our
samples is a matrix full of complex values chosen from a typical
distribution. This isn't enough by itself, since unitary matrices also
have constraints—their rows and columns must be orthonormal.
These constraints are where step 2 comes in—the outcome of a generic
QR decomposition consists of an *orthonormal* matrix $Q,$ and and upper
triangular matrix $R.$ Since our original matrix was complex-valued, we end
up with a $Q$ that is in fact already unitary. But why not stop there? Why
do we then perform steps 3 and 4?

Steps 3 and 4 are needed because, while the QR decomposition yields a unitary,
it is not a unitary that is properly Haar-random. In [^Mezzadri2006], it is
explained that a uniform distribution over unitary matrices should also yield
a uniform distribution over the *eigenvalues* of those matrices, i.e., every
eigenvalue should be equally likely. Just using the QR decomposition out of
the box produces an *uneven* distribution of eigenvalues of the unitaries!
This discrepancy stems from the fact that the QR decomposition is not unique.
We can take any unitary diagonal matrix $\\Lambda,$ and re-express the decomposition
as $QR = Q\\Lambda \\Lambda^\\dagger R = Q^\\prime R^\\prime.$ Step 3 removes this
redundancy by fixing a $\\Lambda$ that depends on $R,$ leading to a unique
value of $Q^\\prime = Q \\Lambda,$ and a uniform distribution of eigenvalues.

Use the `qr_haar` function above to generate random unitaries and construct
a distribution of their eigenvalues. Then, comment out the lines for steps 3 and
4 and do the same—you'll find that the distribution is no longer uniform.
Check out reference [^Mezzadri2006] for additional details and examples.
