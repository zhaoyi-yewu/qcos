<!-- 由 demo2md.py 从 re_how_to_use_pennylane_for_resource_estimation/demo.py 转换 -->

Estimating the Resources of existing PennyLane workflows

```

Let's say you've already written your workflow as a PennyLane circuit.
To estimate the resources of PennyLane workflows, you can simply invoke
:func:`qre.estimate <pennylane.estimator.estimate.estimate>`
directly on the QNode.

We demonstrate this with a $25 \times 25$ honeycomb lattice of spins.  
Here, we generate the Hamiltonian ourselves, using the
:func:`qp.spin.kitaev <pennylane.spin.kitaev>` function,
and group the Hamiltonian terms into qubit-wise
commuting groups:

Here we define our circuit for Hamiltonian simulation.

Now, let’s import our quantum resource :mod:`estimator <pennylane.estimator>`.

Just call :func:`qre.estimate <pennylane.estimator.estimate.estimate>`
to generate the resource estimates:

Fast estimation with less information
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

We can capture this information in a compact representation
using the
:class:`qre.PauliHamiltonian <pennylane.estimator.compact_hamiltonian.PauliHamiltonian>`:

Similarly, we can then use existing resource
`operators <https://docs.pennylane.ai/en/stable/code/qp_estimator.html#id1>`__ and
`templates <https://docs.pennylane.ai/en/stable/code/qp_estimator.html#resource-templates>`__
from the :mod:`estimator <pennylane.estimator>` module to express our circuit.
These
:class:`ResourceOperator <pennylane.estimator.resource_operator.ResourceOperator>`
classes, like the ``PauliHamiltonian`` above, are designed to require minimal information
--- avoiding costly compute ---
while still providing trustworthy estimates.

This circuit is purely for resource estimation and it **cannot be executed for simulation**.
That's what makes resource estimation so fast ⚡.

The cost of an algorithm is typically quantified by the number of logical qubits required and the
number of gates used.
While different hardware may natively support different gatesets,
the default gateset used by :mod:`estimator <pennylane.estimator>` is:
``{'Hadamard', 'S', 'CNOT', 'T', 'Toffoli', 'X', 'Y', 'Z'}``.

We now have a representation of our workflow using resource
operators and a resource Hamiltonian. As before, we simply call
:func:`qre.estimate <pennylane.estimator.estimate.estimate>`
to estimate the resources:

Our resource estimate was generated in the blink of an eye 👁️.

We can also analyze the resources of an individual
:class:`ResourceOperator <pennylane.estimator.resource_operator.ResourceOperator>`.
This can be helpful in determining which operators in a workflow demand the most resources.

For example, let's consider the resource estimates of
``qre.TrotterPauli``, and see how it changes as we provide additional
information:

Providing additional information can help to produce more accurate resource estimates.
In the case of our
:class:`qre.PauliHamiltonian <pennylane.estimator.compact_hamiltonian.PauliHamiltonian>`,
we can split the terms into groups of commuting terms:

Let’s see how the cost of ``qre.TrotterPauli`` differs in these two cases:

Just compare T gates:

By splitting our terms into groups, we’ve managed to reduce the ``T`` gate count of our
Trotterization by over 30 percent!

Here are the resources for our entire circuit using the updated Hamiltonian:

We can also configure the gateset to obtain resource estimates at various levels of abstraction.
Here, we configure a high-level gateset which adds gate types such as rotations, and a low
level-gateset limited to just ``Hadamard``, ``CNOT``, ``S``, and ``T`` gates.

We can see how the resources manifest at these different levels.

When decomposing our algorithms to a particular gateset, it is often the case that we only have some
approximate decomposition of a building-block into the target gateset. For example, approximate
state loading to some precision, or rotation synthesis within some precision of the rotation angle.

These approximate decompositions are accurate within some error threshold; tuning this error
threshold impacts the required resources. We can set and tune these errors using a
resource configuration: :class:`ResourceConfig <pennylane.estimator.resource_config.ResourceConfig>`.

Notice that a more precise estimate requires more ``T`` gates!

The :mod:`estimator <pennylane.estimator>` module also provides functionality for
writing custom decompositions and custom resource operators.
To find out how, check out our documentation for
:class:`ResourceConfig <pennylane.estimator.resource_config.ResourceConfig>`
and :class:`ResourceOperator <pennylane.estimator.resource_operator.ResourceOperator>`!

Comparing estimates: Full vs. Resource workflows
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

We've shown that you can estimate your workflow's resources
using both typical PennyLane circuits, and circuits written with
:class:`ResourceOperator <pennylane.estimator.resource_operator.ResourceOperator>`
classes.

Now, we'll demonstrate that the resource estimates are consistent across both of these cases.

Let's return to a $25 \times 25$ unit honeycomb lattice of spins.  
We'll use :mod:`estimator <pennylane.estimator>` to make sure everything matches.

The resulting data can be easily compared for a sanity check.

Notice how much faster it was to prepare
the resource Hamiltonian for estimation!

Here's the resource estimate from our earlier *execution* circuit.

Let's validate the results by comparing with our resource *estimation* circuit.

The numbers check out!
```
