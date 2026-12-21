<!-- 由 demo2md.py 从 plugins_hybrid/demo.py 转换 -->

Plugins and hybrid computation

This tutorial introduces the notion of hybrid computation by combining several PennyLane
plugins. We first introduce PennyLane's `Strawberry Fields plugin <https://pennylane-sf.readthedocs.io>`\_
and use it to explore a non-Gaussian photonic circuit. We then combine this photonic circuit with a
qubit circuit — along with some classical processing — to create and optimize a fully hybrid computation.
Be sure to read through the introductory [qubit rotation](demos/tutorial_qubit_rotation) and
[Gaussian transformation](demos/tutorial_gaussian_transformation) tutorials before attempting this tutorial.

```
To follow along with this tutorial on your own computer, you will require the
`PennyLane-SF plugin <https://pennylane-sf.readthedocs.io>`_, in order to access the
`Strawberry Fields <https://strawberryfields.readthedocs.io>`_ Fock backend using
PennyLane. It can be installed via pip:
```

## A non-Gaussian circuit

We first consider a photonic circuit which is similar in spirit to the
[qubit rotation](demos/tutorial_qubit_rotation) circuit:

![](../_static/demonstration_assets/plugins_hybrid/photon_redirection.png)

Breaking this down, step-by-step:

1. **We start the computation with two qumode subsystems**. In PennyLane, we use the

1. **Prepare the state** $\\left|1,0\\right\\rangle.$ That is, the first wire (wire 0) is prepared

1. **Both wires are then incident on a beamsplitter**, with free parameters $\\theta$ and $\\phi.$
   Here, we have the convention that the beamsplitter transmission amplitude is $t=\\cos\\theta,$

   $r=e^{i\\phi}\\sin\\theta.$ See [introduction/operations](introduction/operations) for a full list of operation conventions.

1. **Finally, we measure the mean photon number** $\\left\\langle \\hat{n}\\right\\rangle$ of the second wire, where

The aim of this tutorial is to optimize the beamsplitter parameters $(\\theta, \\phi)$ such
that the expected photon number of the second wire is **maximized**. Since the beamsplitter
is a passive optical element that preserves the total photon number, this to the output
state $\\left|0,1\\right\\rangle$ — i.e., when the incident photon from the first wire has been
'redirected' to the second wire.

Exact calculation

```

To compare with later numerical results, we can first consider what happens analytically.
The initial state of the circuit is $\left|\psi_0\right\rangle=\left|1,0\right\rangle,$ and the output state
of the system is of the form $\left|\psi\right\rangle = a\left|1, 0\right\rangle + b\left|0,1\right\rangle,$ where
$|a|^2+|b|^2=1.$ We may thus write the output state as a vector in this
computational basis, $\left|\psi\right\rangle = \begin{bmatrix}a & b\end{bmatrix}^T.$

The beamsplitter acts on this two-dimensional subspace as follows:

$$
    \left|\psi\right\rangle = B(\theta, \phi)\left|1, 0\right\rangle = \begin{bmatrix}
        \cos\theta & -e^{-i\phi}\sin\theta\\
        e^{i\phi}\sin\theta & \cos\theta
    \end{bmatrix}\begin{bmatrix} 1\\ 0\end{bmatrix} = \begin{bmatrix}
        \cos\theta\\
        e^{i\phi} \sin\theta
    \end{bmatrix}
$$

Furthermore, the mean photon number of the second wire is


    \left\langle{\hat{n}_1}\right\rangle = \langle{\psi}\mid{\hat{n}_1}\mid{\psi}\rangle = |e^{i\phi} \sin\theta|^2
    \langle{0,1}\mid{\hat{n}_1}\mid{0,1}\rangle = \sin^2 \theta.

Therefore, we can see that:

1. $0\leq \left\langle \hat{n}_1\right\rangle\leq 1:$ the output of the quantum circuit is


2. $\frac{\partial}{\partial \phi} \left\langle \hat{n}_1\right\rangle=0:$ the output of the


3. The output of the quantum circuit above is maximised when $\theta=(2m+1)\pi/2$


## Loading the plugin device

