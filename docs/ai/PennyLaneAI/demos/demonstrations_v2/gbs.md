<!-- 由 demo2md.py 从 gbs/demo.py 转换 -->

Quantum advantage with Gaussian Boson Sampling

```
:property="og:image": https://pennylane.ai/qml/_static/demo_thumbnails/opengraph_demo_thumbnails/gbs_expt2.png
```

On the journey to large-scale fault-tolerant quantum computers, one of the first major
milestones is to demonstrate a quantum device carrying out tasks that are beyond the reach of
any classical algorithm. The launch of Xanadu's Borealis device marked an important milestone
within the quantum computing community, wherein our very own quantum computational advantage
experiment using quantum photonics was demonstrated in our `Nature paper <https://xanadu.ai/qca-paper>`__.
Among other quantum advantage achievements are the Google Quantum team's experiment as can be seen in their paper
`Quantum supremacy using a programmable superconducting processor <https://www.nature.com/articles/s41586-019-1666-5>`__ [^Arute2019],
and the experiment from the team led by Chao-Yang Lu and Jian-Wei as can be seen in their paper
`Quantum computational advantage using photons <https://science.sciencemag.org/content/early/2020/12/02/science.abe8770?rss=1>`\_\_
[^Zhong2020].

While Google's experiment performed the task of [random circuit sampling](demos/qsim_beyond_classical)
using a superconducting processor, both Chao-Yang Lu and Jian-Wei's team and Xanadu leveraged the
quantum properties of light to tackle a task called
`Gaussian Boson Sampling <https://strawberryfields.ai/photonics/concepts/gbs.html>`\_\_ (GBS).

This tutorial will walk you through the basic elements of GBS, motivate why it is
classically challenging, and show you how to explore GBS using PennyLane and the photonic
quantum devices accessible via the
`PennyLane-Strawberry Fields plugin <https://pennylane-sf.readthedocs.io>`__. If you are
interested in possible applications of GBS, or want to access programmable GBS hardware
via the cloud, check out the
`Strawberry Fields website <https://strawberryfields.ai/>`__ for more details.

|

![](/_static/demonstration_assets/gbs/gbs_expt1.png)

```
*Illustration of the experimental setup used by Zhong et al. in Quantum computational advantage
```

## The origins of GBS

Let's first explain the name. `Boson <https://en.wikipedia.org/wiki/Boson>`\_\_ refers to bosonic
matter, which, along with fermions, makes up one of the two elementary classes of particles.
The most prevalent bosonic system in our everyday lives is light, which is made of particles
called photons. Another famous example, though much harder to find, is the Higgs boson.
The distinguishing characteristic of bosons is that they follow "Bose-Einstein statistics",
which very loosely means that the particles like to bunch together (contrast this to fermionic
matter like electrons, which must follow the Pauli Exclusion Principle and keep apart).

This property can be observed in simple interference experiments such as the
`Hong-Ou Mandel setup <https://en.wikipedia.org/wiki/Hong%E2%80%93Ou%E2%80%93Mandel_effect>`\_\_.
If two single photons are interfered on a balanced beamsplitter, they will both emerge at
the same output port—there is zero probability that they will emerge at separate outputs.
This is a simple but notable quantum property of light; if electrons were brought
together in a similar experiment, they would always appear at separate output ports.

Gaussian Boson Sampling [^hamilton2017] is, in fact, a member of a larger family of
"Boson Sampling" algorithms,
stemming back to the initial proposal of Aaronson and Arkhipov [^aaronson2013] in 2013.
Boson Sampling is quantum interferometry writ large. Aaronson and Arkhipov's original proposal
was to inject many single photons into distinct input ports of a large interferometer, then
measure which output ports they appear at. The natural interference properties of bosons
means that photons will appear at the output ports in very unique and specific ways. Boson
Sampling was not proposed with any kind of practical real-world use-case in mind. Like
the random circuit sampling, it's just a quantum system being its best self. With sufficient
size and quality, it is strongly believed to be hard for a classical computer to simulate this efficiently.

Finally, the "Gaussian" in GBS refers to the fact that we modify the original Boson Sampling
proposal slightly: instead of injecting single photons—which are hard to jointly create in the
size and quality needed to demonstrate Boson Sampling conclusively—we instead use states of
light that are experimentally less demanding (though still challenging!).
These states of light are called Gaussian states,
because they bear strong connections to the
`Gaussian (or Normal) distribution <https://en.wikipedia.org/wiki/Normal_distribution>`\_\_
from statistics. In practice, we use a particular Gaussian state called a
`squeezed state <https://en.wikipedia.org/wiki/Squeezed_states_of_light>`\_\_ for the inputs,
since these are arguably the most non-classical of Gaussian states.

## Coding a GBS algorithm

