<!-- 由 demo2md.py 从 how_to_use_qiskit1_with_pennylane/demo.py 转换 -->

To follow along, we recommend installing the PennyLane-Qiskit plugin in a separate virtual environment.

This will install PennyLane, the plugin, and the latest Qiskit 1.0 version that the plugin supports.
If you use an environment that contains a pre-1.0 version of Qiskit, upgrading to Qiskit 1.0 could

To show how easy this is, let’s say we have this simple circuit in Qiskit 1.0.

{'0': 523, '1': 501}

{'0': 474, '1': 550}

## Converting Qiskit 1.0 code to PennyLane

This is probably what a lot of the audience is wondering: “Can I combine my existing work in Qiskit
with PennyLane?” *YES.* And don’t worry, you don’t need to import a ton of things or use a bunch of
functions — you only need to know *two* functions:

- :func:`~pennylane.from_qiskit`: converts an entire Qiskit `QuantumCircuit` — the whole thing — into a
  PennyLane quantum function. It will faithfully convert Qiskit-side measurements (even mid-circuit
  measurements), or you can append Pennylane-side measurements directly to it.

- :func:`~pennylane.from_qiskit_op`: converts a `SparsePauliOp` in Qiskit 1.0 to the equivalent operator
  in PennyLane.

Both of these functions give you all the functionality you need to access PennyLane’s features and
user interface starting from the side of Qiskit 1.0. Let’s look at an example where both of these
functions are used.

\[SparsePauliOp(['ZZIII'],
coeffs=[1.+0.j]), SparsePauliOp(['IZZII'],
coeffs=[1.+0.j]), SparsePauliOp(['IIZZI'],
coeffs=[1.+0.j]), SparsePauliOp(['IIIZZ'],
coeffs=[1.+0.j])\]

[0.98071685 0.96180554 0.96180554 0.96180554]

[Z(3) @ Z(4), Z(2) @ Z(3), Z(1) @ Z(2), Z(0) @ Z(1)]

Next, we show how to convert the Qiskit `QuantumCircuit`, `qc`, to PennyLane with `qp.from_qiskit`. We
can append the measurements — expectation values (:func:`~pennylane.expval`) of `pl_operators` — with the
`measurements` keyword argument, which accepts a list of PennyLane measurements.

The last thing to do is make `pl_func` a QNode. We can’t decorate `pl_qfunc` with
`@qp.qnode`, but we can equivalently wrap it with `qp.QNode` and supply the device.

[0.9807168489852623, 0.961805537883582, 0.961805537883582, 0.961805537883582]

\[array(\[\[[0, 0, 0, 0, 1],
[1, 1, 1, 0, 1],
[0, 1, 0, 0, 0],
[1, 1, 0, 0, 0],
[0, 0, 0, 0, 0]\],

```
        [[0, 0, 2, 2, 1],
         [2, 0, 2, 0, 1],
         [1, 0, 2, 0, 2],
         [1, 0, 1, 1, 1],
         [1, 0, 2, 0, 2]]], dtype=int8)]
```

## A real-world example

One of the things you’ll almost certainly encounter in the wild is a cost function to optimize with
tunable parameters belonging to a circuit — it’s common 😉! PennyLane is a great option for these
problems because of its end-to-end differentiability and long list of `optimization methods <https://pennylane.ai/search/?contentType=DEMO&categories=optimization&sort=publication_date>`\_ you can
leverage. So, maybe you have a home-cooked [variational circuit](/glossary/variational_circuit/) written in Qiskit and you want to
access PennyLane’s seamless differentiability — yep, the PennyLane-Qiskit plugin has you covered
here, too 🙌.

To keep things simple, let’s use the following Qiskit circuit as our variational circuit.

![](../_static/demonstration_assets/how_to_use_qiskit_1_with_pennylane/qiskit_parameterized_circuit.png)

[0.8253356149096783, 0.7648421872844883, 0.9820042351172701]

You’ll notice, too, that `pl_func` has the call signature that you would expect:
`pl_qfunc(phis, theta)`, just like the name we gave them when we defined them in Qiskit
(`ParameterVector("phis", n-1)` and `Parameter("theta")`).

With the circuit being immediately differentiable to PennyLane, let’s define a dummy cost function
that will sum the output of `differentiable_circuit`.

Now we’re in business and can optimize! You can use any suitable optimizer in PennyLane that you
like, and by calling its `step_and_cost` method you can access the updated parameters and cost
function value after each optimization step.

Optimized parameters: phis = [3.12829384 3.12823583], theta = [3.1310224]
Optimized cost function value: -2.999796472821245

## Further resources

There’s so much more to learn about what’s possible in PennyLane, and if you’re coming from Qiskit
you’re in good hands! The `PennyLane-Qiskit plugin <https://docs.pennylane.ai/projects/qiskit/en/stable/>`\_\_ is your personal chaperone to the PennyLane
ecosystem. You can dive deeper into what’s possible with the PennyLane-Qiskit plugin by visiting the
plugin homepage and, in the
meantime, if you have any questions about the plugin, PennyLane, or even Qiskit, drop a question on
our `Discussion Forum <https://discuss.pennylane.ai>`\_\_ and we’ll promptly respond.

Now that you’ve used PennyLane, every road in the wonderful world of quantum programming SDKs is
open with no set speed limits 🏎️. Explore our website to see
the latest and greatest `PennyLane features </features/>`__, `Demos </demonstrations/>`__ and our `blog posts </blog/>`__, and follow us on
`LinkedIn <https://www.linkedin.com/company/pennylaneai/>`__ or `X (formerly Twitter) <https://twitter.com/PennyLaneAI>`\_\_ to stay updated!
