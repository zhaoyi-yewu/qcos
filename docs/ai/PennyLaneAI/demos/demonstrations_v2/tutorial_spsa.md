<!-- 由 demo2md.py 从 tutorial_spsa/demo.py 转换 -->

We will execute a few optimizations in this demo, so let's prepare a convenience
function that runs an optimizer instance and records the cost values
along the way. Together with the number of executed circuits, this will be an
interesting quantity to evaluate the optimization cost on hardware!

Once we have defined each piece of the optimization, there's only one
remaining component required: the *SPSA optimizer*.
We'll use the :class:`~pennylane.SPSAOptimizer` built into PennyLane,
for 200 iterations in total.

Choosing the hyperparameters
^^^^^^^^^^^^^^^^^^^^^^^^^^^^

The `SPSAOptimizer` allows us to choose the initial value of two
hyperparameters for SPSA: the $c$ and $a$ coefficients. Recall
from above that the $c$ values control the scale of the random shifts when
evaluating the cost function, while the $a$ coefficient is analogous to a
learning rate and affects the rate at which the parameters change at each update
step.

With stochastic approximation, specifying such hyperparameters significantly
influences the convergence of the optimization for a given problem. Although
there is no universal recipe for selecting these values (as they depend
strongly on the specific problem), [^spall_implementation] includes
guidelines for the selection. In our case, the initial values for $c$
and $a$ were selected as a result of a grid search to ensure a fast
convergence. We further note that apart from $c$ and $a,$ there
are further coefficients that are initialized in the `SPSAOptimizer`
using the previously mentioned guidelines. For more details, also consider the
`PennyLane documentation of the optimizer <https://docs.pennylane.ai/en/stable/code/api/pennylane.SPSAOptimizer.html>`\_\_

Now let's perform the same optimization using gradient descent. We set the
step size according to a favourable value found after grid search for fast
convergence.

SPSA and gradient descent comparison
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

At this point, nothing else remains but to check which of these approaches did better!

It seems that SPSA performs great and it does so with significant savings when
compared to gradient descent!

Let's take a deeper dive to see how much better it actually is by computing
the ratio of required circuit executions to reach an absolute accuracy of 0.01.

This means that SPSA found the minimum up to an absolute accuracy of 0.01 while
using multiple times fewer circuit executions than gradient descent! That's an important
saving, especially when running the algorithm on actual quantum hardware.

## SPSA and the variational quantum eigensolver

Now that we've explored the theoretical underpinnings of SPSA and its use for a
toy problem optimization, let's use it
to optimize a real chemical system, namely that of the hydrogen molecule $H_2.$
This molecule was studied previously in the :doc:`introductory variational quantum eigensolver (VQE) demo <demos/tutorial_vqe>`, and so we will reuse some of
that machinery below to set up the problem.

The $H_2$ Hamiltonian uses 4 qubits, contains 15 terms, and has a ground
state energy of $-1.136189454088$ Hartree.

Since SPSA is robust to noise, let's see how it fares compared to gradient
descent when run on noisy hardware. For this, we will set up and use a simulated
version of IBM Q's hardware.

Note: you will need to be authenticated to IBMQ to run the following (commented) code.
Do not run the simulation on this device, as it will send it to real hardware
For access to IBMQ, the following statements will be useful:
from qiskit_ibm_provider import IBMProvider
IBMProvider.save_account("MY_API_TOKEN") # Save your IBMQ account to disk
The above line only needs to be run once.
List the providers to pick an available backend:
IBMProvider().backends() # List all available backends
dev = qp.device("qiskit.ibmq", wires=num_qubits, backend="ibmq_lima")

What does the optimization with gradient descent look like? Let's plot
the energy during optimization and compare it to the exact ground state
energy of the molecule:

On noisy hardware, the energy never quite reaches its true value, no matter
how many iterations are used. This is due to the noise as well as the stochastic
nature of quantum measurements and the way they are realized on hardware.
The simulator of the noisy quantum device allows us to observe these features.

VQE with SPSA
^^^^^^^^^^^^^

Now let's perform the same experiment using SPSA for the VQE optimization.
SPSA should use only 2 circuit executions per term in the expectation value.
Since there are 15 terms and we choose 160 iterations with two evaluations for
each gradient estimate, we expect 4800 total device
executions.

The SPSA optimization seems to have found a similar energy value.
We again take a look at how the optimization curves compare, in particular
with respect to the circuit executions spent on the task.

We observe here that the SPSA optimizer again converges in fewer device
executions than the gradient descent optimizer. 🎉

Due to the (simulated) hardware noise, however, the obtained energies are
higher than the true ground state energy.
In addition, the output still bounces around, which is due to shot noise
and the inherently stochastic nature of SPSA.

## Conclusion

SPSA is a useful optimization technique that may be particularly beneficial on
near-term quantum hardware. It uses significantly fewer circuit executions to achieve
comparable results as gradient-based methods, giving it the potential
to save time and resources. It can be a good alternative to
gradient-based methods when the optimization problem involves executing
quantum circuits with many free parameters.

There are also extensions to SPSA that could be interesting to explore in
this context. One, in particular, uses an adaptive technique to approximate
the *Hessian* matrix during optimization to effectively increase the
convergence rate of SPSA [^spall_hessian].

In addition, there is a proposal to use an SPSA variant of the quantum natural
gradient [^qnspsa].
This is implemented in PennyLane as well and we discuss it in the
[demo on QNSPSA](demos/qnspsa).

## References

James C. Spall, "`An Overview of the Simultaneous Perturbation Method for Efficient    Optimization <https://www.jhuapl.edu/SPSA/PDF-SPSA/Spall_An_Overview.PDF>`\_\_", 1998

J. C. Spall, "Implementation of the simultaneous perturbation algorithm

Electronic Systems, vol. 34, no. 3, pp. 817-823, July 1998, doi:
10.1109/7.705889.

J. C. Spall, "Adaptive stochastic approximation by the simultaneous

vol. 45, no. 10, pp. 1839-1853, Oct 2020, doi:
10.1109/TAC.2000.880982.

J. Gacon, C. Zoufal, G. Carleo, and S. Woerner "Simultaneous Perturbation
Stochastic Approximation of the Quantum Fisher Information",
`Quantum, 5, 567 <https://quantum-journal.org/papers/q-2021-10-20-567/>`\_\_, Oct 2021
