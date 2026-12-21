<!-- 由 demo2md.py 从 tutorial_odegen/demo.py 转换 -->

We are going to consider a system of transmon qubits described by the Hamiltonian

The first term describes the single qubits with frequencies $\\omega_i.$
The second term describes the driving with drive amplitudes $\\Omega_i,$ drive frequencies $\\nu_i$ and phases $\\phi_i.$
You can check out our [recent demo on driving qubits on OQC's Lucy](demos/oqc_pulse) if
you want to learn more about the details of controlling transmon qubits.
The third term describes the coupling between neighboring qubits. We only have two qubits and a simple topology of
$\\mathcal{C} = {(0, 1)},$ hence only one coupling constant $g\_{01}.$
The coupling is necessary to generate entanglement, which is achieved with cross-resonant driving in fixed-coupling
transmon systems, as is the case here.

We will use realistic parameters for the transmons, taken from the `coaxmon design paper <https://arxiv.org/abs/1905.05670>`\_ [^Patterson]
(this is the blue-print for the transmon qubits in OQC's Lucy that you can [access on a pulse level in PennyLane](demos/oqc_pulse)).
In order to prepare the singlet ground state, we will perform a cross-resonance pulse, i.e. driving one qubit at its coupled neighbor's
frequency for entanglement generation (see [^Patterson] or [^Krantz]) while simultaneously driving the other qubit on resonance.
We choose a gate time of $100 \\text{ ns}.$ We will use a piecewise constant function :func:`~pennylane.pulse.pwc` to parametrize both
the amplitude $\\Omega_i(t)$ and the phase $\\phi_i(t)$ in time, with `t_bins = 10` time bins to allow for enough flexibility in the evolution.

We can now define the cost function that computes the expectation value of
the Heisenberg Hamiltonian after evolving the state with the parametrized pulse Hamiltonian.
We then define the two separate qnodes with ODEgen and SPS as their differentiation methods, respectively.

We note that for as long as we use a simulator, there is naturally no difference between the gradients obtained
from direct backpropagation and using ODEgen.

This allows us to use direct backpropagation in this demo, which is always faster in simulation.
We now have all the ingredients to run VQE with ODEgen and SPS. We define the following standard
optimization loop and run it from the same random initial values
with ODEgen and SPS gradients.

We see that with analytic gradients (ODEgen), we can reach the ground state energy within 100 epochs, whereas with SPS gradients we cannot find the path
towards the minimum due to the stochasticity of the gradient estimates. Note that the convergence of the optimization is sensitive to the initial guess.
In this demonstration, both optimizations start from the same (random) initial point. This picture solidifies when repeating this procedure for multiple
runs from different random initializations, as was demonstrated in [^Kottmann].

We also want to make sure that this is a fair comparison in terms of quantum resources. In the case of ODEgen, we maximally have $\\mathcal{R}\_\\text{ODEgen} = 2 (4^n - 1) = 30$ expectation values.
For SPS we have $2 N_g N_s = 32$ (due to $N_g = 2$ and $N_s=8$ time samples per gradient that we chose in `num_split_times` above). Thus, overall, we require fewer
quantum resources for ODEgen gradients while achieving better performance.

## Conclusion

We introduced ODEgen for computing analytic gradients of pulse gates and showcased its advantages in simulation with an example using VQE.
The method is particularly well-suited for quantum computing architectures that build complexity from few-qubit gates, as is the case
for superconducting qubit architectures.
We invite you to play with ODEgen yourself. Note that this feature is amenable to hardware and you can compute gradients on OQC's Lucy via PennyLane.
We show you how to connect to Lucy and run pulse gates in our [recent demo](demos/oqc_pulse).
Running VQE using ODEgen on hardware has recently been demonstrated in [^Kottmann] and you can directly find `the code here <https://github.com/XanaduAI/Analytic_Pulse_Gradients/tree/main/VQE_OQC>`\_.
