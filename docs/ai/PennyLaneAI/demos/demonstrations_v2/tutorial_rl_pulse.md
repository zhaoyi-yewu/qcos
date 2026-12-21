<!-- 由 demo2md.py 从 tutorial_rl_pulse/demo.py 转换 -->

Gate calibration with reinforcement learning

Gate-based quantum circuits are the most common representation of quantum computations. These
provide an abstraction layer that enables the development of quantum algorithms without considering
the hardware in charge of the execution. However, every quantum platform offers a different set of
interactions and controls that define the natural operations that can be performed in the hardware.
These are known as the *native gates* of the device, and they constitute the fundamental
building blocks of any quantum algorithm executed in it. Therefore, it is essential that such
operations are performed as accurately as possible, which requires the careful tuning of the
hardware's controls. In this demo, we will learn how to use reinforcement learning to find the
optimal control parameters to accurately execute quantum gates. We will implement an
experimentally-friendly protocol based on the direct interaction with the hardware, following
the main ideas in [^BaumPRXQ21], which we illustrate using superconducting qubits as
an example.

![](../_static/demonstration_assets/rl_pulse/DemoOG_RLpulse.png)

## Gate calibration

Calibrating quantum gates consists in finding the best possible control parameters of the device
that yield the most accurate gate execution. For instance, the gates in superconducting quantum
devices are performed by targeting the qubits with microwave pulses of the form

\\ where $\\Omega(t)$ is a time-dependent amplitude, $\\phi(t)$ is a time-dependent phase,
and $\\omega_p$ is the pulse's frequency. Hence, the proper execution of any gate relies on the
careful selection of these parameters in combination with the pulse duration, which we collectively
refer to as a *pulse program*. However, each qubit in the device has distinct properties, such as
the frequency and the connectivity to other qubits. These differences cause the same pulse programs
to produce different operations for every qubit. Consequently, every gate must be carefully
calibrated for each individual qubit in the hardware. For further details about superconducting
quantum computers and their control see [this demo](demos/oqc_pulse).

A common strategy to calibrate quantum gates involves the detailed modelling of the quantum
computer, enabling the gate optimization through analytical and numerical techniques. Nevertheless,
developing such accurate models requires an exhaustive characterization of the hardware, and it
can be challenging to account for all the relevant interactions in practice.

An alternative promising approach is through the direct interaction with the device, refraining
from deriving any explicit model of the system. Here, we frame qubit calibration as a reinforcement
learning problem, drawing inspiration from the experimentally-friendly method proposed in reference
[^BaumPRXQ21]. In this setting, a reinforcement learning agent learns to calibrate the gates by
tuning the control parameters and directly observing the response of the qubits. Through this
process, the agent implicitly learns an effective model of the device, as it faces all the
experimental nuances associated with the process of executing the gates, such as the effect of the
most relevant noise sources. This makes the resulting agent an excellent calibrator that is robust
to these phenomena.

The procedure that we present below is entirely agnostic to the quantum hardware.
Among all the possibilities, we will illustrate it using coupled-transmon superconducting quantum
computers simulated with PennyLane. This will allow us to focus on the method itself, skipping some
of the nuances associated with the execution on real devices, while ensuring that the resulting
code can be easily adapted to run in a quantum computer using the PennyLane plugins, as shown in
[this demo](demos/oqc_pulse).

## Reinforcement learning basics

In the typical reinforcement learning setting, we find two main entities: an *agent* and an
*environment*. The environment contains the relevant information about the problem and defines the
“rules of the game”. The main goal of the agent is to find the optimal strategy to perform a given
task through the interaction with the environment.

In order to complete the desired task, the agent can observe the environment and perform *actions*,
which can affect the environment and change its *state*. This way, the interaction between them is
cyclic, as depicted in the figure below. Let's take chess as an example. In this case, the agent is
a player and the environment comprises the pieces on the board, the rules, and the opponent. At a
given point in time, the agent observes the environment's state, which can be the current location
of all the pieces on the board. With this information, it can choose to perform a certain action,
such as moving a pawn forward among all its possible moves. Doing so affects the environment, which
provides the agent with the new state it is found in and a *reward*. The new state is the resulting
board configuration after the agent's move and the opponent's response. The reward is a measure of
how well the agent is performing the task given the last interaction. We will see more about the
reward in the following section.

![](../_static/demonstration_assets/rl_pulse/sketch_rl.png)

The agent chooses its actions according to a *policy*, and **the ultimate goal is to learn the
optimal policy that maximizes the obtained rewards**. In general, the policy can take any form, and
its nature is usually related to the reinforcement learning algorithm that we implement to learn it.
We will see how to learn the optimal policy later. For now, let's see how all these concepts apply
to our task.

## Framing qubit calibration as a reinforcement learning problem

