<!-- 由 demo2md.py 从 ibm_pennylane/demo.py 转换 -->

Using PennyLane with IBM's quantum devices and Qiskit

Bigger and better quantum computers are built every year. Instead of waiting for the perfect quantum computer to be
released, we can already try out the best hardware that exists today. Experimenting on cutting-edge devices helps us
understand the technology and improve the way we develop quantum software. PennyLane is a fantastic tool for prototyping
quantum algorithms of all kinds, while IBM provides access to the newest and most powerful superconducting quantum devices
available today. Let's combine the two!

In this tutorial, we'll show you how to use PennyLane to interface with IBM's quantum computing
platform. We will learn how to:

- discover what kind of devices IBM offers;
- connect to IBM devices through PennyLane's device class;
- use IBM's Quantum Compute service to run hybrid algorithms;
- compare different devices to improve our quantum algorithms.

## Using IBM devices

IBM offers access to a variety of devices, both classical simulators and real quantum hardware.
By default, these devices are not included in PennyLane, but after installing the
`PennyLane-Qiskit plugin <https://docs.pennylane.ai/projects/qiskit/en/stable/>`\_\_ with the command `pip install pennylane-qiskit`,
they can be used just like any other device offered in PennyLane!
Currently, there are three devices available — `Aer`, `BasicSim` and `Remote` — that can be initialized
as follows:

The last device (`qiskit.remote`) can cause an error if we don't provide a valid account
token through Qiskit. The Remote device is used to access quantum hardware, so it also requires
an IBM Quantum account, which can be specified using an identifying token. You can find your
token by creating or logging into your `IBM Quantum account <https://quantum-computing.ibm.com>`__.
Be careful not to publish code that reveals your token to other people! One way to avoid this
is by saving your token in a `PennyLane configuration file <https://docs.pennylane.ai/en/stable/introduction/configuration.html>`__.
To specify which machine or computational framework these devices actually connect to, we can
use the `backend` argument.

For the Aer device, different quantum computers can be used by changing the backend to the name
of the specific simulator method. To see which backends exist, we can call the
`capabilities` function:

\['aer_simulator', 'aer_simulator_statevector', 'aer_simulator_density_matrix',
'aer_simulator_stabilizer', 'aer_simulator_matrix_product_state',
'aer_simulator_extended_stabilizer', 'aer_simulator_unitary', 'aer_simulator_superop',
'qasm_simulator', 'statevector_simulator', 'unitary_simulator', 'pulse_simulator'\]

## IBM's Quantum Compute service

IBM's Quantum Compute service is a quantum computing service provided by IBM intended to make hybrid algorithms
more efficient to execute. Hybrid algorithms are algorithms where a classical computer and
quantum computer work together. This often involves the classical algorithm iteratively
optimizing the quantum circuit, which the quantum computer repeatedly runs.

One such example is the VQE algorithm, which can be used to calculate the ground state energy of
molecules. It contains an optimization loop, which repeatedly requests the device to run a
parameterized quantum circuit. Because the optimization algorithm changes the values of the
parameters, the circuit requested is different each iteration. Also, the change is dependent on
the results of the previous circuit, which means that there needs to be constant communication
back and forth between the quantum computer and the classical computer in charge of the
optimization.

The solution that IBM's Quantum Compute service provides is placing a classical computer in close physical
proximity of the quantum computer. The user uploads a job to the classical computer, which runs
the entire hybrid algorithm together with the quantum hardware, with no intermediate user input.
This automates the iterative process, which otherwise requires time and resources for
communication between the user and the hardware provider.

Next, we specify our quantum circuit. Although there are many circuits to choose from, it is
important to know that before a circuit is executed on hardware, it undergoes a transpilation
step, which converts your circuit into a different, but equivalent, circuit. The purpose of this
step is to ensure that only operations that are native to the quantum computer are used. With
parameterized gates, however, this may cause some unexpected behavior, such as the emergence of
more parameters when the transpiler attempts to decompose a complicated gate, such as
:class:`~pennylane.AllSinglesDoubles`. These types of issues will likely be fixed in the future, but, when in doubt,
it is preferable to use simpler gates where possible. We will use a simple four-qubit circuit
with one parameter that is designed specifically for the $H_2$ molecule:

Finally, we can run our example VQE algorithm. In order to query the quantum computer iteratively
we need to initialize a `Qiskit Session <https://docs.quantum.ibm.com/guides/sessions>`\_\_, which
allows multiple jobs from a single algorithm to be ran sequentially without interruptions. We
also need to provide our VQE algorithm an optimizer. In this case, we will be using the :class:`~.pennylane.GradientDescentOptimizer`.

This may take a long time depending on how busy the hardware is. Depending on the tier of

Luckily, the rest of the workflow demonstrates how to run VQE with a simulator instead, which

![](../_static/demonstration_assets/ibm_pennylane/figure_1.png)

-1.1173489211359304 -1.1190829868933736
-1.1279998277357466 -1.1288232086760344
-1.1326490062948753 -1.1301129826377698
-1.1346624646306156 -1.1359551977827906
-1.135531456349987 -1.1361153521202156
-1.1359059478903804 -1.1365135907218555
-1.1360672311675288 -1.1378046643806679
-1.1361366722397177 -1.135703178347981
-1.1361665667682972 -1.1357895389865689
-1.1361794357654167 -1.1369628601568447
-1.1361849754890518 -1.1365783784951322
-1.1361873601539711 -1.1367306582741445
-1.1361883866679017 -1.1358320382653255
-1.1361888285450743 -1.1357663570027223
-1.1361890187570935 -1.135670418637738
-1.1361891006364095 -1.1369084485357166
-1.1361891358824536 -1.139272401360956
-1.1361891510545838 -1.137130432389924
-1.136189157585629 -1.1377776180459274
-1.1361891603970047 -1.1358917536737867
-1.1361891616071986 -1.1370070425290821
-1.1361891621281424 -1.135792429417887
-1.13618916235239 -1.1350561467266231
-1.13618916244892 -1.1366759212135573
-1.1361891624904732 -1.1351253597692734
-1.13618916250836 -1.1362073324228987
-1.13618916251606 -1.1366017151897079
-1.136189162519374 -1.1362493563165617
-1.136189162520801 -1.1378309783921152
-1.1361891625214149 -1.1350975937163135
-1.1361891625216796 -1.1372437534918245
-1.136189162521793 -1.1361363466968788
-1.1361891625218425 -1.136401712436813
-1.1361891625218634 -1.1346185510801001
-1.136189162521872 -1.1351658522378076
-1.1361891625218763 -1.1350958264741222
-1.1361891625218783 -1.135516284054897
-1.136189162521879 -1.137538330500378
-1.1361891625218792 -1.1359072863719688
-1.1361891625218794 -1.1369053955536899

![](../_static/demonstration_assets/ibm_pennylane/figure_2.png)
