<!-- 由 demo2md.py 从 tutorial_loom_catalyst/demo.py 转换 -->

This instantiates the 5 qubits that we need, 3 data and 2 auxiliary. We then proceed to instantiate
the Pennylane backend.

Then, we proceed to generate the circuit. Note that we start by introducing an error by hand, and
later try to run a noisy simulation.

Let’s break it down. We start by applying a random $X$ gate to one of the data qubits---this
serves as our (deliberately introduced) noise for the experiment. Next, we run the syndrome
extraction routine, implemented by applying CNOT gates between the data and auxiliary qubits,
followed by measurements on the auxiliary qubits. Finally, we use a conditional statement:
`@cond(jnp.logical_and(syndrome[0] == 0, syndrome[1] == 1))`. This checks the specific signature
of the measured syndromes and applies the corresponding correction when that condition is met.

If we then run the script (with a fixed seed, for reproducibility),

we obtain:
`Logical_measurement = [Array(False, dtype=bool), Array(False, dtype=bool), Array(False, dtype=bool)]`
and `Syndrome = [Array(False, dtype=bool), Array(True, dtype=bool)]`

This result is exactly what we expected: the logical state has been restored to the logical “0”
state—i.e., $000$. The syndrome signature is $01$, which corresponds to an $X$
error on the third data qubit (or the second qubit, if you follow Python’s convention of zero-based
indexing).

## Extending it all with Loom

Lookup tables can be useful, but their scalability quickly becomes a problem as the system grows.
For instance, if you want to run multiple QEC cycles and stack them together, the number of possible
syndrome combinations you’d need to precompute increases **exponentially** with the number of
measurements. To address this challenge, we can turn to Loom, Entropica Labs’ solution for
designing, automating, and orchestrating quantum error correction experiments
(if interested in knowing more and how to access, email `info@entropicalabs.com <info@entropicalabs.com>`\_\_).

Breaking it down, we begin by initialising the logical state of the repetition code in the
logical “0” state—i.e., $000$. From there, we run the repetition code circuit for three QEC
cycles, during which we repeatedly measure the syndrome to monitor for potential errors.
At the end of the experiment, we measure the logical state of the encoded qubit.

If the name of variables left you wondering, EKA is loom’s qec-centric internal representation. From Sanskrit एक
(eka, “one, first”), EKA provides a data structure that serves as a single source of truth
throughout the entire execution of a quantum error correction code. If no errors have occurred
throughout the process, we expect the final state to remain $0_L$, that is, the encoded
version of $000$.

So far, we have to define everything in the abstract layer represented by Loom. If we want to obtain
the actual circuit, then we simply invoke

Convert the circuit to a PennyLane circuit runnable on catalyst

This function returns another function that can be invoked to execute the PennyLane circuit. Since
the `is_catalyst=True` flag is set, it must be used within the `@qjit` decorator. Additionally,
it returns a dictionary called `reg_rc`, which contains the qubit register associated with the
PennyLane circuit. If we try to plot the circuit, we can clearly see the 3 QEC cycles:

![](../_static/demonstration_assets/loom_catalyst/circuit_3QEC.png)

We generate a PennyLane device, as we always do:

Define device

Next, we need to define the decoding algorithm. Note that we are using qrack with a noise flag now!
Catalyst allows us to create classical routines using JAX, so that’s exactly what we’ll use here.

Get the decoding function in JAX

Finally, we are ready to run it all together and let the Catalyst compiler do its magic and weave
all into a single compiled circuit.

This main function executes the circuit on the desired PennyLane backend, here qrack. Then, it
extracts the syndromes for the 3 QEC cycles that we have performed, decodes them, and applies a
correction if the error has occurred.

We obtain: `(Array([0], dtype=int64), Array([0], dtype=int64))`

In this case, we have been lucky! No logical error has occurred. Sure enough, we can try to run the
circuit many times, and check how often the logical observable was changed (and correctly
recovered).

Repeat the experiment multiple times to get a better estimate of the logical observables

`Probability of logical error without decoding: 0.0903`

`Probability of logical error with decoding: 0.0360`

Indeed, the probability of getting a logical error without decoding is much higher. Interestingly
enough, though, even with the QEC scheme, the probability of error did not go to zero! Wonder why?

When we defined the `qp.device`, we set the noise level at at 0.05:

Define device

So, we can correct some of the errors, but not all. The main limitation is that our current QEC
scheme can only handle bit-flip errors---and only those that occur after the syndrome extraction
circuit and before measurement. The Qrack noise model, however, can introduce errors anywhere in the
circuit, and some of these will inevitably propagate to the logical qubit. To achieve greater
resilience, we’ll need to explore more advanced codes and introduce the concept of fault tolerance.

## Conclusions

We like to think of quantum error correction as a classic steam engine, steadily chugging through
three essential steps: entangling the data and auxiliary qubits, extracting the syndrome by
measuring the auxiliaries, and then decoding and correcting any detected errors. Once this engine is
up and running, it keeps going until the computation is complete, tirelessly counteracting the
physical noise that plagues any real-world quantum system.

In this demo, we explored some of the core concepts behind QEC theory. More importantly, we
demonstrated how to integrate these components into a single hybrid workflow. We used Loom to design
the experiment at a high level, and Catalyst to compile both quantum and classical routines into a
unified program---exactly what’s needed to keep this error-correcting engine in motion.

What next? Well, one can start exploring how to perform actual computations on these logical
qubits---and, step by step, transition from simple repetition codes to more sophisticated quantum
error correction engines. I mean, codes!

## References
