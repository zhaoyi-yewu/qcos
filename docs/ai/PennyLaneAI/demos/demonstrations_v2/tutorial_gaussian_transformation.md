<!-- 由 demo2md.py 从 tutorial_gaussian_transformation/demo.py 转换 -->

Gaussian transformation

This tutorial demonstrates the basic working principles of PennyLane for
continuous-variable (CV) photonic devices. For more details about photonic
quantum computing, the
`Strawberry Fields documentation <https://strawberryfields.readthedocs.io/en/latest/>`\_
is a great starting point.

## The quantum circuit

For this basic tutorial, we will consider a special subset of CV operations:
the *Gaussian transformations*. We work with the following simple Gaussian circuit:

![](../_static/demonstration_assets/gaussian_transformation/gaussian_transformation.svg)

What is this circuit doing?

1. **We begin with one wire (qumode) in the vacuum state**. Note that we use the same

   In a photonic CV system, this state is the *vacuum state*, i.e., the state with no

1. **We displace the qumode**. The displacement gate linearly shifts the state of the

1. **We rotate the qumode**. This is another linear transformation in phase space,

1. **Finally, we measure the mean photon number** $\\langle\\hat{n}\\rangle =
   \\langle\\hat{a}^\\dagger \\hat{a}\\rangle$. This quantity, which tells us the average amount of

The aim of this tutorial is to optimize the circuit parameters $(\\alpha, \\phi)$
such that the mean photon number is equal to one. The rotation gate is actually a
*passive transformation*, meaning that it does not change the energy of the system.
The displacement gate is an *active transformation*, which modifies the energy of the
photonic system.

## Constructing the QNode

As before, we import PennyLane, as well as the wrapped version of NumPy provided
by JAX:

Next, we instantiate a device which will be used to evaluate the circuit.
Because our circuit contains only Gaussian operations, we can make use of the
built-in `default.gaussian` device.

After initializing the device, we can construct our quantum node. As before, we use the
:func:`~.pennylane.qnode` to convert our quantum function
(encoded by the circuit above) into a quantum node running on the `default.gaussian`
device.

Notice that we have broken up the complex number $\\alpha$ into two real
numbers `mag_alpha` and `phase_alpha`, which form a polar representation of
$\\alpha.$ This is so that the notion of a gradient is clear and well-defined.

At the beginning of the optimization, we choose arbitrary small initial parameters:

When the gate parameters are near to zero, the gates are close to the
identity transformation, which leaves the initial state largely unchanged.
Since the initial state contains no photons, the mean photon number of the
circuit output is approximately zero, and the cost is close to one.

The optimization converges after about 20 steps to a cost function value
of zero.

We observe that the two angular parameters `phase_alpha` and `phi`
do not change during the optimization. Only the magnitude of the complex
displacement $|\\alpha|$ affects the mean photon number of the circuit.

Continue on to the next tutorial, [plugins hybrid](demos/plugins_hybrid), to learn how to
utilize the extensive plugin ecosystem of PennyLane,
build continuous-variable (CV) quantum nodes, and to see an example of a
hybrid qubit-CV-classical computation using PennyLane.
