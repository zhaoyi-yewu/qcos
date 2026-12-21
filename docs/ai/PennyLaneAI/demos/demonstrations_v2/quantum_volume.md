<!-- 由 demo2md.py 从 quantum_volume/demo.py 转换 -->

## Designing a benchmark for quantum computers

There are many different properties of a quantum computer
that contribute to the successful execution of a computation. Therefore, we
must be very explicit about what exactly we are benchmarking, and what is our
measure of success. In general, to set up a benchmark for a quantum computer
we need to decide on a number of things \[^robin\]:

1. A family of circuits with a well-defined structure and variable size
1. A set of rules detailing how the circuits can be compiled
1. A measure of success for individual circuits
1. A measure of success for the family of circuits
1. (Optional) An experimental design specifying how the circuits are to be run

We'll work through this list in order to see how the protocol for computing
quantum volume fits within this framework.

The circuits

```

Quantum volume relates
to the largest *square* circuit that a quantum processor can run reliably. This benchmark
uses *random* square circuits with a very particular form:

![](../_static/demonstration_assets/quantum_volume/model_circuit_cross.png)

    ..

    A schematic of the random circuit structure used in the quantum volume protocol.
    Image source: [^cross].

Specifically, the circuits consist of $d$ sequential layers acting on
$d$ qubits. Each layer consists of two parts: a random permutation of
the qubits, followed by Haar-random SU(4) operations performed on neighbouring
pairs of qubits. (When the number of qubits is odd, the bottom-most qubit is
idle while the SU(4) operations run on the pairs. However, it will still be
incorporated by way of the permutations.) These circuits satisfy the criteria
in item 1 — they have well-defined structure, and it is clear how they can be
scaled to different sizes.

As for the compilation rules of item 2, to compute quantum volume we're
allowed to do essentially anything we'd like to the circuits in order to
improve them. This includes optimization, hardware-aware considerations such
as qubit placement and routing, and even resynthesis by finding unitaries that
are close to the target, but easier to implement on the hardware [^cross].

Both the circuit structure and the compilation highlight how quantum volume is
about more than just the number of qubits. The error rates will affect the
achievable depth, and the qubit connectivity contributes through the layers of
permutations because a very well-connected processor will be able to implement
these in fewer steps than a less-connected one. Even the quality of the
software and the compiler plays a role here: higher-quality compilers will
produce circuits that fit better on the target devices, and will thus produce
higher quality results.

The measures of success
```

Now that we have our circuits, we have to define the quantities that will
indicate how well we're able to run them. For that, we need a problem
to solve. The problem used for computing quantum volume is called the *heavy output
generation problem*. It has roots in the proposals for demonstrating quantum
advantage [^aaronson]. Many such proposals make use of the properties of
various random quantum circuit families, as the distribution of the
measurement outcomes may not be easy to sample using classical
techniques.

A distribution that is theorized to fulfill this property is the distribution
of *heavy* output bit strings. Heavy bit strings are those whose outcome
probabilities are above the median of the distribution. For example, suppose
we run a two-qubit circuit and find that the measurement probabilities for
the output states are as follows:

The median of this probability distribution is:

Median = 0.208

Heavy output probability = 0.792

## Computing the quantum volume

Equipped with our definition of quantum volume, it's time to compute it
ourselves! We'll use the `PennyLane-Qiskit <https://pennylaneqiskit.readthedocs.io/en/latest/>`\_ plugin to compute the
volume of a simulated version of one of the IBM processors, since their properties are easily
accessible through this plugin.

Loosely, the protocol for quantum volume consists of three steps:

1. Construct random square circuits of increasing size

1. Run those circuits on both a simulator and on a noisy hardware device

1. Perform a statistical analysis of the results to determine what size

The largest reliable size will become the $m$ in the expression for
quantum volume.

Step 1: construct random square circuits