Our main objective is to accurately execute a desired quantum gate in our computer's qubits. To do
so, we need a way to find the correct pulse program for each qubit. In reinforcement learning terms,
our agent needs to learn the optimal policy to obtain the pulse program for every qubit.

In this case, the environment is the quantum computer itself, and the states encode information
about the qubit's evolution during the pulse execution. The agent's actions correspond to
adjusting the different “control knobs” we can turn to modulate the microwave pulse. This setting
allows the agent to react to the qubit's peculiarities and adapt the pulse parameters accordingly
to execute the target gate.

The hardest part of this approach is extracting information about the qubit's evolution under
the pulse, since observing it destroys the quantum state. Here, we follow a similar approach to the
one introduced in [^BaumPRXQ21]. The main idea is to split the pulse program into segments of
constant properties, commonly known as a piece-wise constant (PWC) pulse, and evaluate the
intermediate states between segments:

1. We fix the total duration and the number of segments of the PWC pulse.
1. We reset the qubit.
1. We perform quantum tomography to determine the qubit's state.
1. With this information, the agent fixes the parameters for the next pulse segment.
1. We reset the qubit and execute the pulse up to the last segment with fixed parameters.
1. We repeat steps 3-5 until we reach the end of the pulse and evaluate the average gate fidelity.

The images below show a schematic representation of the main points in the protocol.
In the first image on the left, the first two pulse segments (blue) are executed as a shorter pulse
than the final result. This is repeated several times to perform quantum state tomography of the
state, whose result is used to determine the parameters of the next pulse segment (yellow).
Afterwards, the system is reset, and the first three segments are executed, which leads to the
second figure on the right. There, the steps are repeated in the same order, evolving the qubit
with the first three segments several times to characterize their effect and determine the
parameters of the fourth pulse segment, reaching the end of the pulse. Given that all the pulse
segments are now fixed, we proceed with the evaluation of the pulse with respect to the target gate
that we wish to execute.

![](../_static/demonstration_assets/rl_pulse/sketch_protocol.png)

With this protocol, the agent iteratively builds a PWC pulse that is tailored to the specifics of
the qubit. Even though this protocol involves multiple (partial) executions of the pulse to perform
the intermediate tomography steps, the overall cost remains low provided that it is only for the
qubit(s) involved in the gate, typically one or two.

## Building a $R_X(\\pi/2)$ calibrator

Let's take all these concepts and apply them to train a reinforcement learning agent to calibrate
the single-qubit $R_X(\\pi/2)$ gate (a.k.a. $\\sqrt{X}$), which is a common native gate
in superconducting quantum computers. To do so, we need to define:

- The environment (hardware, actions, and rewards)
- The agent (the policy and how to act)
- The learning algorithm

Then, we'll put all the pieces together and train our agent. Let's introduce these concepts one by
one and implement them from scratch with PennyLane and JAX.

The environment

``````````

As we mentioned earlier, the environment contains all the information about the problem. In an
experimental setting, the actual quantum computer and how we interact with it would constitute
the environment. In this demo, we will simulate it with PennyLane.

We start by defining the quantum hardware. As we mentioned above, we will simulate a 
superconducting quantum computer. The PennyLane :mod:`~pennylane.pulse` module provides the tools
to simulate quantum systems through time, allowing us to control quantum computers at the lowest
pulse level. To perform the simulation, we will define an effective time-dependent Hamiltonian
for the hardware. We often distinguish between two main components: a constant drift term that
describes the interaction between the qubits in our system
(see :func:`~pennylane.pulse.transmon_interaction`), and a time-dependent drive term that
accounts for the pulse (see :func:`~pennylane.pulse.transmon_drive`). The time-dependent
Hamiltonian for a driven qubit is:


where $\omega_q,\omega_p$ are the frequencies of the qubit and the pulse, respectively, and
$\sigma^y,\sigma^z$ denote the second and third Pauli matrices.

In order to keep the implementation as simple as possible, we will work with a single-qubit
device. At the end of the demo, we provide insights on how to extend the implementation to
multi-qubit devices and gates.

Now that we have the effective model of our system, we need to simulate its time evolution, which
can be easily done with :func:`~pennylane.evolve`. Since we are simulating the whole process, we
can speed up the process by simplifying the qubit reset, evolution and tomography steps, which
are mostly intended for the execution on actual hardware. Here, we can simply pause the
time-evolution simulation, look at the qubit's state, and then continue after the agent chooses
the parameters of the subsequent segment. Hence, the environment's state will be exactly the
qubit's state.

We will do it with a :class:`~pennylane.QNode` that can evolve several states in parallel
following different pulse programs to speed up the process.

