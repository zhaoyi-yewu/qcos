<!-- 由 demo2md.py 从 tutorial_how_to_use_qualtran_with_pennylane/demo.py 转换 -->

## Simulating Qualtran Bloqs

With barely any work, you can drop Qualtran Bloqs into executable PennyLane circuits!
You only need one class: :class:`~pennylane.FromBloq` which wraps a Qualtran `Bloq` as a
PennyLane operation. It faithfully converts any Bloq into an
:class:`~pennylane.operation.Operation` containing the usual methods and attributes such as
:func:`~pennylane.operation.Operation.decomposition` and
:func:`~pennylane.operation.Operation.matrix`.

Let's see how it works! In the following example, we wrap a Qualtran `XGate` instance using
:class:`~pennylane.FromBloq`. Qualtran Bloqs don't always apply to specific wires and
may not have wires defined. But PennyLane operations do apply to specific wires, so we need to
provide qubit information to :class:`~pennylane.FromBloq` via the `wires` argument.

We can see that the output is a :class:`~.pennylane.io.FromBloq` instance, whose properties are
the same as PennyLane's :class:`~pennylane.PauliX` operator.

When wire requirements are complicated, you can use the :func:`~.pennylane.bloq_registers`
helper function to generate the input values for `wires`:

This will create register names in accordance to the Bloq's signature. Here, the function created
one `'q'` register with a single qubit as required by `XGate`. You will see an additional
example in the next section.

Expanding PennyLane circuits with Qualtran Bloqs

```

Let's look at a more complicated example! Qualtran has a special type of addition operation, known
as Galois Field Addition or `GF2Addition <https://qualtran.readthedocs.io/en/latest/bloqs/gf_arithmetic/gf2_addition.html#gf2addition>`_,
that is not implemented in PennyLane. You can think of it
as a binary addition that doesn't allow carrying. Let's use the combined force of PennyLane and
Qualtran to bring ``GF2Addition`` to life!
We will use it below to calculate the result of $5 + 10$ in binary.

Wow! We used a Qualtran Bloq as a PennyLane template without any additional
work. With Qualtran's expansive library of quantum algorithms, you can now build a greater
variety of circuits using a combination of PennyLane templates and Qualtran Bloqs.

## Analyzing PennyLane Circuits with Qualtran

Now, we'll show you how to convert PennyLane objects to Qualtran Bloqs using the
:func:`~pennylane.to_bloq` function
and how to analyze them with Qualtran tools
like `drawing call graphs <https://qualtran.readthedocs.io/en/latest/reference/qualtran/drawing/show_call_graph.html>`_,
`counting qubits <https://qualtran.readthedocs.io/en/latest/resource_counting/qubit_counts.html>`_,
and `counting gates <https://qualtran.readthedocs.io/en/latest/reference/qualtran/drawing/show_counts_sigma.html>`_.
For brevity, we'll 
mainly cover how operators get converted to Bloqs in our examples, but functions of operators and
``QNodes`` work just the same.

There are three main options for the conversion. We'll briefly introduce them here but go into
greater detail in subsequent sections:

* Smart defaults: In this option, PennyLane chooses what Qualtran Bloq to translate to. If an option exists,
    we'll give you a Qualtran Bloq that is highly similar to the PennyLane operator.

* Custom mapping: Want something different from the smart default? Don't worry, you can customize


* Wrapping: Think of this as an analogue of :class:`~pennylane.FromBloq`. It faithfully converts any operator, ``QNode``, or
    Qfunc into a Bloq. The output is a :class:`~pennylane.io.ToBloq` instance.

These options are all accessible through the :func:`~pennylane.to_bloq` function. In the
following sections, we'll explore how we can wield this powerful function to get all the
functionality introduced above.

Smart defaults
~~~~~~~~~~~~~~

By default, ``qp.to_bloq`` tries its best to translate PennyLane objects to Qualtran-native
objects. This makes certain Qualtran functionalities, such as gate counting and
`generalizers <https://qualtran.readthedocs.io/en/latest/reference/qualtran/resource_counting/generalizers.html>`_,
work more seamlessly. In the following example, PennyLane's :class:`~pennylane.PauliX` operator is
mapped directly to Qualtran's ``XGate``.

Note that not all PennyLane operators are as straightforward to map as the
:class:`~pennylane.PauliX` operator. For example, PennyLane's
:class:`~pennylane.QuantumPhaseEstimation` could be mapped to a variety of Qualtran quantum phase
estimation (QPE) Bloqs, such as
`TextbookQPE <https://qualtran.readthedocs.io/en/latest/bloqs/phase_estimation/text_book_qpe.html>`_ or
`QubitizationQPE <https://qualtran.readthedocs.io/en/latest/bloqs/phase_estimation/qubitization_qpe.html>`_. 
In cases where the mapping is ambiguous, we get the smart default:

We can use Qualtran's
`show_call_graph <https://qualtran.readthedocs.io/en/latest/reference/qualtran/drawing/show_call_graph.html>`_
to investigate how :class:`~pennylane.QuantumPhaseEstimation` is mapped. This tool lets you visualize the
full stack of a quantum circuit and analyze what causes specific algorithms and gates to be called
and how often.


![](../_static/demonstration_assets/how_to_use_qualtran_with_pennylane/smart_default.svg)

Below, we see that ``LPResourceState`` has replaced ``RectangularWindowState`` as defined in the
custom map:


    show_call_graph(qpe_bloq, max_depth=1)

![](../_static/demonstration_assets/how_to_use_qualtran_with_pennylane/lpresource.svg)

Wrapping a PennyLane quantum function or operator as a ``ToBloq`` is similar to wrapping a
Qualtran Bloq as a ``FromBloq``. A wrapped PennyLane object acts like a Bloq: it can be analyzed
using the language of Qualtran to simulate algorithms, estimate resource requirements, draw
diagrams, and more. 

We can choose to wrap our PennyLane :class:`~pennylane.QuantumPhaseEstimation` simply by setting
``map_ops`` to ``False``. This wraps the operators as a ``ToBloq`` object and keeps the original
PennyLane object information.

The call graph below shows how the wrapped version of :class:`~pennylane.QuantumPhaseEstimation`
preserves the PennyLane definition of the operator:


    show_call_graph(wrapped_qpe_bloq, max_depth=1)

![](../_static/demonstration_assets/how_to_use_qualtran_with_pennylane/wrapped_qpe_bloq.svg)

Here, we can clearly see that the resource counts for the two methods are distinctly different.
This is because the underlying implementations for the two QPE operators differ.

When Qualtran computes the resource counts for a ``ToBloq``, it first checks if there is a call
graph defined. If it is defined, Qualtran uses that call graph to compute the resource count
estimates. If it is not defined, Qualtran uses the PennyLane decomposition or the PennyLane 
:mod:`~.pennylane.estimator` module to compute the resource count estimates.

Since computing the PennyLane decompositions is expensive, many PennyLane templates such as QPE
have call graphs defined when wrapped as a ``ToBloq`` object. By defining these call graphs,
you can now efficiently compute resource count estimates for circuits that may require thousands
of qubits and trillions of gates.

There is one caveat to note: for performance reasons, the call graphs sometimes differ from the
actual decomposition. This means you may get more optimal, but still accurate, counts than what
the original PennyLane decomposition might have prescribed. As we continue to develop both the 
PennyLane-Qualtran integration and PennyLane itself, these call graphs will evolve as well.
```
