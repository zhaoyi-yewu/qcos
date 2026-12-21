<!-- 由 demo2md.py 从 tutorial_stochastic_parameter_shift/demo.py 转换 -->

The stochastic parameter-shift rule

glossary/parameter_shift Parameter-shift rules

We demonstrate how the stochastic parameter-shift rule, discovered by Banchi and Crooks [^banchi2020],
can be used to differentiate arbitrary qubit gates, generalizing the original
[parameter-shift rule](/glossary/parameter_shift), which applies only for gates of a particular
(but widely encountered) form.

## Background

One of the main ideas encountered in near-term quantum machine learning is the
[variational circuit](/glossary/variational_circuit).
Evolving from earlier concepts pioneered by domain-specific algorithms like the
[variational quantum eigensolver](demos/tutorial_vqe) and the
[quantum approximate optimization algorithm](demos/tutorial_qaoa_maxcut),
this class of quantum algorithms makes heavy use of two distinguishing ingredients:

i) The circuit's gates have free parameters
ii) Expectation values of measurements are built up from samples

These two ingredients allow one circuit to actually represent an entire *family of circuits*.
An objective function—encapsulating some problem-specific goal—is built from the expectation values,
and the circuit's free parameters are progressively tuned to optimize this function.
At each step, the circuit has the same gate layout, but slightly different parameters, making
this approach promising to run on constrained near-term devices.

But how should we actually update the circuit's parameters to move us closer to a good output?
Borrowing a page from classical optimization and deep learning, we can use
`gradient descent <https://en.wikipedia.org/wiki/Gradient_descent>`_.
In this general-purpose method, we compute the derivative of a (smooth) function $f$ with
respect to its parameters $\\theta,$ i.e., its gradient $\\nabla_\\theta f.$
Since the gradient always points in the direction of steepest ascent/descent, if we make small updates
to the parameters according to

```
\theta \rightarrow \theta - \eta \nabla_\theta f,
```

we can iteratively progress to lower and lower values of the function.

## The Parameter-Shift Rule

In the quantum case, the expectation value of a circuit with respect to an measurement operator
$\\hat{C}$ depends smoothly on the the circuit's gate parameters $\\theta.$ We can write this
expectation value as $\\langle \\hat{C}(\\theta)\\rangle.$ This means that the derivatives
$\\nabla\_\\theta \\langle \\hat{C} \\rangle$ exist and gradient descent can be used.

Before digging deeper, we will first set establish some basic notation. For simplicity, though a circuit
may contain many gates, we can concentrate on just a single gate $\\hat{U}$ that we want to differentiate
(other gates will follow the same pattern).

![](../_static/demonstration_assets/stochastic_parameter_shift/quantum_circuit.png)

All gates appearing before $\\hat{U}$ can be absorbed into an initial state preparation
$\\vert \\psi_0 \\rangle,$ and all gates appearing after $\\hat{U}$ can be absorbed with the measurement
operator $\\hat{C}$ to make a new effective measurement operator $\\hat{A}.$
The expectation value $\\hat{A}$ in the simpler one-gate circuit is identical to
the expectation value $\\hat{C}$ in the larger circuit.

We can also write any unitary gate in the form

```
\hat{U}(\theta) = e^{i\theta\hat{V}},
```

where $\\hat{V}$ is the Hermitian *generator* of the gate $\\hat{U}.$

Now, how do we actually obtain the numerical values of the gradient necessary for gradient descent?

This is where the parameter-shift rule [^li2016] [^mitarai2018] [^schuld2018] enters the story.
In short, the parameter-shift rule says that for
many gates of interest—including all single-qubit gates—we can obtain the value of the derivative
$\\nabla\_\\theta \\langle \\hat{A}(\\theta) \\rangle$ by subtracting two related
circuit evaluations:

\\nabla\_\\theta \\langle \\hat{A} \\rangle =
u\\left\[
\\langle \\hat{A}(\\theta + \\tfrac{\\pi}{4u}) \\rangle -
\\langle \\hat{A}(\\theta - \\tfrac{\\pi}{4u}) \\rangle
\\right\]

![](../_static/demonstration_assets/stochastic_parameter_shift/parameter_shift_rule.png)

```
The multiplier $u$ in this formula is arbitrary and can differ between implementations.
For example, PennyLane internally uses the convention where $u=\tfrac{1}{2}.$
```

The parameter-shift rule is *exact*, i.e., the formula for the gradient doesn't involve any approximations.
For quantum hardware, we can only take a finite number of samples, so we can never determine a circuit's
expectation values *exactly*. However, the parameter-shift rule provides the guarantee that it is an
`unbiased estimator <https://en.wikipedia.org/wiki/Bias_of_an_estimator>`\_, meaning that if we could take a infinite number of samples, it converges to the
correct gradient value.

Let's jump into some code and take a look at the parameter-shift rule in action.

