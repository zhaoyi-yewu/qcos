<!-- 由 demo2md.py 从 function_fitting_qsp/demo.py 转换 -->

Function Fitting using Quantum Signal Processing

Introduction

```

This demo is inspired by the paper `‘A Grand Unification of Quantum
Algorithms’ <https://arxiv.org/abs/2105.02859>`__. This
paper is centered around the Quantum Singular Value Transform (QSVT)
protocol and how it provides a single framework to generalize some of
the most famous quantum algorithms like Shor’s factoring algorithm, Grover search,
and more.

The QSVT is a method to apply polynomial transformations to the singular
values of *any matrix*. This is powerful
because from polynomial transformations we can generate arbitrary function
transformations using Taylor approximations. The QSVT protocol is an
extension of the more constrained Quantum Signal Processing (QSP)
protocol which presents a method for polynomial transformation of matrix
entries in a single-qubit unitary operator. The QSVT protocol is sophisticated,
but the idea at its core
is quite simple. By studying QSP, we get a relatively simpler path to explore
this idea at the foundation of QSVT.

In this demo, we explore the QSP protocol and how it can be used
for curve fitting. We show how you can fit polynomials, as illustrated in
the animation below.

![](../_static/demonstration_assets/function_fitting_qsp/trained_poly.gif)

This is a powerful tool that will ultimately allow us
to approximate any function on the interval $[-1, 1]$ that
satisfies certain constraints. Before we can dive into function fitting,
let’s develop some intuition. Consider the following single-qubit operator
parameterized by $a \in [-1, 1]:$


$\hat{W}(a)$ is called the *signal rotation operator* (SRO). Using
this operator, we can construct another operator which we call
*signal processing operator* (SPO),


The SPO is parameterized by a vector
$\vec{\phi} \in \mathbb{R}^{d+1},$ where $d$ is a free
parameter which represents the number of repeated applications of
$\hat{W}(a).$

The SPO $\hat{U}_{sp}$ alternates between applying the SRO $\hat{W}(a)$
and parameterized rotations around the z-axis. Let’s see what happens when we try to compute the
expectation value $\langle 0|\hat{U}_{sp}|0\rangle$ for the particular
case where $d = 2$ and $\vec{\phi} = (0, 0, 0)$ :


   \begin{align*}
   \langle 0 |\hat{U}_{sp}|0\rangle &= \langle 0 | \ \hat{R}_{z}(0) \prod_{k=1}^{2} \hat{W}(a) \hat{R}_{z}(0) \ |0\rangle \\
   \langle 0 |\hat{U}_{sp}|0\rangle &= \langle 0 | \hat{W}(a)^{2} |0\rangle \\
   \end{align*}


   \langle 0 |\hat{U}_{sp}|0\rangle = \langle 0 | \begin{bmatrix} a & i\sqrt{1 - a^{2}} \\ i\sqrt{1 - a^{2}} & a \end{bmatrix} \ \circ \ \begin{bmatrix} a & i\sqrt{1 - a^{2}} \\ i\sqrt{1 - a^{2}} & a \end{bmatrix} |0\rangle


   \langle 0|\hat{U}_{sp}|0\rangle = \langle 0| \begin{bmatrix} 2a^{2} - 1 & 2ai\sqrt{1 - a^{2}} \\ 2ai\sqrt{1 - a^{2}} & 2a^{2} - 1 \end{bmatrix} |0\rangle


Notice that this quantity is a polynomial in $a.$ Equivalently,
suppose we wanted to create a map $S: a \to 2a^2 - 1.$
This expectation value would give us the means to perform such a mapping.
This may seem oddly specific at first, but it turns out that
this process can be generalized for generating a mapping
$S: a \to \text{poly}(a).$ The following theorem shows us how:

Theorem: Quantum Signal Processing
$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$

Given a vector $\vec{\phi} \in \mathbb{R}^{d+1},$ there exist
complex polynomials $P(a)$ and $Q(a)$ such that the SPO,
$\hat{U}_{sp},$ can be expressed in matrix form as:


   \hat{U}_{sp} = \begin{bmatrix} P(a) & iQ(a)\sqrt{1 - a^{2}} \\ iQ^{*}(a)\sqrt{1 - a^{2}} & P^{*}(a) \end{bmatrix},

where $a \in [-1, 1]$ and the polynomials $P(a),$
$Q(a)$ satisfy the following constraints:

-  $deg(P) \leq d \ $ and $deg(Q) \leq d - 1,$
-  $P$ has parity $d$ mod 2 and $Q$ has parity,
   $d - 1$ mod 2
