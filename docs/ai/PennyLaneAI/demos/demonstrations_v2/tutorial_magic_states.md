<!-- 由 demo2md.py 从 tutorial_magic_states/demo.py 转换 -->

At the time of writing, PennyLane circuits with mid-circuit
measurements cannot return a state vector; therefore, we output the density matrix instead.
This is the density matrix of the target state after the T gate has been applied via
magic state injection. This result can be verified against the calculated state vector:

This confirms the intended effect of applying a non-Clifford rotation by consuming the magic state $|H\\rangle$.

**Why "magic"?** In their influential paper [^Bravyi2005], Bravyi and Kitaev not only presented a path to\
UQC via magic states but also proposed a method to prepare them starting from imperfect copies
of magic states. This purification process relies solely on Clifford operations and Pauli basis measurements.
The synergy of these two properties---enabling universality and being distillable through restricted
(Clifford) operations---is precisely why they were named "magic states".

## Preparing magic states

While magic states offer an elegant workaround for complex non-Clifford gate implementations,
their preparation remains resource-intensive, as will be shown below. Let's examine two methods for their preparation.

Magic state distillation

```

As the name suggests, magic state distillation (MSD) relies on using multiple copies of noisy 
magic states to purify them and, by consuming these noisy inputs, 
produce a single state of higher fidelity. This cycle can be repeated to achieve 
an arbitrarily low error rate. 

A typical protocol follows these steps:

1. **Preparation:** Prepare initial, imperfect magic states using non-Clifford gates. These input states are encoded 

   A common way to do this is starting with physical magic states and use Clifford 

2. **Encoding:** Process several copies of these logical qubits using Clifford operations to map them onto an 
   error-correcting (outer) code.
3. **Check:** Perform a syndrome measurement by measuring certain [stabilizers](demos/tutorial_stabilizer_codes)

4. **Results:** Decide whether to keep or discard the state based on the check results, which indicate 

   If the syndrome is trivial, the reduced state is kept as a higher-purity state; if an error is 
   detected, the state is discarded.

Notice the underlying structure of code concatenation: there is an outer code and 
several smaller inner codes. As such, the main operations in a distillation protocol are 
logical, executed across multiple error-correcting blocks, resulting in a significant resource overhead. 
For instance, in a 15-to-1 distillation protocol [^Fowler], fifteen logical qubits---each already
protected by an inner [surface code](demos/intro_to_surface_code)---are further encoded into a single block of a Reed-Muller 
code (outer code) to distill just one improved magic state.

See this [demo](demos/tutorial_magic_state_distillation) 
for an implementation of a distillation protocol using Catalyst. 

Magic state cultivation
~~~~~~~~~~~~~~~~~~~~~~~

Unlike distillation, which consumes numerous noisy states to filter out a clean state, magic state 
cultivation (MSC) starts with a single *seed* state and improves it "in-place." The entire process 
occurs within a single code patch using physical-level operations.

It is currently considered the state-of-the-art method for generating high-fidelity magic states, 
formulated by Gidney et al [^Gidney2024]. Its primary objective is to synthesize magic states with the 
specific fidelities required for large-scale quantum computations as efficiently as possible; 
this technique prioritizes engineering efficiency over theoretical elegance or asymptotic behavior.
The authors state that their MSC protocol achieves error rates ranging from $10^{-4}$
to $10^{-9}$ reducing the [spacetime](demos/tutorial_active_volume) 
costs by a factor of ten compared to previous preparation methods. 

The protocol consists of four primary stages:

1. **Injection:** Prepare an initial, noisy magic state encoded in a small code of distance 3 or slightly better.
2. **Cultivation:** Gradually improve the state through repeated Clifford checks and postselection.
   To reach higher fidelities, the code distance must be increased; otherwise, the noise floor 


3. **Escape:** Rapidly expand the code hosting the state. Once the cultivation stage is complete, the magic state 

   To preserve this high fidelity, the state needs to *escape*

   `code morphing <https://arxiv.org/abs/2112.01446>`__ or 
   [lattice surgery](demos/tutorial_lattice_surgery).
4. **Decoding:** Determine whether to accept the final state using standard error correction. Since the circuit 

   This metric acts as a confidence score for the final state, allowing the system to accept or discard the state accordingly.


An important detail is that, as one might suspect, there is a strict threshold fidelity for these preparation
protocols: the initial noisy state(s) must have a fidelity above a certain limit for the process 
to converge toward a pure state [^Bravyi2005]. If the initial states are too noisy, the protocol will 
fail to improve them.
     
## Outlook and recent developments

Current research in the field of magic states focuses on developing more 
efficient protocols for generating high-fidelity magic states and achieving robust experimental 
implementations across various qubit architectures.