We will consider a very simple circuit, containing just a single-qubit
rotation about the x-axis, followed by a measurement along the z-axis.

We will examine the gradient with respect to the parameter $\\theta.$
The parameter-shift recipe requires taking the difference of two circuit
evaluations, with forward and backward shifts in angles.
PennyLane also provides a convenience function :func:`~pennylane.grad`
to automatically compute the gradient. We can use it here for comparison.

```
Check out the :mod:`qp.gradients <pennylane.gradients>` module
```

We have evaluated the expectation value at all possible values for the angle
$\\theta.$ By inspection, we can see that the functional dependence is
$\\cos(\\theta).$

The parameter-shift evaluations are plotted with 'x' markers.
Again, by simple inspection, we can see that these have the functional form
$-\\sin(\\theta)$, the expected derivative of $\\cos(\\theta),$
and that they match the values provided by the :func:`~pennylane.grad`
function.

The parameter-shift works really nicely for many gates—like the rotation
gate we used in our example above. But it does have constraints. There are
some technical conditions that, if a gate satisfies them, we can guarantee
it has a parameter-shift rule [^schuld2018]. Concretely, the
parameter-shift rule holds for any gate of the form
$e^{i\\theta\\hat{G}}$ where $\\hat{G}^2=\\mathbb{1}.$
Furthermore, we can derive
similar parameter-shift recipes for some other gates that *don't* meet
this technical conditions, on a one-by-one basis.

But, in general, the parameter-shift rule is not universally applicable.
In cases where it does not hold (or is not yet known to hold), we would
either have to decompose the gate into compatible gates, or use an
alternate estimator for the gradient, e.g., the finite-difference
approximation. But both of these alternatives can have drawbacks due
to increased circuit complexity or potential errors in the gradient
value.

If only there was a parameter-shift method that could be used
for *any* qubit gate. 🤔

The stochastic parameter-shift rule gives the following recipe for
computing the gradient of the expectation value
$\\langle \\hat{A} (\\theta) \\rangle:$

i) Sample a value for the variable $s$ uniformly form
$[0,1].$
ii) In place of gate $\\hat{U}(\\theta),$ apply the following

```
a) $e^{i(1-s)(\hat{H} + \theta\hat{V})}$
b) $e^{+i\tfrac{\pi}{4}\hat{V}}$
c) $e^{is(\hat{H} + \theta\hat{V})}$

Measure the observable $\hat{A}$ and call the resulting
```

iii) Repeat step ii, but flip the sign of the angle $\\tfrac{\\pi}{4}$

```
 $\langle r_-\rangle.$
```

The gradient can be obtained from the average value of
$\\langle r\_+ \\rangle - \\langle r\_-\\rangle,$ i.e.,

```
\mathbb{E}_{s\in\mathcal{U}[0,1]}[\langle r_+ \rangle - \langle r_-\rangle]
```

![](../_static/demonstration_assets/stochastic_parameter_shift/stochastic_parameter_shift.png)

Let's see this method in action.

Following [^banchi2020], we will use the cross-resonance gate as a
working example. This gate is defined as

```
\hat{U}_{CR}(\theta_1, \theta_2, \theta_3)
                   = \exp\left[ i(\theta_1\hat{X}\otimes\hat{\mathbf{1}} -
                                  \theta_2\hat{Z}\otimes\hat{X} +
                                  \theta_3\hat{\mathbf{1}}\otimes\hat{X}
                               ) \right].
```

First we define some basic Pauli matrices

By inspection, we can see that the expectation values of the cross-resonance
gate lead to a functional form $\\cos(2\\theta_1).$
Also by inspection, the results from the stochastic parameter-shift rule
have the functional form $-2\\sin(2\\theta_1),$ which is the derivative
of $\\cos(2\\theta_1)!$

## References

```
Leonardo Banchi and Gavin E. Crooks. "Measuring Analytic Gradients of
General Quantum Evolution with the Stochastic Parameter Shift Rule."
`Quantum **5** 386 <https://quantum-journal.org/papers/q-2021-01-25-386/>`__ (2021).


Jun Li, Xiaodong Yang, Xinhua Peng, and Chang-Pu Sun.
"Hybrid Quantum-Classical Approach to Quantum Optimal Control."
`arXiv:1608.00677 <https://arxiv.org/abs/1608.00677>`__ (2016).


Kosuke Mitarai, Makoto Negoro, Masahiro Kitagawa, and Keisuke Fujii.
"Quantum Circuit Learning."
`arXiv:1803.00745 <https://arxiv.org/abs/1803.00745>`__ (2020).


Maria Schuld, Ville Bergholm, Christian Gogolin, Josh Izaac, and
Nathan Killoran. "Evaluating analytic gradients on quantum hardware."
`arXiv:1811.11184 <https://arxiv.org/abs/1811.11184>`__ (2019).
```