```

Recall that the structure of the circuits above is alternating layers of
permutations and random SU(4) operations on pairs of qubits.  Let's implement
the generation of such circuits in PennyLane.

First we write a function that randomly permutes qubits. We'll do this by
using numpy to generate a permutation, and then apply it with the built-in
:func:`~.pennylane.Permute` subroutine.

Next, we need to apply SU(4) gates to pairs of qubits.
We can use scipy to generate unitary matrices uniformly
at random. This function actually generates elements of U(4), but they are
essentially equivalent up to a global phase.

Next, let's write a layering method to put the two together — this is just
for convenience and to highlight the fact that these two methods together
make up one layer of the circuit depth.

Let's take a look! We'll set up an ideal device with 5 qubits, and generate a
circuit with 3 qubits. In this demo, we'll work explicitly with [quantum tapes](pennylane:code/qp_tape) since they
are not immediately tied to a device. This will be convenient later when we
need to run the same random circuit on two devices independently.

0: ─╭SWAP───────╭U(M0)─╭SWAP───────╭U(M1)─╭U(M2)─┤
    1: ─│─────╭SWAP─╰U(M0)─╰SWAP─╭SWAP─╰U(M1)─╰U(M2)─┤
    2: ─╰SWAP─╰SWAP──────────────╰SWAP───────────────┤
    3: ──────────────────────────────────────────────┤
    4: ──────────────────────────────────────────────┤
    M0 =
    [[ 0.22234537+0.12795769j  0.24613682-0.34470179j  0.58179809-0.36478045j
      -0.16337007-0.50650086j]
     [-0.08840637-0.42456216j -0.01961572+0.35189839j  0.4214659 +0.31514336j
      -0.63733039+0.06764003j]
     [ 0.28919627-0.23577761j -0.11249786-0.67687982j  0.22914826+0.37205064j
       0.12755164+0.42749545j]
     [ 0.59999195+0.49689511j -0.29294024+0.37382355j  0.23724315-0.06544043j
      -0.039832  +0.3246437j ]]
    M1 =
    [[ 0.11583153-0.3628563j   0.55797708+0.48315028j -0.22400838-0.264741j
      -0.34856401+0.26149824j]
     [-0.04549494-0.25884483j  0.00258749-0.20351027j -0.26326583-0.70408962j
       0.33442905-0.46109931j]
     [-0.46824254-0.14274112j -0.00491681+0.61278881j -0.02506472+0.26582603j
       0.54135395-0.14312156j]
     [ 0.73672445-0.05881259j  0.19534118+0.01057264j -0.29145879+0.398047j
       0.33955583-0.23837031j]]
    M2 =
    [[-0.33352575+0.21982221j -0.29128941-0.51347253j  0.63543764-0.11913356j
       0.27186717+0.00704727j]
     [-0.22330473+0.02289549j  0.1997405 -0.47316218j -0.23040621-0.14078015j
      -0.47922028-0.61909121j]
     [-0.00705247+0.82724695j  0.52220719+0.02527864j -0.05490671-0.04899343j
       0.03167901+0.18935341j]
     [ 0.23396138-0.22566431j  0.32400589+0.09694607j  0.54666955-0.45261179j
      -0.48177768+0.2101061j ]]

As an example, let's compute the heavy outputs and probability for our circuit
above.


Adds a measurement of the first m qubits to the previous circuit

State	Probability
      000	    0.0559
      001	    0.3687
      010	    0.0326
      011	    0.0179
      100	    0.0550
      101	    0.3590
      110	    0.1103
      111	    0.0005

      Median is 0.0554
      Probability of a heavy output is 0.8939
      Heavy outputs are ['000', '110', '101', '001']

First, we can take a look at the arrangement of the qubits on the processor
by plotting its hardware graph.

![](../_static/demonstration_assets/quantum_volume/fake_lima.png)

Let's run the protocol. We'll start with the smallest circuits on 2
qubits, and make our way up to 5. At each $m,$ we'll look at 200 randomly
generated circuits.

Step 3: perform a statistical analysis
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Having run our experiments, we can now get to the heart of the quantum volume
protocol: what *is* the largest square circuit that our processor can run?
Let's first check out the means and see how much higher they are than 2/3.

Ideal mean probabilities:
    m = 2: 0.801480 above threshold.
    m = 3: 0.853320 above threshold.
    m = 4: 0.832995 above threshold.
    m = 5: 0.858370 above threshold.

    Device mean probabilities:
    m = 2: 0.765920 above threshold.
    m = 3: 0.773985 above threshold.
    m = 4: 0.674380 above threshold.
    m = 5: 0.639500 below threshold.

Now that we have our standard deviations, let's see if our means are at least
$2\sigma$ away from the threshold!

![](../_static/demonstration_assets/quantum_volume/lima_heavy_output_distributions.svg)

m = 2: 0.706039 above threshold.
    m = 3: 0.714836 above threshold.
    m = 4: 0.608109 below threshold.
    m = 5: 0.571597 below threshold.
```
