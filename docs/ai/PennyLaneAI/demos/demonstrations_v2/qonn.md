<!-- 由 demo2md.py 从 qonn/demo.py 转换 -->

![](../_static/demonstration_assets/qonn/qonn_thumbnail.png)

```
A quantum optical neural network using the Reck encoding (green)
```

## Code and simulations

The first thing we need to do is to import PennyLane, NumPy, as well as an
optimizer. Here we use a wrapped version of NumPy supplied by PennyLane
which uses Autograd to wrap essential functions to support automatic
differentiation.

There are many optimizers to choose from. We could either use an
optimizer from the `pennylane.optimize` module or we could use a
third-party optimizer. In this case we will use the Nlopt library
which has several fast implementations of both gradient-free and
gradient-based optimizers.

We create a Strawberry Fields simulator device with as many quantum modes
(or wires) as we want our quantum-optical neural network to have. Four
modes are used for this demonstration, due to the use of a dual-rail encoding. The
cutoff dimension is set to the same value as the number of wires (a
lower cutoff value will cause loss of information, while a higher value
might use unnecessary resources without any improvement).

You will need to have `Strawberry Fields <https://strawberryfields.ai/>`\_\_ as well as the
`Strawberry Fields plugin <https://pennylane-sf.readthedocs.io/en/latest/>`\_\_ for PennyLane

Next, we define the full QONN by building each layer one-by-one and then
measuring the mean photon number of each mode. The parameters to be
optimized are all contained in `var`, where each element in `var` is
a list of parameters `theta` and `phi` for a specific layer.

Defining the cost function

```

A helper function is needed to calculate the normalized square loss of
two vectors. The square loss function returns a value between 0 and 1,
where 0 means that ``labels`` and ``predictions`` are equal and 1 means
that the vectors are fully orthogonal.

Finally, we define the cost function to be used during optimization. It
collects the outputs from the QONN (``predictions``) for each input
(``data_inputs``) and then calculates the square loss between the
predictions and the true outputs (``labels``).

Optimizing for the CNOT gate
```

For this tutorial we will train the network to function as a CNOT gate.
That is, it should transform the input states in the following way:

![](../_static/demonstration_assets/qonn/cnot.png)

|

We need to choose the inputs `X` and the corresponding labels `Y`. They are
defined using the dual-rail encoding, meaning that $|0\\rangle = [1, 0]$
(as a vector in the Fock basis of a single mode), and
$|1\\rangle = [0, 1].$ So a CNOT transformation of $|1\\rangle|0\\rangle = |10\\rangle = [0, 1, 1, 0]$
would give $|11\\rangle = [0, 1, 0, 1].$

Furthermore, we want to make sure that the gradient isn't calculated with regards
to the inputs or the labels. We can do this by marking them with `requires_grad=False`.

Define the CNOT input-output states (dual-rail encoding) and initialize
them as non-differentiable.

At this stage we could play around with other input-output
combinations; just keep in mind that the input states should contain the
same total number of photons as the output, since we want to use
the dual-rail encoding. Also, since the QONN will
act upon the states as a unitary operator, there must be a bijection
between the inputs and the outputs, i.e., two different inputs must have
two different outputs, and vice versa.

Now, we must set the number of layers to use and then calculate the
corresponding number of initial parameter values, initializing them with
a random value between $-2\\pi$ and $2\\pi.$ For the CNOT gate two layers is
enough, although for more complex optimization tasks, many more layers
might be needed. Generally, the more layers there are, the richer the
representational capabilities of the neural network, and the better it
will be at finding a good fit.

The number of variables corresponds to the number of transmittivity
angles $\\theta$ and phase angles $\\phi,$ while the Kerr
non-linearity is set to a fixed strength.

\[\[ 5.99038594 -1.50550479 5.31866903 -2.99466132 -2.27329341 -4.79920711
-3.24506046 -2.2803699 5.83179179 -2.97006415 -0.74133893 1.38067731\]
\[ 4.56939998 4.5711137 2.1976234 2.00904031 2.96261861 -3.48398028
-4.12093786 4.65477183 -5.52746064 2.30830291 2.15184041 1.3950931 \]\]

