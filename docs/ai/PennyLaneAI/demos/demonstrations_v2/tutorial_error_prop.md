<!-- 由 demo2md.py 从 tutorial_error_prop/demo.py 转换 -->

How to track algorithmic error using PennyLane

In order to accurately determine the resources required to run a given quantum workflow, one must carefully track
and propagate the sources of error within the many algorithms that make up the workflow. Furthermore, there are
a variety of different errors to keep track of:

- **Input / Encoding Error:** The error from embedding classical data into the quantum circuit (e.g. initial state prep).
- **Algorithm-specific Error:** The error caused by the structure of the algorithm itself (e.g. QPE with limited readout qubits).
- **Approximate Decomposition Error:** The error caused by decomposing gates approximately (e.g. Clifford + T decomposition).
- **Hardware Noise Error:** The error introduced by noisy quantum channels (e.g. :class:`~.pennylane.BitFlip`, :class:`~.pennylane.PhaseFlip`).
- **Measurement Uncertainty:** The error from the probabilistic nature of quantum measurement (e.g. multiple samples required for state tomography).

We refer to the first three of these as "Algorithmic Error". Typically, these types of error computations are performed by
hand due to the variety of error metrics and the specific handling of such errors for each subroutine. In
this demo, we present the latest tools in PennyLane which **automatically** track algorithmic error.

![](../_static/demo_thumbnails/opengraph_demo_thumbnails/OGthumbnail_large_error-prop_2024-05-01.png)

## Quantify Error using the Spectral Norm

Before we can track the error in our quantum workflow, we need to quantify it. A common method for quantifying the error
between operators is to compute the "distance" between them; specifically, the spectral norm of the difference between
the operators. We can use the new :class:`~.pennylane.resource.error.SpectralNormError` class to compute and represent this error.
Consider for example, that instead of applying :code:`qp.RX(1.234)` we incur some *rounding* error in the rotation angle;
how much error would the resulting operators have?

We can compute this easily with PennyLane:

The error in the operator increases as we round the rotation angle to fewer decimal places as expected.
Now that we can quantify the error, let's track the error for one of the most common workflows in quantum
computing: time evolving a quantum state under a given Hamiltonian!

## Tracking Errors in Hamiltonian Simulation

Time evolving a quantum state under a Hamiltonian requires generating the unitary $\\hat{U} = \\exp(iHt).$
In general it is difficult to prepare this operator exactly, so it is instead prepared approximately.
The most common method to accomplish this is the Suzuki-Trotter product formula [^TrotterError]. This
subroutine introduces **algorithm-specific error** as it produces an approximation to the matrix exponential
operator.

Let's explicitly compute the error from this algorithm for a simple Hamiltonian:

In general, exactly computing the spectral norm is computationally expensive for larger systems as it requires
diagonalizing the operators. For this reason, we typically use upper bounds on the spectral norm error
in the product formulas.

We provide two common methods for bounding the error from literature [^TrotterError].
They can be accessed by using :code:`op.error()` and specifying the :code:`method` keyword argument:

## Custom Error Operations

With the new :class:`~.pennylane.resource.error.SpectralNormError` and :class:`~.pennylane.resource.ErrorOperation`
classes it's easy for anyone to define their own custom operations with error. All we need to do is to specify
how the error is computed. Once the error function is defined, PennyLane tracks and propagates the error
through the circuit. This makes it easy for us to add and combine multiple error operations together in a
quantum circuit. In the following example we define a custom operation with error to act as an approximate
decomposition.

Suppose, for example, that our quantum
hardware does not natively support rotation gates (:class:`~.pennylane.RX`,
:class:`~.pennylane.RY`, :class:`~.pennylane.RZ`). How could we decompose the :class:`~.pennylane.RX` gate?

Notice that $\\hat{R\_{x}}(\\frac{\\pi}{4}) = \\hat{H} \\cdot \\hat{T} \\cdot \\hat{H}$
up to a global phase $e^{i \\frac{\\pi}{8}}.$

We can approximate the :class:`~.pennylane.RX` gate by *rounding* the rotation angle to the lowest multiple
of $\\frac{\\pi}{4},$ then using multiple iterations of the sequence above.
The **approximation error** we incur from this decomposition is given by the expression:

```
\epsilon = \sqrt{2 - 2 \cdot sin(\theta)},
```

where $\\theta = \\frac{\\pi \\ - \\ \\Delta\_{\\phi}}{2}$ and $\\Delta\_{\\phi}$ is the
absolute difference between the true rotation angle and the next lowest multiple of $\\frac{\\pi}{4}.$

We can take this approximate decomposition and turn it into a PennyLane operation simply by inheriting
from the :class:`~.pennylane.resource.ErrorOperation` class, and defining the error method:

We can verify that evaluating the expression for the approximation error gives us the same result as
explicitly computing the error. Notice that we can access the error of our new operator in the same way
we did for Hamiltonian simulation, using :code:`op.error()`.

## Bringing it All Together

Tracking the error for each component individually is great, but we ultimately want to put these
pieces together in a quantum circuit. PennyLane now automatically tracks and propagates these errors through
the circuit. This means we can write our circuits as usual and get all the benefits of error tracking for free.

Along with executing the circuit, we can also compute the error in the circuit through :func:`~.pennylane.specs`:

## Conclusion

In this demo, we showcased the new :class:`~.pennylane.resource.error.SpectralNormError` and
:class:`~.pennylane.resource.ErrorOperation` classes in PennyLane. We also highlighted the new functionality
in :class:`~.pennylane.TrotterProduct` class to compute error bounds in product formulas.
We explained how to construct a custom error operation and used it in a simple workflow to
propagate the error through the circuit. Accurately tracking the error in our workflows allows us to
make more resource-efficient algorithms, ultimately unlocking new applications. We hope that you can make
use of these tools in your cutting-edge research workflows.

## References

```
Andrew M. Childs, Yuan Su, Minh C. Tran, Nathan Wiebe, and Shuchen Zhu,
"Theory of Trotter Error with Commutator Scaling".
`Phys. Rev. X 11, 011020 (2021)
<https://journals.aps.org/prx/abstract/10.1103/PhysRevX.11.011020>`__
```
