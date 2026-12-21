<!-- 由 demo2md.py 从 tutorial_how_to_import_qiskit_noise_models/demo.py 转换 -->

## Noise models in Qiskit and PennyLane

The noise models in Qiskit are built using the tools available in the
`noise module <https://qiskit.github.io/qiskit-aer/apidocs/aer_noise.html>`\_
of the `Qiskit-Aer` package. Each model is represented by a `NoiseModel <https://qiskit.github.io/qiskit-aer/stubs/qiskit_aer.noise.NoiseModel.html>`\_
object that contains `QuantumError <https://qiskit.github.io/qiskit-aer/stubs/qiskit_aer.noise.QuantumError.html>`\_
to describe the errors encountered in gate operations. Optionally, it may also have a
`ReadoutError <https://qiskit.github.io/qiskit-aer/stubs/qiskit_aer.noise.ReadoutError.html>`\_
that describes the classical readout errors.

Let's build a Qiskit noise model that inserts *depolarization* errors for single-qubit gates,
*bit-flip* errors for the target qubit of the two-qubit gates,
and *amplitude damping* errors for each measurement:

In contrast, the noise models in PennyLane are :class:`~.pennylane.NoiseModel`
objects with Boolean conditions that select the operation for which
we want to apply noise. These conditions are mapped to noise functions
that apply (or queue) the corresponding noise for the selected operation
or measurement process based on user-provided metadata. This allows
for a more functional construction, as we can see by recreating the
above noise model as shown below. For more information on this, check out our
[how-to for noise models in PennyLane](demos/tutorial_how_to_use_noise_models). 🧑‍🏫

It is important to verify whether these noise models work the intended way.
For this purpose, we will use them while simulating a
`GHZ state <https://en.wikipedia.org/wiki/Greenberger–Horne–Zeilinger_state>`\_ using the
`default.mixed <https://docs.pennylane.ai/en/stable/code/api/pennylane.devices.default_mixed.html>`\_
and `qiskit.aer <https://docs.pennylane.ai/projects/qiskit/en/latest/devices/aer.html>`\_
devices. Note that we require :func:`~.pennylane.add_noise` transform for
adding the PennyLane noise model but the Qiskit noise model is provided in
the device definition itself:

Preparing the devices

Now let's look at the results to compare the two noise models:

As the results are equal within a targeted tolerance,
we can confirm that the two noise models are equivalent.
Note that this tolerance can be further suppressed by
increasing the number of shots (`n_shots`) in the simulation.

To import this noise model as a PennyLane one, we simply do:

This conversion leverages the standard Kraus representation of the errors
stored in the `qk_noise_model`. Internally, this is done in a smart three-step process:

1. First, all the basis gates from the noise model are mapped to the corresponding PennyLane

1. Next, the operations with noise are mapped to the corresponding error channels

1. Finally, the :ref:`Boolean conditionals <intro_boolean_fn>`

This can be done for any noise model defined in Qiskit with a minor catch that
the classical readout errors are not supported yet in PennyLane.
However, we can easily re-insert quantum readout errors into our converted noise model.
Here's an example that adds `rmeas_fcond` and `rmeas_noise` (defined earlier) to
`pl_noise_model`:

## Conclusion