Iter: 1 Cost: 5.2344e-01
Iter: 2 Cost: 4.6269e-01
Iter: 3 Cost: 3.3963e-01
Iter: 4 Cost: 3.0214e-01
Iter: 5 Cost: 2.7352e-01
Iter: 6 Cost: 1.9481e-01
Iter: 7 Cost: 2.6425e-01
Iter: 8 Cost: 8.8005e-02
Iter: 9 Cost: 1.3520e-01
Iter: 10 Cost: 6.9529e-02
Iter: 11 Cost: 2.2332e-02
Iter: 12 Cost: 5.4051e-03
Iter: 13 Cost: 1.7288e-03
Iter: 14 Cost: 5.7472e-04
Iter: 15 Cost: 2.1946e-04
Iter: 16 Cost: 8.5438e-05
Iter: 17 Cost: 3.9276e-05
Iter: 18 Cost: 1.8697e-05
Iter: 19 Cost: 8.7004e-06
Iter: 20 Cost: 3.7786e-06
Iter: 21 Cost: 1.5192e-06
Iter: 22 Cost: 7.0577e-07
Iter: 23 Cost: 3.1065e-07
Iter: 24 Cost: 1.4212e-07
Iter: 25 Cost: 6.3160e-08
Iter: 26 Cost: 2.5086e-08
Iter: 27 Cost: 1.2039e-08
Iter: 28 Cost: 4.6965e-09
Iter: 29 Cost: 1.6962e-09
Iter: 30 Cost: 6.1205e-10
Iter: 31 Cost: 2.4764e-10
Iter: 32 Cost: 1.2485e-10
Iter: 33 Cost: 8.3915e-11
Iter: 34 Cost: 6.1669e-11
Iter: 35 Cost: 5.1633e-11
Iter: 36 Cost: 4.8152e-11
Iter: 37 Cost: 3.9745e-11
Iter: 38 Cost: 3.2651e-11
Iter: 39 Cost: 1.9693e-11

Finally, we print the results.

The optimized parameters (layers, parameters):
\[\[ 5.59646472 -0.76686269 6.28318531 -3.2286718 -1.61696115 -4.79794955
-3.44889052 -2.68088816 5.65397191 -2.81207159 -0.59737994 1.39431044\]
\[ 4.71056381 5.24800052 3.14152765 3.13959016 2.78451845 -3.92895253
-4.38654718 4.65891554 -5.34964081 2.607051 2.40425267 1.39415476\]\]

```
   [1 0 1 0] --> [1. 0. 1. 0.], should be [1 0 1 0]
   [1 0 0 1] --> [1. 0. 0. 1.], should be [1 0 0 1]
   [0 1 1 0] --> [0. 1. 0. 1.], should be [0 1 0 1]
   [0 1 0 1] --> [0. 1. 1. 0.], should be [0 1 1 0]
```

0: ──|1⟩──────────────────────────────────╭BS(5.32,5.83)────R(0.00)──────────Kerr(1.57)────
1: ──|0⟩─────────────────╭BS(-1.51,-2.28)─╰BS(5.32,5.83)───╭BS(-2.27,-0.74)──R(0.00)───────
2: ──|1⟩─╭BS(5.99,-3.25)─╰BS(-1.51,-2.28)─╭BS(-2.99,-2.97)─╰BS(-2.27,-0.74)─╭BS(-4.80,1.38)
3: ──|0⟩─╰BS(5.99,-3.25)──────────────────╰BS(-2.99,-2.97)──────────────────╰BS(-4.80,1.38)

```
   ─────────────────────────────────────────────────────────╭BS(2.20,-5.53)──R(0.00)──────
   ───Kerr(1.57)─────────────────────────────╭BS(4.57,4.65)─╰BS(2.20,-5.53)─╭BS(2.96,2.15)
   ───R(0.00)─────Kerr(1.57)─╭BS(4.57,-4.12)─╰BS(4.57,4.65)─╭BS(2.01,2.31)──╰BS(2.96,2.15)
   ───R(0.00)─────Kerr(1.57)─╰BS(4.57,-4.12)────────────────╰BS(2.01,2.31)────────────────

   ───Kerr(1.57)─────────────────────────────┤  <n>
   ───R(0.00)─────────Kerr(1.57)─────────────┤  <n>
   ──╭BS(-3.48,1.40)──R(0.00)─────Kerr(1.57)─┤  <n>
   ──╰BS(-3.48,1.40)──R(0.00)─────Kerr(1.57)─┤  <n>
```