Now that we have a model of the quantum computer and we have defined the environment's states, we
can proceed to define the actions. As we mentioned before, the actions will adjust the knobs we
can turn to generate the microwave pulse. We have four parameters to play with in our pulse
program: amplitude $\Omega(t)$, phase $\phi(t)$, frequency $\omega_p,$ and
duration. Out of those, we fix the duration beforehand (point 1 in the protocol), and we will
always work with resonant pulses with the qubit, thus fixing the frequency
$\omega_p=\omega_q.$

Hence, we will let the agent change the amplitude and the phase for every segment in our pulse
program. To keep the pipeline as simple as possible, we will discretize their values within an
experimentally-feasible range, and associate every action to a combination of amplitude and phase
values.

Finally, we need to define the reward function. In the typical reinforcement learning setting, there
are rewards after every action is performed, as in the schematic depiction above. However, in some
cases, those rewards are zero until the task is finished. For example, if we are training an agent
to play chess, we cannot evaluate every single move on its own, and we need to wait until the game
is resolved in order to provide the agent with a meaningful reward.

Our case is similar to the chess example. The intermediate states visited along the time evolution
do not necessarily provide a clear indication of how well the target gate is being executed. It
is only once we have gone through all the pulse segments that we can see the final outcome and
evaluate it as a whole, just like a chess strategy is evaluated based on the match's result. The
reward will be the average gate fidelity of our pulse program with respect to the target gate.

In order to evaluate it, we sample several random initial states and apply the pulse program a few
consecutive times. Then, we compute the average fidelity between the resulting intermediate and
final states from our pulse, and the expected states from the target gate. Finally, we take the
weighted average of all the fidelities, giving more relevance to the initial gate applications. This
process of repeatedly applying the pulse programs accumulates the errors, making our reward function
more sensitive to them. This allows the agent to better refine the pulse programs.

The number of initial states and gate repetitions are hyperparameters that will add up really
quickly with others such as the pulse duration, the segment duration, and so on. In order to keep
the code as clean as possible, we will put all of them in a ``config`` container (a jit-friendly
named tuple) and the code below will assume this container is being passed.

The agent
`````````

The agent is a rather simple entity: it observes a state from the environment and selects an action
among the ones we have defined above. The action selection is performed according to a policy, which
is typically denoted by $\pi.$ In this case, we will use a stochastic policy
$\pi_{\mathbf{\theta}}(a_i|s_t)$ that provides the probability of choosing the action
$a_i$ given an observed state $s_t$ at a given time $t,$ according to some
parameters $\mathbf{\theta}.$ Learning the optimal policy $\pi^*$ will consist on
learning the parameters $\mathbf{\theta}^*$ that best approximate it
$\pi_{\mathbf{\theta}^*}\approx\pi^*.$

We parametrize the policy with a small feed-forward neural network that takes the state $s_t$
as input, and provides the probability to select every action $a_i$ at the end. Therefore, the
input and output layers have ``state_size=2`` and ``n_actions=88`` neurons, respectively. We include
a hidden layer in between with a hyperbolic tangent activation function. Let's implement this with
`Flax <https://flax.readthedocs.io/en/latest/>`__.

To act in the environment, we simply need to pass the state through the network and sample an action
according to the discrete probability distribution provided by the output layer. However, we will
see how to implement it below to act and compute the policy gradient at once.

Now that we have a way to sample the episodes, we need to process the collected experience to
compute the gradient of the expected return
$\nabla_{\mathbf{\theta}} \mathbb{E}\left[G\right].$ First, however, we will define two
utility functions: one to add a list of pytrees together (helps with the temporal sum), and one to
add extra dimensions to arrays to enable broadcasting. These solve a couple of technicalities that
will make the following code much more readable.

In order to compute the gradient, we need to compute the sum within the expectation value for every
episode. However, we will give this expression a twist and bring our reinforcement learning skills a
step further. We will subtract a baseline $b$ to the return such that


Intuitively, the magnitude of the reward is arbitrary and depends on our function of choice. Hence,
it provides the same information if we shift it. For example, our reward based on the average gate
fidelity is bound between zero and one, but everything would conceptually be the same if we added
one. In a sense, we could consider the original expression to have a baseline of zero, and this new
one to be a generalization. Any baseline is valid provided that it does not depend on the action
$a_t$ because this ensures it has a null expectation value, leaving the gradient unaffected.

While these baselines leave the expectation value of the gradient unchanged, they do have an impact
in its variance. Here, we will implement the optimal state-independent baseline that minimizes the
variance of the gradient. The optimal baseline for the $k$-th component of the gradient is:


where $\partial_{\theta_k}\log\pi_{\mathbf{\theta}}(a|s)$ is the $k$-th component of the
score function. Thus, this baseline has the same shape as the gradient. You can find a proof in
Chapter 6.3.1 in [^Dawid22]. Reducing the variance of our
estimates significantly speeds up the training process by providing better gradient updates with
fewer samples.

