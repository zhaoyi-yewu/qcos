<!-- 由 demo2md.py 从 tutorial_apply_qsvt/demo.py 转换 -->

QSVT in Practice

The Quantum Singular Value Transformation (QSVT) is a quantum algorithm that
allows us to apply arbitrary polynomial transformations to the singular values
of a matrix [^qsvt]. This demo, written in collaboration between Xanadu and
Rolls-Royce, provides a practical guide for the QSVT functionality in PennyLane,
by solving a linear system of equations (LSE) as a guiding example.

|

![](../_static/demonstration_assets/apply_qsvt/thumbnail_tutorial_QSVT_for_Matrix_Inversion.png)

|

## Preliminaries

For a refresher on the basics of QSVT check out our [Intro to QSVT](demos/tutorial_intro_qsvt)
tutorial. Let's recall how to apply QSVT in a circuit. This requires two pieces of information
as input: the block encoding of the matrix to be transformed and a set of projectors which determine the polynomial
transformation. For now, we use placeholder values for the phase angles; we'll later describe
how to obtain them. The code below shows how to construct a basic QSVT circuit on two qubits:

We can now execute the circuit and visualize it.

We can inspect details by drawing the expanded circuit. The :class:`~.pennylane.QSVT`
operation is composed of repeated applications of the :class:`~.pennylane.BlockEncode` and
:class:`~.pennylane.PCPhase` ($\\Pi\_{\\phi}$) operations.

Now let's look at an application of QSVT --- solving a linear system of equations.

## Problem

The most convenient way to represent a linear system of equations is as a matrix vector problem.
Given a matrix $A$ and a vector $\\vec{b},$ we want to solve $A \\cdot \\vec{x} = \\vec{b}.$
This ultimately requires computing $\\vec{x} = A^{-1} \\cdot \\vec{b},$ where for simplicity we
assume that $A$ is invertible.

$A^{-1}$ can be constructed directly by inverting the singular values of $A^{T}.$ We can
leverage QSVT to accomplish this by finding the phase angles which apply a polynomial approximation
to the transformation $\\frac{1}{x}.$ This may seem simple in theory, but in practice there are
a few technical details that need to be addressed.

First, it is difficult to approximate $\\frac{1}{x}$ close to $x=0.$ This leads to
large degree polynomials and very deep quantum circuits. However, it turns out that
we only need a good approximation up to the smallest singular value of the target matrix.
We introduce the parameter $\\kappa$ that defines the domain $[\\frac{1}{\\kappa}, 1]$ for which the
approximation should be good.

Second, the QSVT algorithm produces polynomials which are bounded in magnitude by one on
the domain $x \\in [-1, 1].$ However, $\\frac{1}{x}$ falls outside the bounds on
this domain. To remedy this, we introduce a scale factor $s$ and approximate
$s \\cdot \\frac{1}{x}.$

## Obtaining Phase Angles

The QSVT phase angles $\\vec{\\phi}$ define the polynomial transformation.
Here we describe two approaches to obtain the phase angles:

1. Using external packages that provide numerical angle solvers (`pyqsp <https://github.com/ichuang/pyqsp>`\_).
1. Using PennyLane's differentiable workflow to optimize the phase angles.

Let's use both methods to apply a polynomial transformation that approximates

Phase Angles from PyQSP
^^^^^^^^^^^^^^^^^^^^^^^
There are many numerical methods for computing the phase angles (see
[^machineprecision], [^productdecomp]). They can be readily used with
PennyLane as long as the convention used to define the rotations
matches the one used when applying QSVT. This is as simple as specifying the
convention as a keyword argument to the :func:`~.pennylane.qsvt()` function.
We demonstrate this by obtaining angles using the `pyqsp <https://github.com/ichuang/pyqsp>`\_ library.

The phase angles generated from pyqsp are presented below. A value of $\\kappa=4$ was used
and the scale factor was extracted from the pyqsp module. Remember that the number of
phase angles determines the degree of the polynomial approximation. Below we display the 44
angles which produce a polynomial of degree 43.

We generated the angles using the following pyqsp functions. These methods have a randomized

```
transformation:


    >>> pcoefs, s = pyqsp.poly.PolyOneOverX().generate(kappa, return_coef=True, ensure_bounded=True, return_scale=True)
    >>> phi_pyqsp = pyqsp.angle_sequence.QuantumSignalProcessingPhases(pcoefs, signal_operator="Wx", tolerance=0.00001)
```

Let's confirm that these angles perform the correct transformation.
We use the :func:`~.pennylane.matrix()` function to obtain the output matrix
of the QSVT circuit. The top-left entry is a polynomial approximation whose
real component corresponds to our target function $P(x).$

We plot the target function and our approximation generated from QSVT.

Yay! We were able to get an approximation of the function $s \\cdot \\frac{1}{x}$ on the
domain $[\\frac{1}{\\kappa}, 1].$