-  $|P|^{2} + (1 - a^{2})|Q|^{2} = 1.$


The third condition is actually quite restrictive because if we substitute $a = \pm 1,$
we get the result $|P^{2}(\pm 1)| = 1.$ Thus it restricts the polynomial to be
pinned to $\pm 1$ at the end points of the domain, $a = \pm 1.$ This condition
can be relaxed to $|P^{2}(a)| \leq 1$ by expressing the signal processing operator
in the Hadamard basis, i.e., $\langle + |\hat{U}_{sp}(\vec{\phi};a)|+\rangle$). This is equivalent to
redefining $P(a)$ such that:


*This is the convention we follow in this demo.*

Let's Plot some Polynomials
```

Now we put this theorem to the test! In this section we construct
the SRO $\\hat{W}(a),$ and then use PennyLane to define the SPO.
To test the theorem we will randomly generate parameters
$\\vec{\\phi}$ and plot the expectation value
$\\langle + |\\hat{U}\_{sp}(\\vec{\\phi};a)|+\\rangle$ for
$a \\in [-1, 1].$

Now having access to the matrix elements of the SRO, we can leverage
PennyLane to define a quantum function that will compute the SPO.
Recall we are measuring in the Hadamard basis to
relax the third condition of the theorem. We
accomplish this by sandwiching the SPO between two Hadamard gates to
account for this change of basis.

Finally, we randomly generate the vector $\\vec{\\phi}$ and plot the
expectation value $\\langle +|\\hat{U}\_{sp}|+\\rangle$ as a function of
$a$. In this case we choose $d = 5.$
We expect to observe the following:

- Since $d$ is odd, we expect all of the

- Since $d = 5,$ we expect none of the polynomials will have

- All of the polynomials are bounded by $\\pm1$

![](../_static/demonstration_assets/function_fitting_qsp/random_poly.png)

Next we create a `Model_Runner` class to handle running the
optimization, storing the results, and providing plotting functionality:

Now that we have a model, lets first attempt to fit a polynomial. We
expect this to perform well when the target polynomial also obeys the
symmetry and degree constraints that our quantum signal processing
polynomial does. To do this, we defined a function `custom_poly(x)`
which implements the target polynomial. In this case, we (arbitrarily)
choose the target polynomial:

Lets see how well we can fit this polynomial!

---- iter: 0, loss: 13.5938 -----
---- iter: 1000, loss: 11.8809 -----
---- iter: 2000, loss: 10.229 -----
---- iter: 3000, loss: 8.6693 -----
---- iter: 4000, loss: 7.2557 -----
---- iter: 5000, loss: 6.0084 -----
---- iter: 6000, loss: 4.9197 -----
---- iter: 7000, loss: 3.9801 -----
---- iter: 8000, loss: 3.1857 -----
---- iter: 9000, loss: 2.5312 -----
---- iter: 10000, loss: 2.0045 -----
---- iter: 11000, loss: 1.5873 -----
---- iter: 12000, loss: 1.2594 -----
---- iter: 13000, loss: 1.0021 -----
---- iter: 14000, loss: 0.7997 -----
---- iter: 15000, loss: 0.6397 -----
---- iter: 16000, loss: 0.5127 -----

---- iter: 0, loss: 33.8345 -----
---- iter: 1000, loss: 19.0937 -----
---- iter: 2000, loss: 11.6557 -----
---- iter: 3000, loss: 8.2853 -----
---- iter: 4000, loss: 6.6824 -----
---- iter: 5000, loss: 5.8523 -----
---- iter: 6000, loss: 5.3855 -----
---- iter: 7000, loss: 5.1036 -----
---- iter: 8000, loss: 4.9227 -----
---- iter: 9000, loss: 4.8004 -----
---- iter: 10000, loss: 4.7138 -----
---- iter: 11000, loss: 4.6502 -----
---- iter: 12000, loss: 4.6018 -----
---- iter: 13000, loss: 4.5638 -----
---- iter: 14000, loss: 4.5333 -----
---- iter: 15000, loss: 4.5082 -----
---- iter: 16000, loss: 4.4872 -----
---- iter: 17000, loss: 4.4693 -----
---- iter: 18000, loss: 4.4537 -----
---- iter: 19000, loss: 4.4401 -----
---- iter: 20000, loss: 4.4281 -----
---- iter: 21000, loss: 4.4174 -----
---- iter: 22000, loss: 4.4078 -----
---- iter: 23000, loss: 4.3991 -----
---- iter: 24000, loss: 4.3912 -----
---- iter: 25000, loss: 4.3839 -----

![](../_static/demonstration_assets/function_fitting_qsp/trained_step.gif)