Finally, we can choose any optimizer that we like to perform the policy parameter updates with the
gradient information. We will use the Adam optimizer [^kingma14] provided by
`Optax <https://optax.readthedocs.io/en/latest/api.html#optax.adam>`__.

And we will define our parameter update function to perform the gradient ascent step. These
optimizers default to gradient descent, which is the most common in machine learning problems.
Hence, we'll have to subtract the parameter update they provide to go in the opposite direction.

## The training

We have all the building blocks that we need to train an $R_X(\pi/2)$ calibrator for our
superconducting quantum computer. We just need to ensemble the pieces together and choose the right
parameters for the task.

Let's define the config object that will contain all the hyperparameters of the training process.

Finally, the training loop:

1. Sample episodes
2. Compute the gradient
3. Update the policy parameters

The algorithm has converged to a policy with a very high average reward!! Let's see what this agent
is capable of.

We can evaluate the resulting average gate fidelity over several random initial states. Remember
that the reward is a combination of the gate fidelity over several gate repetitions, which is a
lower bound to the actual gate fidelity.

Let's extract the pulse program for our qubit, the rotation axis of the resulting gate, and the
average gate fidelity.

We can plot the amplitude and phase over time to get a better idea of what's going on. Furthermore,
we can visualize the rotation axis in the Bloch sphere to see its alignment with the $X$ axis.
Despite the training reward being 0.982, the actual average gate fidelity is 0.993, showing how
it accumulates the errors to make the agent more sensitive and reach better results.

## Beyond single-qubit quantum computers and gates

All the concepts that we have learned throughout the demo are directly applicable to quantum
computers with more qubits, two-qubit gates, and even other platforms beyond superconducting
circuits. Perhaps the most straightforward extension of the code presented here would be calibrating
an entangling gate, such as a CNOT. We will provide an overview of how to adapt this demo to do
it, although they take significantly longer to train (mainly because the pulses need to be much
longer).

The first thing we need to build an entangling gate is a second qubit in our device with a different
frequency coupled to the first one.


Quantum computer

The CNOT gate is typically constituted by a series of single-qubit pulses and cross-resonant (CR)
pulses. Every single-qubit pulse is resonant with the qubit it targets, i.e., it has the same
frequency, whereas CR pulses are shone on the control qubit at the target's frequency. This way, the
target is indirectly driven through the coupling with the control qubit, which entangles them.

We will make the CR pulse take the first qubit as control and the second as target. We will
implement what's known as an echoed CR pulse, which consists of flipping the state of the control
qubit (applying an $X$ gate) in the middle of the CR pulse. The second half of the pulse is
the negative of the previous one. This “echoes out” the rapid interactions between the qubits, while
preserving the entangling slower interaction that we are interested in, as introduced in [^SheldonPRA16].

Our full pulse ansatz will consist of sandwiching the echoed CR gate between single qubit pulses.
Therefore, we will have a total of six PWC pulses: two single qubit ones, two CR, and two single
qubit.


Microwave pulse

Notice that the CR pulses are an order of magnitude longer than the single-qubit ones. This is
because the drive on the target qubit is dampened by the coupling constant, thus requiring much
longer times to observe a comparable effect compared to driving it directly.

We now have to put everything together in the :class:`~pennylane.QNode` that will be in charge of
the evolution. We need to account for the control qubit flip between CR pulses and revert it at
the end, as well as to fix the second CR pulse to be the negative of the previous one. Notice
that both CR pulses will share their parameters.

The state of the environment is now a 2-qubit state for which on the quantum computer we need to
perform $\mathcal{O}(4^2)$ measurements for tomography.
We would need to decide how many segments we wish to split each pulse into, and define the
appropriate ``time_window`` within ``play_episodes``. This can be achieved by modifying the 
``config.segment_duration`` to be an array that contains the time spans of every segment, such
that ``time_window = config.segment_duration[s]``, or similar. Given that the negative CR pulse
uses the same parameters as the positive CR one, we can skip it as an entire segment merged with
the last from the positive one that does not involve any intermediate tomography steps.

Finally, when dealing with quantum computers with several qubits, we can opt for two strategies:
train specialized calibrators for every qubit (or qubit pair), or train a single general
calibrator for all the qubits. In these cases, we need to define a separate drive Hamiltonian for
each individual qubit.
Training individual specialized agents can be done in parallel following the same principles
introduced in this demo, which will make them robust to the various sources of noise.
Training a general agent is a bit more involved to adapt. Mainly, every episode
controls the evolution of a randomly selected qubit with its own ``H_drive``. This involves
modifying ``play_episodes`` to sample the selected qubits, and carry their evolution under their
respective Hamiltonians. Notice that ``evolve_states`` should be parallelized over the
Hamiltonian too.
``````````
