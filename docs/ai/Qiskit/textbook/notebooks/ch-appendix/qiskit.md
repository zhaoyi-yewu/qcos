<!-- 由 ipynb2md.py 从 qiskit.ipynb 转换 -->

## Basic Qiskit Syntax

### Installation

Qiskit is a package in Python for doing everything you'll ever need with quantum computing.

If you don't have it already, you need to install it. Once it is installed, you need to import it.

There are generally two steps to installing Qiskit. The first one is to install Anaconda, a python package that comes with almost all dependencies that you will ever need. Once you've done this, Qiskit can then be installed by running the command

```
pip install qiskit
```

in your terminal. For detailed installation instructions, refer to [the documentation page here](https://qiskit.org/documentation/install.html).

**Note: The rest of this section is intended for people who already know the fundamental concepts of quantum computing.** It can be used by readers who wish to skip straight to the later chapters in which those concepts are put to use. All other readers should read the [Introduction to Python and Jupyter notebooks](../ch-prerequisites/python-and-jupyter-notebooks.html), and then move on directly to the start of [Chapter 1](../ch-states/introduction.html).

### Quantum circuits

The object at the heart of Qiskit is the quantum circuit. Here's how we create one, which we will call `qc`

```python3
from qiskit import QuantumCircuit
qc = QuantumCircuit()
```

This circuit is currently completely empty, with no qubits and no outputs.

### Quantum registers

To make the circuit less trivial, we need to define a register of qubits. This is done using a `QuantumRegister` object. For example, let's define a register consisting of two qubits and call it `qr`.

```python3
from qiskit import QuantumRegister
qr = QuantumRegister(2,'a')
```

Giving it a label like `'a'` is optional.

Now we can add it to the circuit using the `add_register` method, and see that it has been added by checking the `qregs` variable of the circuit object. This guide uses [Jupyter Notebooks](https://jupyter.org/). In Jupyter Notebooks, the output of the last line of a cell is displayed below the cell:

```python3
qc.add_register( qr )

qc.qregs
```

```
[QuantumRegister(2, 'a')]
```

Now our circuit has some qubits, we can use another attribute of the circuit to see what it looks like: `draw()` .

```python3
qc.draw()
```

![输出图片](qiskit_files/output_1.svg)

Our qubits are ready to begin their journey, but are currently just sitting there in state $\\left|0\\right\\rangle$.

#### Applying Gates

To make something happen, we need to add gates. For example, let's try out `h()`.

```python3
qc.h()
```

```
TypeError: h() missing 1 required positional argument: 'qubit'
[0;31m---------------------------------------------------------------------------[0m[0;31mTypeError[0m                                 Traceback (most recent call last)[0;32m<ipython-input-5-68b196ebf214>[0m in [0;36m<module>[0;34m[0m
[0;32m----> 1[0;31m [0mqc[0m[0;34m.[0m[0mh[0m[0;34m([0m[0;34m)[0m[0;34m[0m[0;34m[0m[0m
[0m[0;31mTypeError[0m: h() missing 1 required positional argument: 'qubit'
```

Here we got an error, because we didn't tell the operation which qubit it should act on. The two qubits in our register `qr` can be individually addressed as `qr[0]` and `qr[1]`.

```python3
qc.h(qr[0])
```

```
<qiskit.circuit.instructionset.InstructionSet at 0x7f9ec86ef590>
```

Ignore the output in the above. When the last line of a cell has no `=`, Jupyter notebooks like to print out what is there. In this case, it's telling us that there is a Hadamard as defined by Qiskit. To suppress this output, we could use a `;`.

We can also add a controlled-NOT using `cx`. This requires two arguments: control qubit, and then target qubit.

```python3
qc.cx(qr[0], qr[1])
```

```
<qiskit.circuit.instructionset.InstructionSet at 0x7f84dae81410>
```

Now our circuit has more to show

```python3
qc.draw()
```

![输出图片](qiskit_files/output_2.svg)

### Aer simulator

We are now at the stage that we can actually look at an output from the circuit. Specifically, we will use the 'aer simulator' to see what is happening to the state vector of the two qubits.

To get this simulator ready to go, we use the following line.

```python3
from qiskit import Aer
sv_sim = Aer.get_backend('aer_simulator')
```

In Qiskit, we use *backend* to refer to the things on which quantum programs actually run (simulators or real quantum devices). To set up a job for a backend, we need to set up the corresponding backend object.

The simulator we want is defined in the part of qiskit known as `Aer`. By giving the name of the simulator we want to the `get_backend()` method of Aer, we get the backend object we need. In this case, the name is `'aer_simulator'`.

A list of all possible simulators in Aer can be found using

```python3
for backend in Aer.backends():
    print(backend)
```

```
aer_simulator
aer_simulator_statevector
aer_simulator_density_matrix
aer_simulator_stabilizer
aer_simulator_matrix_product_state
aer_simulator_extended_stabilizer
aer_simulator_unitary
aer_simulator_superop
qasm_simulator
statevector_simulator
unitary_simulator
pulse_simulator
```

All of these simulators are 'local', meaning that they run on the machine on which Qiskit is installed. Using them on your own machine can be done without signing up to the IBMQ user agreement.

To run this simulation, we need to assemble the circuit into a `Qobj` which contains the circuit, as well as other information about how to run the experiment (for example how many times we should run the circuit), but we will ignore these other options here.

We then use the `.run()` method of the backend we want to use (in this case a simulator) to run the experiment. This is where the quantum computations happen!

```python3
from qiskit import assemble
qc.save_statevector()
qobj = assemble(qc)
job = sv_sim.run(qobj)
```

This creates an object that handles the job, which here has been called `job`. All we need from this is to extract the result. Specifically, we want the state vector.

```python3
ket = job.result().get_statevector()
for amplitude in ket:
    print(amplitude)
```

```
(0.7071067811865476+0j)
0j
0j
(0.7071067811865475+0j)
```

This is the vector for a Bell state $\\left( \\left|00\\right\\rangle + \\left|11\\right\\rangle \\right)/\\sqrt{2}$, which is what we'd expect given the circuit.

While we have a nicely defined state vector, we can show another feature of Qiskit: it is possible to initialize a circuit with an arbitrary pure state.

```python3
new_qc = QuantumCircuit(qr)

new_qc.initialize(ket, qr)
```

```
<qiskit.circuit.instructionset.InstructionSet at 0x7f9ec86efc90>
```

### Classical registers and the Aer simulator

In the above simulation, we got out a statevector. That's not what we'd get from a real quantum computer. For that we need measurement. And to handle measurement we need to define where the results will go. This is done with a `ClassicalRegister`. Let's define a two bit classical register, in order to measure both of our two qubits.

```python3
from qiskit import ClassicalRegister
cr = ClassicalRegister(2,'creg')

qc.add_register(cr)
```

Now we can use the `measure` method of the quantum circuit. This requires two arguments: the qubit being measured, and the bit where the result is written.

Let's measure both qubits, and write their results in different bits.

```python3
qc.measure(qr[0],cr[0])
qc.measure(qr[1],cr[1])

qc.draw()
```

![输出图片](qiskit_files/output_3.svg)

Now we can run this on a local simulator whose effect is to emulate a real quantum device. For this we need to add another input to the `assemble` function, `shots`, which determines how many times we run the circuit to take statistics. If you don't provide any `shots` value, you get the default of 1024.

```python3
aer_sim = Aer.get_backend('aer_simulator')
qobj = assemble(qc, shots=8192)
job = aer_sim.run(qobj)
```

The result is essentially a histogram in the form of a Python dictionary. We can use `print` to display this for us.

```python3
hist = job.result().get_counts()
print(hist)
```

```
{'11': 4140, '00': 4052}
```

We can even get Qiskit to plot it as a histogram.

```python3
from qiskit.visualization import plot_histogram

plot_histogram(hist)
```

![输出图片](qiskit_files/output_4.svg)

For compatible backends we can also ask for and get the ordered list of results.

```python3
qobj = assemble(qc, shots=10)
job = aer_sim.run(qobj, memory=True)
samples = job.result().get_memory()
print(samples)
```

```
['00', '00', '11', '11', '11', '11', '11', '00', '00', '00']
```

Note that the bits are labelled from right to left. So `cr[0]` is the one to the furthest right, and so on. As an example of this, here's an 8 qubit circuit with a Pauli $X$ on only the qubit numbered `7`, which has its output stored to the bit numbered `7`.

```python3
qubit = QuantumRegister(8)
bit = ClassicalRegister(8)
qc_2 = QuantumCircuit(qubit,bit)

qc_2.x(qubit[7])
qc_2.measure(qubit,bit) # this is a way to do all the qc.measure(qr8[j],cr8[j]) at once

qobj = assemble(qc_2, shots=8192)
aer_sim.run(qobj).result().get_counts()
```

```
{'10000000': 8192}
```

The `1` appears at the left.

This numbering reflects the role of the bits when they represent an integer.

$$ b\_{n-1} ~ b\_{n-2} ~ \\ldots ~ b_1 ~ b_0 = \\sum_j ~ b_j ~ 2^j $$

So the string we get in our result is the binary for $2^7$ because it has a `1` for the bit numbered `7`.

### Simplified notation

Multiple quantum and classical registers can be added to a circuit. However, if we need no more than one of each, we can use a simplified notation.

For example, consider the following.

```python3
qc = QuantumCircuit(3)
```

The single argument to `QuantumCircuit` is interpreted as the number of qubits we want. So this circuit is one that has a single quantum register consisting of three qubits, and no classical register.

When adding gates, we can then refer to the three qubits simply by their index: 0, 1 or 2. For example, here's a Hadamard on qubit 1.

```python3
qc.h(1)

qc.draw()
```

![输出图片](qiskit_files/output_5.svg)

To define a circuit with both quantum and classical registers, we can supply two arguments to `QuantumCircuit`. The first will be interpreted as the number of qubits, and the second will be the number of bits. For example, here's a two qubit circuit for which we'll take a single bit of output.

```python3
qc = QuantumCircuit(2,1)
```

To see this in action, here is a simple circuit. Note that, when making a measurement, we also refer to the bits in the classical register by index.

```python3
qc.h(0)
qc.cx(0,1)
qc.measure(1,0)

qc.draw()
```

![输出图片](qiskit_files/output_6.svg)

### Creating custom gates

As we've seen, it is possible to combine different circuits to make bigger ones. We can also use a more sophisticated version of this to make custom gates. For example, here is a circuit that implements a `cx` between qubits 0 and 2, using qubit 1 to mediate the process.

```python3
sub_circuit = QuantumCircuit(3, name='toggle_cx')
sub_circuit.cx(0,1)
sub_circuit.cx(1,2)
sub_circuit.cx(0,1)
sub_circuit.cx(1,2)

sub_circuit.draw()
```

![输出图片](qiskit_files/output_7.svg)

We can now turn this into a gate

```python3
toggle_cx = sub_circuit.to_instruction()
```

and then insert it into other circuits using any set of qubits we choose

```python3
qr = QuantumRegister(4)
new_qc = QuantumCircuit(qr)

new_qc.append(toggle_cx, [qr[1],qr[2],qr[3]])

new_qc.draw()
```

![输出图片](qiskit_files/output_8.svg)

### Accessing on real quantum hardware

Backend objects can also be set up using the `IBMQ` package. The use of these requires us to [sign with an IBMQ account](https://qiskit.org/documentation/install.html#access-ibm-q-systems). Assuming the credentials are already loaded onto your computer, you sign in with

```python3
from qiskit import IBMQ
IBMQ.load_account()
```

```
ibmqfactory.load_account:WARNING:2021-06-17 15:04:59,043: Credentials are already in use. The existing account in the session will be replaced.
```

```
<AccountProvider for IBMQ(hub='ibm-q', group='open', project='main')>
```

Now let's see what additional backends we have available.

```python3
provider = IBMQ.get_provider(hub='ibm-q')
for backend in provider.backends():
    print(backend)
```

```
ibmq_qasm_simulator
ibmqx2
ibmq_16_melbourne
ibmq_armonk
ibmq_athens
ibmq_santiago
ibmq_lima
ibmq_belem
ibmq_quito
simulator_statevector
simulator_mps
simulator_extended_stabilizer
simulator_stabilizer
ibmq_manila
```

Here there is one simulator, but the rest are prototype quantum devices.

We can see what they are up to with the `status()` method.

```python3
for backend in provider.backends():
    print(backend.status().to_dict())
```

```
{'backend_name': 'ibmq_qasm_simulator', 'backend_version': '0.1.547', 'operational': True, 'pending_jobs': 1, 'status_msg': 'active'}
{'backend_name': 'ibmqx2', 'backend_version': '2.3.6', 'operational': True, 'pending_jobs': 16, 'status_msg': 'active'}
{'backend_name': 'ibmq_16_melbourne', 'backend_version': '2.3.25', 'operational': True, 'pending_jobs': 81, 'status_msg': 'active'}
{'backend_name': 'ibmq_armonk', 'backend_version': '2.4.11', 'operational': True, 'pending_jobs': 3, 'status_msg': 'active'}
{'backend_name': 'ibmq_athens', 'backend_version': '1.3.20', 'operational': True, 'pending_jobs': 104, 'status_msg': 'active'}
{'backend_name': 'ibmq_santiago', 'backend_version': '1.3.23', 'operational': True, 'pending_jobs': 96, 'status_msg': 'active'}
{'backend_name': 'ibmq_lima', 'backend_version': '1.0.12', 'operational': True, 'pending_jobs': 46, 'status_msg': 'active'}
{'backend_name': 'ibmq_belem', 'backend_version': '1.0.13', 'operational': True, 'pending_jobs': 14, 'status_msg': 'active'}
{'backend_name': 'ibmq_quito', 'backend_version': '1.1.3', 'operational': True, 'pending_jobs': 20, 'status_msg': 'active'}
{'backend_name': 'simulator_statevector', 'backend_version': '0.1.547', 'operational': True, 'pending_jobs': 1, 'status_msg': 'active'}
{'backend_name': 'simulator_mps', 'backend_version': '0.1.547', 'operational': True, 'pending_jobs': 1, 'status_msg': 'active'}
{'backend_name': 'simulator_extended_stabilizer', 'backend_version': '0.1.547', 'operational': True, 'pending_jobs': 1, 'status_msg': 'active'}
{'backend_name': 'simulator_stabilizer', 'backend_version': '0.1.547', 'operational': True, 'pending_jobs': 1, 'status_msg': 'active'}
{'backend_name': 'ibmq_manila', 'backend_version': '1.0.2', 'operational': True, 'pending_jobs': 99, 'status_msg': 'active'}
```

Let's get the backend object for the largest public device.

```python3
real_device = provider.get_backend('ibmq_16_melbourne')
```

We can use this to run a job on the device in exactly the same way as for the emulator.

We can also extract some of its properties.

```python3
properties = real_device.properties()
coupling_map = real_device.configuration().coupling_map
```

From this we can construct a noise model to mimic the noise on the device (we will discuss noise models further later in the textbook).

```python3
from qiskit.providers.fake_provider import FakeAthens
athens = FakeAthens()
```

And then run the job on the emulator, with it reproducing all these features of the real device. Here's an example with a circuit that should output `'10'` in the noiseless case.

```python3
qc = QuantumCircuit(5,5)
qc.x(0)
for q in range(4):
    qc.cx(0,q+1)
qc.measure_all()
qc.draw()
```

![输出图片](qiskit_files/output_9.svg)

```python3
from qiskit.visualization import plot_gate_map
plot_gate_map(athens)
```

![输出图片](qiskit_files/output_10.svg)

```python3
from qiskit import transpile
t_qc = transpile(qc, athens)
t_qc.draw()
```

![输出图片](qiskit_files/output_11.svg)

Now the very basics have been covered, let's learn more about what qubits and quantum circuits are all about.

```python3
qobj = assemble(t_qc)
counts = athens.run(qobj).result().get_counts()
plot_histogram(counts)
```

![输出图片](qiskit_files/output_12.svg)

```python3
import qiskit.tools.jupyter
%qiskit_version_table
```

```
<IPython.core.display.HTML object>
```