While PennyLane provides a basic qubit simulator (``'default.qubit'``) and a basic CV
Gaussian simulator (``'default.gaussian'``), the true power of PennyLane comes from its
`device ecosystem <https://pennylane.ai/devices>`_, allowing quantum computations
to be run on a variety of quantum simulator and hardware devices.

For this circuit, we will be using the ``'strawberryfields.fock'`` device to construct
a QNode. This allows the underlying quantum computation to be performed using the
`Strawberry Fields <https://strawberryfields.readthedocs.io>`_ Fock backend.

As usual, we begin by importing PennyLane and the wrapped version of NumPy provided by PennyLane:

Next, we create a device to run the quantum node. This is easy in PennyLane; as soon as
the PennyLane-SF plugin is installed, the ``'strawberryfields.fock'`` device can be loaded
— no additional commands or library imports required.

Compared to the default devices provided with PennyLane, the ``'strawberryfields.fock'``
device requires the additional keyword argument:

* ``cutoff_dim``: the Fock space truncation used to perform the quantum simulation


    Devices provided by external plugins may require additional arguments and keyword arguments
    — consult the plugin documentation for more details.

The ``'strawberryfields.fock'`` device supports all CV objects provided by PennyLane;
see :ref:`CV operations <intro_ref_ops_cv>`.

To begin our optimization, let's choose the following small initial values of
$\theta$ and $\phi:$

-9.999666671111081e-05

[array(0.), array(0.)]

Cost after step     5: -0.0349558
       Cost after step    10: -0.9969017
       Cost after step    15: -1.0000000
       Cost after step    20: -1.0000000
       Cost after step    25: -1.0000000
       Cost after step    30: -1.0000000
       Cost after step    35: -1.0000000
       Cost after step    40: -1.0000000
       Cost after step    45: -1.0000000
       Cost after step    50: -1.0000000
       Cost after step    55: -1.0000000
       Cost after step    60: -1.0000000
       Cost after step    65: -1.0000000
       Cost after step    70: -1.0000000
       Cost after step    75: -1.0000000
       Cost after step    80: -1.0000000
       Cost after step    85: -1.0000000
       Cost after step    90: -1.0000000
       Cost after step    95: -1.0000000
       Cost after step   100: -1.0000000
       Optimized rotation angles: [1.57079633 0.01      ]

Now, we can define an objective function associated with the optimization, linking together
our three subcomponents. Here, we wish to
perform the following hybrid quantum-classical optimization:

![](../_static/demonstration_assets/plugins_hybrid/hybrid_graph.png)

1. The qubit-rotation circuit will contain fixed rotation angles $\phi_1$ and $\phi_2.$

2. The photon-redirection circuit will contain two free parameters, the beamsplitter angles
   $\theta$ and $\phi,$ which are to be optimized.

3. The outputs of both QNodes will then be fed into the classical node, returning the


4. Finally, the optimizer will calculate the gradient of the entire computation with


In essence, we are optimizing the photon-redirection circuit to return the **same expectation value**
as the qubit-rotation circuit, even though they are two completely independent quantum systems.

We can translate this computational graph to the following function, which combines the three
nodes into a single hybrid computation. Below, we choose default values
$\phi_1=0.5,$ $\phi_2=0.1:$

Now, we use the built-in :class:`~.pennylane.GradientDescentOptimizer` to perform the optimization
for 100 steps. As before, we choose initial beamsplitter parameters of
$\theta=0.01,$ $\phi=0.01.$

initialise the optimizer

Cost after step     5:  0.2154539
       Cost after step    10:  0.0000982
       Cost after step    15:  0.0000011
       Cost after step    20:  0.0000000
       Cost after step    25:  0.0000000
       Cost after step    30:  0.0000000
       Cost after step    35:  0.0000000
       Cost after step    40:  0.0000000
       Cost after step    45:  0.0000000
       Cost after step    50:  0.0000000
       Cost after step    55:  0.0000000
       Cost after step    60:  0.0000000
       Cost after step    65:  0.0000000
       Cost after step    70:  0.0000000
       Cost after step    75:  0.0000000 
       Cost after step    80:  0.0000000
       Cost after step    85:  0.0000000
       Cost after step    90:  0.0000000
       Cost after step    95:  0.0000000
       Cost after step   100:  0.0000000
       Optimized rotation angles: [1.20671364 0.01      ]

0.8731983021146449
       0.8731983044562817
```
