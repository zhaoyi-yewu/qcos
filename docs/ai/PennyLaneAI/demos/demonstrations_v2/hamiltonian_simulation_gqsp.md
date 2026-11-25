<!-- 由 demo2md.py 从 hamiltonian_simulation_gqsp/demo.py 转换 -->

How to do Hamiltonian simulation with GQSP in PennyLane

```
This demo assumes familiarity with block encoding, qubitization, and quantum signal

[introduction to qubitization](demos/tutorial_qubitization) and
[QSVT in practice](demos/tutorial_apply_qsvt) demos are good starting points.
```

Generalized Quantum Signal Processing (GQSP), introduced by Motlagh and Wiebe [^motlagh],
applies an arbitrary complex polynomial $P$ of a unitary $U$ using a single extra
control qubit. Its flagship application is **Hamiltonian simulation**, which is mainly concerned
with implementing the time-evolution operator $e^{-iHt}$.

Hamiltonian simulation is the original motivation for quantum signal processing, and GQSP is a
modern variant of it. For GQSP, a single ancilla qubit and one complex polynomial of the
qubitization walk $W$ (the block encoding of $H$) are enough; the complex target is
applied directly, with no need to build its real and imaginary parts separately as ordinary QSP
requires. This keeps the angle-finding step simple while still reaching $e^{-iHt}$ with a
query cost that grows
favourably in the evolution time and the target accuracy.

PennyLane provides :class:`~pennylane.GQSP` as a runnable circuit primitive and a resource-estimation demo
([Resource estimation for Hamiltonian simulation with GQSP](demos/tutorial_estimator_hamiltonian_simulation_gqsp)
), which counts gates for cost analysis. This demo is the **executable
counterpart**. We will build and run the GQSP circuit and verify $e^{-iHt}$ against
`scipy.linalg.expm`, spelling out the recipe end to end.

By the end of this demo, you will be able to carry out a
[qubitization](demos/tutorial_qubitization) walk for a Pauli Hamiltonian,
derive the GQSP polynomial for $e^{-iHt}$ from the Jacobi-Anger expansion, run
:class:`~pennylane.GQSP` and recover the evolution, and confirm that the error converges with the
truncation order, all with PennyLane. The three pieces are:

1. **Block-encode** $H$ as a qubitization walk operator $W$ whose eigenvalues are

   ```
   e^{\pm i\arccos(E/\lambda)}
   ```

1. **Choose your target polynomial** $P$ so that $P(W) = e^{-iHt}$. Writing a walk

   ```
   P(e^{i\theta}) = e^{-i\lambda t\cos\theta} = e^{-iEt},
   ```

1. **Run** :class:`~pennylane.GQSP` with the angles from `qp.poly_to_angles(..., "GQSP")`, undo the
   Laurent shift, and read $e^{-iHt}$ from the top-left block.

## The Hamiltonian and the exact target

We will use a small two-qubit Heisenberg-type Hamiltonian. This is a convenient choice for this
demo since it is already a sum of Pauli terms (the form
:class:`~pennylane.Qubitization` block-encodes directly), its terms do not all commute (so $e^{-iHt}$
is non-trivial), and it is small enough that we can form the full matrix
$e^{-iHt}$ and compare against it directly. In general, though, the methods in this demo
work for any Pauli Hamiltonian. $\\lambda=\\sum_k|c_k|$ is the normalization used by the
qubitization walk.

## Step 1: The qubitization walk

`qp.Qubitization(H, control)` builds the Low and Chuang [^low]
[qubitization](demos/tutorial_qubitization) walk operator

```
W = \text{Prep}^\dagger\,\text{Sel}\,\text{Prep}\,(2|0\rangle\langle 0| - I),
```

which applies a reflection about the control $|0\\rangle$ and then the block encoding of
$H/\\lambda$. Its eigenphases are

```
\pm\arccos(E/\lambda)
```

for each eigenvalue $E$ of $H$, so a walk eigenvalue $z = e^{i\\theta}$ satisfies
$\\cos\\theta = E/\\lambda$. The control register needs $\\lceil \\log_2 L \\rceil$ qubits
for $L$ Hamiltonian terms.

The printout below confirms this, since every $\\arccos(E/\\lambda)$ appears among the walk's
eigenphases. The walk also carries a few extra phases (here $0$ and $\\pi$) coming
from the complementary subspace where the control ancillas are not $|0\\rangle$. These
encode no information about $H$ and are projected out when we read off the top-left block
in Step 3.

## Step 2: The Jacobi-Anger polynomial

We need a polynomial $P$ with $P(e^{i\\theta}) = e^{-i\\lambda t\\cos\\theta}$. The
Jacobi-Anger expansion provides exactly this, as the Laurent series in $z=e^{i\\theta}$:

```
e^{-i a\cos\theta} = \sum_{k=-\infty}^{\infty} (-i)^k J_k(a)\, e^{ik\theta},
\qquad a = \lambda t,
```