The researchers in [^Zhong2020] experimentally demonstrate a GBS device by preparing 50
squeezed states and injecting them into a 100-mode interferometer. In this demo,
in order to keep things classically simulable, we will stick to a much simpler setting
consisting of 4 squeezed states injected into a 4-mode interferometer. At a high level,
an interferometer on $N$ modes can be represented using an $N\\times N$ unitary
matrix $U.$ When decomposed into a quantum optical circuit, the interferometer will
be made up of beamsplitters and phase shifters.

```
<br>
```

Simulating this circuit using PennyLane is easy; we can simply read off the gates from left
to right, and convert it into a QNode.

We must define the unitary matrix we would like to embed in the circuit.
We will use SciPy to generate a Haar-random unitary:

\[\[ 0.23648826-0.48221431j 0.06829648+0.04447898j 0.51150074-0.09529866j
0.55205719-0.35974699j\]
\[-0.11148167+0.69780321j -0.24943828+0.08410701j 0.46705929-0.43192981j
0.16220654-0.01817602j\]
\[-0.22351926-0.25918352j 0.24364996-0.05375623j -0.09259829-0.53810588j
0.27267708+0.66941977j\]
\[ 0.11519953-0.28596729j -0.90164923-0.22099186j -0.09627758-0.13105595j
-0.0200152 +0.12766128j\]\]

We can now use this to construct the circuit, choosing a compatible
device. For the simulation, we can use the Strawberry Fields
Gaussian backend. This backend is perfectly suited for simulation of GBS,
as the initial states are Gaussian, and all gates transform Gaussian states to other
Gaussian states.

A couple of things to note in this particular example:

1. To prepare the input single mode squeezed vacuum state $|re^{i\\phi}\\rangle,$

1. Next we apply the linear interferometer to all four wires using
   :class:`~pennylane.Interferometer` and the unitary matrix `U`. This operator

   (:class:`~pennylane.Beamsplitter`). After applying the interferometer, we will denote the

1. GBS takes place physically in an infinite-dimensional Hilbert space,

   `cutoff` value we defined above; we will only be considering detection events

We can now execute the QNode, and extract the resulting probability distribution:

(10, 10, 10, 10)

|0000>: 0.17637844761413496
|1100>: 0.03473293649420282
|0101>: 0.011870900427255589
|1111>: 0.005957399165336106
|2000>: 0.02957384308320549

Now, for the right-hand side numerator, we first calculate the submatrix
$A = [(UU^T\\mathrm{tanh}(r))]\_{st}:$

In GBS, we determine the submatrix by taking the
rows and columns corresponding to the measured Fock state. For example, to calculate the submatrix
in the case of the output measurement $\\left|{1,1,0,0}\\right\\rangle,$
we have

\[[ 0.19343159-0.54582922j 0.43418269-0.09169615j]
[ 0.43418269-0.09169615j -0.27554025-0.46222197j]\]

## Comparing to simulation

Now that we have a method for calculating the hafnian, let's compare the output to that provided by
the PennyLane QNode.

**Measuring** $|0,0,0,0\\rangle$ **at the output**

This corresponds to the hafnian of an *empty* matrix, which is simply 1:

0.1763784476141347
0.17637844761413496

0.03473293649420271
0.03473293649420282

0.011870900427255558
0.011870900427255589

0.005957399165336081
0.005957399165336106

0.029573843083205383
0.02957384308320549

The PennyLane simulation results agree (with almost negligible numerical error) to the
expected result from the Gaussian boson sampling equation!

This demo provides an entry-level walkthrough to the ideas behind GBS,
providing you with the basic code needed for exploring the ideas behind
the photonic quantum advantage paper. Try changing the number of modes,
the number of injected squeezed states, or the cutoff dimension, and
see how each of these affect the classical computation time. If you're
interested in learning more about GBS, or about photonic quantum
computing in general, the
`Strawberry Fields website <https://strawberryfields.ai/>`\_\_ is a great resource.

## References

```
Arute, F., Arya, K., Babbush, R., et al. "Quantum supremacy using a programmable

`Nature 574, 505-510 (2019) <https://doi.org/10.1038/s41586-019-1666-5>`__.


Zhong, H.-S., Wang, H., Deng, Y.-H., et al. (2020). Quantum computational advantage using photons. Science, 10.1126/science.abe8770.


Craig S. Hamilton, Regina Kruse, Linda Sansoni, Sonja Barkhofen, Christine Silberhorn,

arXiv:1612.01199, doi:10.1103/PhysRevLett.119.170501.


Scott Aaronson and Alex Arkhipov. The computational complexity of linear optics. Theory of
Computing, 9(1):143–252, 2013. doi:10.4086/toc.2013.v009a004.


Bourassa, J. E., Alexander, R. N., Vasmer, et al. (2020). Blueprint for a scalable
```