Phase Angles from Optimization
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
The QSVT operation, like all other operations in PennyLane, is fully differentiable. We can
take advantage of this as an alternate approach to obtaining the phase angles by using gradient-based
optimization. This method is very versatile because we can use the target function directly
to generate a polynomial approximation from QSVT.

A single QSVT circuit will produce a transformation that has a fixed parity. We can be
clever and get a better approximation by using a sum of an even and odd polynomial.
This is achieved by using a simple linear combination of unitaries
(`LCU <https://codebook.xanadu.ai/H.6>`\_). We first split the phase angles into
two groups (even and odd parity). Next, an ancilla qubit is prepared in equal superposition.
We apply each QSVT operation, even or odd, conditioned on the ancilla. Finally, the ancilla
qubit is reset.

We now randomly initialize a total of 51 phase angles. This implies that the resulting
transformation will be a sum of polynomials with degrees 25 and 26, respectively.

Next, we select a mean-squared error (MSE) loss
function. The error is computed using samples from the domain $[\\frac{1}{\\kappa}, 1]$
where the target function is defined. Since the polynomial produced by the QSVT circuit is
complex valued, we compare its real value against our target function. We
ignore the imaginary component for now.

Thanks to PennyLane's fully differentiable workflow, we can execute the optimization in just
a few lines of code:

Optimization:

Now we plot the results:

Awesome, we successfully optimized the phase angles! While we used a simple loss function
and optimizer, more sophisticated optimization schemes have been presented in literature to
robustly train the phase angles for QSVT (see [^phaseeval]).

Let $\\hat{U}\_{qsvt}(\\vec{\\phi}, x)$ represent the unitary matrix of the QSVT algorithm.
Both of the methods above produce phase angles $\\vec{\\phi}$ such that:

Re[\\hat{U}\_{qsvt}(\\vec{\\phi}, x)] \\approx P(x).

In general, the imaginary part of this transformation will not be zero. We need an operator
which only applies the real component. Note that we can express the real part of a complex number
$z$ as $Re[z] = \\frac{1}{2}(z + z^{\*}).$ Similarly, for operators this is given by:

\\hat{U}_{real}(\\vec{\\phi}) = \\frac{1}{2} \\ ( \\hat{U}_{qsvt}(\\vec{\\phi}) + \\hat{U}^{\*}\_{qsvt}(\\vec{\\phi}) ).

Here we use a two-term LCU to define the quantum function for this operator. We obtain the complex
conjugate of $\\hat{U}\_{qsvt}$ by taking the adjoint of the operator block-encoding $A^{T}:$

Let's take everything we have learned and apply it to solve a linear system of equations.

## Solving a Linear System with QSVT

Our goal is to solve the equation $A \\cdot \\vec{x} = \\vec{b}.$ This method assumes
the matrix we will invert is hermitian. Let's begin by defining the specific matrix $A$
and vector $\\vec{b}$ :

To solve the linear system we construct a quantum circuit that first prepares the normalized
vector $\\vec{b}$ in the working qubit register. Next we call the :code:`real_u(A.T, phi)`
function that we previously constructed. This is equivalent to applying $s \\cdot A^{-1}$ to the prepared state.
Finally, we return the state at the end of the circuit.

The subset of qubits which prepared the $\\vec{b}$ vector should be transformed to
represent $\\vec{x}$ (up to scaling factors):

We have successfully solved the linear system 🎉! Notice that the target state and
computed state agree well with only some slight deviations.

## Conclusion

In this demo, we showcased the :func:`~.pennylane.qsvt()` functionality in PennyLane.
We explained how to integrate phase angles computed with external packages and how to use
PennyLane to optimize the phase angles directly. Finally, we described how to apply QSVT
to solve an example linear system.

While this demo covered simple example, the general problem of solving linear systems of equations is often the
bottleneck in many applications from regression analysis in financial modelling to simulating
fluid dynamics for jet engine design. We hope that PennyLane can help you along the way to
your next big discovery in quantum algorithms.

## References

```
András Gilyén, Yuan Su, Guang Hao Low, Nathan Wiebe,
"Quantum singular value transformation and beyond: exponential improvements for quantum matrix arithmetics",
`Proceedings of the 51st Annual ACM SIGACT Symposium on the Theory of Computing <https://dl.acm.org/doi/abs/10.1145/3313276.3316366>`__, 2019
```

Dong Y, Meng X, Whaley K, Lin L,
"Efficient phase-factor evaluation in quantum signal processing",
`Phys. Rev. A 103, 042419 – <https://journals.aps.org/pra/abstract/10.1103/PhysRevA.103.042419>`\_\_, 2021

Chao R, Ding D, Gilyen A, Huang C, Szegedy M,
"Finding Angles for Quantum Signal Processing with Machine Precision",
`arXiv, 2003.02831 <https://arxiv.org/abs/2003.02831>`\_\_, 2020

Haah J,
"Product decomposition of periodic functions in quantum signal processing",
`Quantum 3, 190 <https://quantum-journal.org/papers/q-2019-10-07-190/>`\_\_, 2019
