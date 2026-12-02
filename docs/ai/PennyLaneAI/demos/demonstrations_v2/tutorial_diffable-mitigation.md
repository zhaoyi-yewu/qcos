<!-- 由 demo2md.py 从 tutorial_diffable-mitigation/demo.py 转换 -->

We are going to use the transverse field Ising model Hamiltonian $H = - \\sum_i X_i X\_{i+1} + 0.5 \\sum_i Z_i$ as our observable:

The quantum function, the expectation value of $H,$ can then be executed on the noisy or ideal device
by creating respective QNodes for both. As our ansatz, we'll use a :class:`~.pennylane.SimplifiedTwoDesign` with all-constant parameters set to `1`:

We can then simply transform the noisy QNode $f^{⚡}$ with :func:`~.pennylane.noise.mitigate_with_zne` to generate $\\tilde{f}.$
If everything goes as planned, executing the mitigated QNode is then closer to the ideal result:

The transforms provided for the `folding` and `extrapolate` arguments can be treated as default black boxes for the moment.
We will explain them in more detail in the following section.

The cool thing about this new mitigated QNode is that it is still differentiable! That is, we can compute its gradient as usual:

## Under the hood of Zero Noise Extrapolation

What is happening here under the hood? The basic idea of ZNE is to artificially increase the noise in a circuit,
controlled by a parameter $\\lambda$ that is called the \`\`scale_factor`,` to then be able to extrapolate back to zero noise.

Consider two circuits: $U$ and $U U^\\dagger U.$ They are logically equivalent, but we can expect the latter to have more noise due its larger gate count.
This is the underlying concept of unitary folding, which is used to artificially increase the noise of a quantum function. Given a unitary circuit $U = L_d .. L_1,$
where $L_i$ can be either a gate or layer, we use :func:`~.pennylane.noise.fold_global` to construct

where $n = \\lfloor (\\lambda - 1)/2 \\rfloor$ and $s = \\lfloor \\left((\\lambda -1) \\mod 2 \\right) (d/2) \\rfloor$ are determined via the `scale_factor` $\\lambda.$

The version of ZNE that we are showcasing is simply executing the noisy quantum function $f^{⚡}$ for different scale factors,
and then extrapolate to $\\lambda \\rightarrow 0$ (zero noise). This is done with a polynomial fit in $f^{⚡}$ as a function of $\\lambda.$
Note that `scale_factor = 1` corresponds to the original circuit, i.e. the noisy execution.

We see that the mitigated result comes close to the ideal result, whereas the noisy result is further off (see value at `scale_factor=1`).

Note that this folding scheme is relatively simple and only really is sensible for integer values of `scale_factor`. At the same time, `scale_factor` is
limited from above by the noise as the noisy quantum function quickly decoheres under this folding. I.e., for $\\lambda\\geq 4$ the results are typically already decohered.
Therefore, one typically only uses `scale_factors = [1, 2, 3]`.
In principle, one can think of more fine grained folding schemes and test them by providing custom folding operations. How this can be done in PennyLane with the given
API is described in :func:`~.pennylane.noise.mitigate_with_zne`.

Note that Richardson extrapolation, which we used to define the `mitigated_qnode`, is just a fancy
way to describe a polynomial fit of `order = len(x) - 1`.
Alternatively, you can use :func:`~.pennylane.noise.poly_extrapolate` and manually pass the order via a keyword argument `extrapolate_kwargs={'order': 2}`.

## Differentiable mitigation in a variational quantum algorithm

We will now use mitigation while we optimize the parameters of our variational circuit to obtain the ground state of the Hamiltonian
— this is the variational quantum eigensolving (VQE), see [demos/tutorial_vqe](demos/tutorial_vqe).
Then, we will compare VQE optimization runs for the ideal, noisy, and mitigated QNodes and see that the mitigated one comes close to the ideal (zero noise) results,
whereas the noisy execution is further off.

We see that during the optimization we are for the most part significantly closer to the ideal simulation and
end up with a better energy compared to executing the noisy device without ZNE.

So far we have been using PennyLane gradient methods that use `autograd` for simulation and `parameter-shift` rules for real device
executions. We can also use the other interfaces that are supported by PennyLane, `jax` and `torch`, in the usual way
as described in the interfaces section of the documentation [introduction/interfaces](introduction/interfaces).

## Differentiating the mitigation transform itself

In the previous sections, we have been concerned with differentiating `through` the mitigation transform. An interesting direction for future work
is differentiating the transform itself [^DiffableTransforms]. In particular, the authors in [^VAQEM] make the interesting observation
that for some error mitigation schemes, the cost function is smooth in some of the mitigation parameters. Here, we show one of their
examples, which is a time-sensitive dynamical decoupling scheme:

![](/_static/demonstration_assets/diffable-mitigation/Mitigate_real_vs_sim3.png)

```
Time-sensitive dynamical decoupling scheme.
```

In this mitigation technique, the single qubit state is put into an equal superposition:
$|+\\rangle = (|0\\rangle + |1\\rangle)/\\sqrt{2}.$ During the first idle time $t_1,$ the state is altered due to noise.
Applying $X$ reverses the roles of each computational basis state. The idea is that the noise in the second idle time
$T-t_1$ is cancelling out the effect of the first time window. We see that the output fidelity is a smooth function of $t_1.$
This was executed on `ibm_perth`, and we note that simple noise models,
like the simulated IBM device, do not suffice to reproduce the behavior of the real device.

Obtaining the gradient with respect to this parameter is difficult.
Formally, writing down the derivative of this transform with respect to the idle time in order to derive its parameter-shift
rules would require access to the noise model.
This is very difficult for a realistic scenario. Further, most mitigation parameters are integers and would have
to be smoothed in a differentiable way. A simple but effective strategy is using finite differences for the gradient with respect to mitigation parameters.

Overall, this is a nice example of a mitigation scheme where varying the mitigation parameter has direct impact to the simulation result.
It is therefore desirable to be able to optimize this parameter at the same time as we perform a variational quantum algorithm.

## Conclusion

We demonstrated how zero-noise extrapolation can be seamlessly incorporated in a differentiable workflow in PennyLane to achieve better results.
Further, the possibility of differentiating error mitigation transforms themselves has been discussed and we have seen
that some mitigation schemes require execution on real devices or more advanced noise simulations.

## References

```
Olivia Di Matteo, Josh Izaac, Tom Bromley, Anthony Hayes, Christina Lee, Maria Schuld, Antal Száva, Chase Roberts, Nathan Killoran.
"Quantum computing with differentiable quantum transforms."
`arXiv:2202.13414 <https://arxiv.org/abs/2202.13414>`__, 2021.


Gokul Subramanian Ravi, Kaitlin N. Smith, Pranav Gokhale, Andrea Mari, Nathan Earnest, Ali Javadi-Abhari, Frederic T. Chong.
"VAQEM: A Variational Approach to Quantum Error Mitigation."
`arXiv:2112.05821 <https://arxiv.org/abs/2112.05821>`__, 2021.
```