with $J_k$ being the Bessel functions of the first kind. The series converges
super-exponentially once $K \\gtrsim a$, so we truncate at $|k|\\le K$, where
$K$ is the **truncation order** (the highest power of $z$ we keep).

Two practical points that the GQSP machinery requires:

- :func:`~pennylane.poly_to_angles` needs a polynomial in **non-negative** powers, so we shift the
  Laurent series by $z^{K}$ (we undo this shift in the circuit later).
- :func:`~pennylane.poly_to_angles` also requires $|P(e^{i\\theta})|\\le 1$, so we rescale the
  coefficients by a constant $s\<1$ (and divide it back out at the end).

## Step 3: Run :class:`~pennylane.GQSP` and recover $e^{-iHt}$

`qp.GQSP(U, angles, control)` applies the single polynomial $P(U)$ with `angles`
from `qp.poly_to_angles(poly, "GQSP")`. Recall how we built that polynomial in Step 2. The
truncated Jacobi-Anger series already approximates $e^{-iHt}$ on the walk eigenvalues, and
we made two changes to it: multiplying by $z^{K}$ to remove the negative powers, and
scaling by $s$ to enforce $|P|\\le 1$. So, the coefficients in `poly` are those of
$P(z) = s, z^{K}, [\\text{Jacobi-Anger series}]$, and GQSP applies this single polynomial
of $W$ in one step, giving

```
P(W) \approx s\, W^{K}\, e^{-iHt}.
```

The $s$ and $W^{K}$ terms are not separate circuits we multiply on afterwards. They
are the two corrections already baked into the polynomial, which we now simply undo. We cancel the
$W^{K}$ factor by applying the **adjoint walk** $W^\\dagger$ a total of $K$
times after the GQSP block, and we divide out $s$ at read-out. The evolution then sits in
the all-ancilla-zero block (the top-left $\\dim\\times\\dim$ corner), up to a global phase.

## Convergence

The truncation error falls super-exponentially with the order $K$ once
$K\\gtrsim \\lambda t$, which is the hallmark of the Jacobi-Anger approach. We plot the
2-norm distance to the exact evolution against $K$.

**Figure: GQSP error convergence.** Spectral-norm distance between the GQSP evolution and the
exact $e^{-iHt}$, versus the Jacobi-Anger order $K$, for three evolution
times $\\lambda t = 1, 3, 5$. Each curve falls super-exponentially once $K$ exceeds
its $\\lambda t$, then floors at machine precision; larger $\\lambda t$ needs a larger
$K$ to reach the same accuracy.

## Discussion and conclusion

Running :class:`~pennylane.GQSP` on the qubitization walk reproduced $e^{-iHt}$ to within
$\\sim 10^{-8}$ at truncation order $K=8$ (a polynomial of degree $2K=16$),
matching `scipy.linalg.expm` to machine precision. Because of the fast Bessel decay seen in the
convergence plot, useful accuracy needs only a truncation order
$K = \\mathcal{O}(\\lambda t + \\log(1/\\varepsilon))$, where $\\varepsilon$ is the target
error. In other words, the number of walk applications grows only mildly as the accuracy is
tightened.

There are two practical things to keep in mind:

- **One control qubit, one polynomial.** GQSP needs a single ancilla and a single complex
  polynomial, applied directly rather than as separate real and imaginary parts, which is what
  makes its angle synthesis simpler and more stable than ordinary QSP for this task.
- **Where the cost lives.** The accuracy knob is the truncation order $K$; the polynomial
  GQSP applies has degree $2K$, so the circuit uses $2K$ applications of the walk
  $W$ (plus $K$ adjoint-walk applications to undo the $z^{K}$ shift). The depth
  therefore grows quickly with $K$. The
  [resource-estimation demo](demos/tutorial_estimator_hamiltonian_simulation_gqsp)
  is a good reference to explore this cost.

In practice, this makes GQSP a natural choice when you need an accurate $e^{-iHt}$ over a
longer evolution time $t$. The super-exponential convergence means the order $K$
(and hence the number of walk applications) grows only mildly as you tighten the error, so the
cost stays close to the $\\lambda t$ set by the evolution itself. This points to an
accuracy-versus-resource trade-off rather than one method dominating: GQSP (and block-encoding
methods generally) reach high accuracy with a query count that grows only mildly as the error
shrinks, while product-formula (Trotter) approaches are often cheaper in qubit and gate counts
for a coarse target but need rapidly more steps to reach the same accuracy. Within the
block-encoding / quantum-signal-processing family, GQSP's particular appeal is economy of
ancillas, since a single control qubit carries one complex polynomial applied directly, instead of
building the polynomial's real and imaginary parts separately as ordinary QSP must.

Now it is your turn: swap in your own Pauli Hamiltonian, pick an evolution time, and run the same
recipe to obtain $e^{-iHt}$. To dig deeper into the building blocks, see the
[introduction to qubitization](demos/tutorial_qubitization),
[QSVT in practice](demos/tutorial_apply_qsvt), and the
[resource-estimation demo](demos/tutorial_estimator_hamiltonian_simulation_gqsp).

## References