A 5-to-1 distillation protocol was recently implemented as a proof-of-principle at the logical level 
on a neutral-atom quantum computer [^QuEra2025]. This achievement leverage the parallel control and 
reconfigurability offered by neutral atom platforms. However, in order to run deep computations, 
further improvements regarding both the fidelity and the speed of the distillation are required.  
Meanwhile, on the theoretical front, a pathway for optimizing MSD methods involves performing 
the protocol, or at least portions of it, at the physical level [^Ruiz2025], [^Itogawa2025], [^Hirano2024]. 
In [^Ruiz2025], for example, the authors exploit the biased-noise properties of cat qubits 
to "unfold" a 3D outer code into a 2D layout, improving both the time and qubit overheads. 

Parallel to these efforts, the first experimental verification and characterization of a cultivation 
protocol was recently achieved on a superconducting-qubit architecture [^Google2025]. 
But this is only the beginning; multiple proposals are currently being developed to further 
improve cultivation protocols. For instance, addressing the complexity
of the **Escape** stage by introducing easier-to-decode expansion methods [^Chen2025], and 
providing alternatives to the "grafting" method, used in the original MSC proposal, such as 
lattice surgery [^Hirano2025].  

## Conclusion

In this tutorial, we reviewed the concept of magic states, an essential and creative tool for achieving FTQC and UQC.
While traditional distillation provided the theoretical foundation for universality, the shift 
toward cultivation reflects a new era of practical fault-tolerance focused on resource efficiency.
As we move toward large-scale implementations, the challenge lies in optimizing the "magic state factories."

For those interested in the deeper math, there is a nice geometric perspective of magic states 
involving the stabilizer polytope on the Bloch sphere [^Heinrich2019]. In this framework, magic states 
emerge as the maximal non-stabilizer states, lying as far as possible from the
classically-simulatable region defined by the Clifford group.

## References


   Sergey Bravyi and Alexei Kitaev. "Universal quantum computation with

   <https://journals.aps.org/pra/abstract/10.1103/PhysRevA.71.022316>`__


   Austin G. Fowler, Matteo Mariantoni, John M. Martinis, and Andrew N. Cleland. 
   "Surface codes: Towards practical large-scale quantum computation."
   `Phys. Rev. A 86, 032324 (2012) <https://journals.aps.org/pra/abstract/10.1103/PhysRevA.86.032324>`__.


   Craig Gidney, Noah Shutty, and Cody Jones. "Magic state cultivation: growing T states 

   `arXiv preprint arXiv:2409.17595 (2024) <https://arxiv.org/abs/2409.17595>`__.


   Pedro Sales Rodriguez, et al. "Experimental demonstration of logical magic state distillation."
   `Nature 645, 620–625 (2025) <https://www.nature.com/articles/s41586-025-09367-3>`__.


   Diego Ruiz, Jérémie Guillaud, Christophe Vuillot, and Mazyar Mirrahimi. 
   "Unfolded distillation: very low-cost magic state preparation for biased-noise qubits."
   `arXiv preprint arXiv:2507.12511 <https://arxiv.org/abs/2507.12511>`__.


   Tomohiro Itogawa, Yugo Takada, Yutaka Hirano, and Keisuke Fujii. 
   "Efficient magic state distillation by zero-Level distillation."
   `PRX Quantum 6, 020356 (2025) <https://journals.aps.org/prxquantum/abstract/10.1103/thxx-njr6>`__.


   Yutaka Hirano, Tomohiro Itogawa, and Keisuke Fujii.
   "Leveraging Zero-Level Distillation to Generate High-Fidelity Magic States."
   `arXiv preprint arXiv:2404.09740 <https://arxiv.org/abs/2404.09740>`__.


   Emma Rosenfeld, et al.
   "Magic state cultivation on a superconducting quantum processor."
   `arXiv preprint arXiv:2512.13908 <https://arxiv.org/abs/2512.13908>`__.


   Zi-Han Chen, Ming-Cheng Chen, Chao-Yang Lu, and Jian-Wei Pan. 
   "Efficient Magic State Cultivation on ℝℙ2."
   `arXiv preprint arXiv:2503.18657 <https://arxiv.org/abs/2503.18657>`__.


   Yutaka Hirano, Riki Toshio, Tomohiro Itogawa, and Keisuke Fujii.
   "Efficient magic state cultivation with lattice surgery."
   `arXiv preprint arXiv:2510.24615 <https://arxiv.org/abs/2510.24615>`__.


   Markus Heinrich and David Gross. "Robustness of Magic and Symmetries of the Stabiliser 
   Polytope."
   `Quantum 3, 132 (2019) <https://quantum-journal.org/papers/q-2019-04-08-132>`__.
```
