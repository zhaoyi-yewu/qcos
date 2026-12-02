<!-- 由 demo2md.py 从 tutorial_QGAN/demo.py 转换 -->

## Using Cirq + TensorFlow

PennyLane allows us to mix and match quantum devices and classical machine
learning software. For this demo, we will link together
Google's `Cirq <https://cirq.readthedocs.io/en/stable/>`\_ and `TensorFlow <https://www.tensorflow.org/>`\_ libraries.

We begin by importing PennyLane, NumPy, and TensorFlow.

We also declare a 3-qubit simulator device running in Cirq.

## Generator and Discriminator

In classical GANs, the starting point is to draw samples either from
some "real data" distribution, or from the generator, and feed them to
the discriminator. In this QGAN example, we will use a quantum circuit
to generate the real data.

For this simple example, our real data will be a qubit that has been
rotated (from the starting state $\\left|0\\right\\rangle$) to some
arbitrary, but fixed, state.

For the generator and discriminator, we will choose the same basic
circuit structure, but acting on different wires.

Both the real data circuit and the generator will output on wire 0,
which will be connected as an input to the discriminator. Wire 1 is
provided as a workspace for the generator, while the discriminator’s
output will be on wire 2.

We create two QNodes. One where the real data source is wired up to the
discriminator, and one where the generator is connected to the
discriminator.

## QGAN cost functions

There are two cost functions of interest, corresponding to the two
stages of QGAN training. These cost functions are built from two pieces:
the first piece is the probability that the discriminator correctly
classifies real data as real. The second piece is the probability that the
discriminator classifies fake data (i.e., a state prepared by the
generator) as real.

The discriminator is trained to maximize the probability of
correctly classifying real data, while minimizing the probability of
mistakenly classifying fake data.

```
Cost_D = \mathrm{Pr}(real|\mathrm{fake}) - \mathrm{Pr}(real|\mathrm{real})
```

The generator is trained to maximize the probability that the
discriminator accepts fake data as real.

```
Cost_G = - \mathrm{Pr}(real|\mathrm{fake})
```

## Training the QGAN

We initialize the fixed angles of the "real data" circuit, as well as
the initial parameters for both generator and discriminator. These are
chosen so that the generator initially prepares a state on wire 0 that
is very close to the $\\left| 1 \\right\\rangle$ state.

We begin by creating the optimizer:

In the first stage of training, we optimize the discriminator while
keeping the generator parameters fixed.

At the discriminator’s optimum, the probability for the discriminator to
correctly classify the real data should be close to one.

For comparison, we check how the discriminator classifies the
generator’s (still unoptimized) fake data:

In the adversarial game we now have to train the generator to better
fool the discriminator. For this demo, we only perform one stage of the
game. For more complex models, we would continue training the models in an
alternating fashion until we reach the optimum point of the two-player
adversarial game.

At the optimum of the generator, the probability for the discriminator
to be fooled should be close to 1.

At the joint optimum the discriminator cost will be close to zero,
indicating that the discriminator assigns equal probability to both real and
generated data.

The generator has successfully learned how to simulate the real data
enough to fool the discriminator.

Let's conclude by comparing the states of the real data circuit and the generator. We expect
the generator to have learned to be in a state that is very close to the one prepared in the
real data circuit. An easy way to access the state of the first qubit is through its
`Bloch sphere <https://en.wikipedia.org/wiki/Bloch_sphere>`\_\_ representation:
