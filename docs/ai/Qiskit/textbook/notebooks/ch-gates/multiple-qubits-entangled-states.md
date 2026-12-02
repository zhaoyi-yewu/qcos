<!-- 由 ipynb2md.py 从 multiple-qubits-entangled-states.ipynb 转换 -->

# Multiple Qubits and Entangled States

Single qubits are interesting, but individually they offer no computational advantage. We will now look at how we represent multiple qubits, and how these qubits can interact with each other. We have seen how we can represent the state of a qubit using a 2D-vector, now we will see how we can represent the state of multiple qubits.

## Contents

1. [Representing Multi-Qubit States](#represent)\
   1.1 [Exercises](#ex1)
1. [Single Qubit Gates on Multi-Qubit Statevectors](#single-qubit-gates)\
   2.1 [Exercises](#ex2)
1. [Multi-Qubit Gates](#multi-qubit-gates)\
   3.1 [The CNOT-gate](#cnot)\
   3.2 [Entangled States](#entangled)\
   3.3 [Visualizing Entangled States](#visual)\
   3.4 [Exercises](#ex3)

## 1. Representing Multi-Qubit States <a id="represent"></a>

We saw that a single bit has two possible states, and a qubit state has two complex amplitudes. Similarly, two bits have four possible states:

`00` `01` `10` `11`

And to describe the state of two qubits requires four complex amplitudes. We store these amplitudes in a 4D-vector like so:

$$ |a\\rangle = a\_{00}|00\\rangle + a\_{01}|01\\rangle + a\_{10}|10\\rangle + a\_{11}|11\\rangle = \\begin{bmatrix} a\_{00} \\ a\_{01} \\ a\_{10} \\ a\_{11} \\end{bmatrix} $$

The rules of measurement still work in the same way:

$$ p(|00\\rangle) = |\\langle 00 | a \\rangle |^2 = |a\_{00}|^2$$

And the same implications hold, such as the normalisation condition:

$$ |a\_{00}|^2 + |a\_{01}|^2 + |a\_{10}|^2 + |a\_{11}|^2 = 1$$

If we have two separated qubits, we can describe their collective state using the kronecker product:

$$ |a\\rangle = \\begin{bmatrix} a_0 \\ a_1 \\end{bmatrix}, \\quad |b\\rangle = \\begin{bmatrix} b_0 \\ b_1 \\end{bmatrix} $$

$$
|ba\\rangle = |b\\rangle \\otimes |a\\rangle = \\begin{bmatrix} b_0 \\times \\begin{bmatrix} a_0 \\ a_1 \\end{bmatrix} \\ b_1 \\times \\begin{bmatrix} a_0 \\ a_1 \\end{bmatrix} \\end{bmatrix} = \\begin{bmatrix} b_0 a_0 \\ b_0 a_1 \\ b_1 a_0 \\ b_1 a_1 \\end{bmatrix}
$$

And following the same rules, we can use the kronecker product to describe the collective state of any number of qubits. Here is an example with three qubits:

$$
|cba\\rangle = \\begin{bmatrix} c_0 b_0 a_0 \\ c_0 b_0 a_1 \\ c_0 b_1 a_0 \\ c_0 b_1 a_1 \\
c_1 b_0 a_0 \\ c_1 b_0 a_1 \\ c_1 b_1 a_0 \\ c_1 b_1 a_1 \\
\\end{bmatrix}
$$

If we have $n$ qubits, we will need to keep track of $2^n$ complex amplitudes. As we can see, these vectors grow exponentially with the number of qubits. This is the reason quantum computers with large numbers of qubits are so difficult to simulate. A modern laptop can easily simulate a general quantum state of around 20 qubits, but simulating 100 qubits is too difficult for the largest supercomputers.

Let's look at an example circuit:

```python3
from qiskit import QuantumCircuit, Aer, assemble
import numpy as np
from qiskit.visualization import plot_histogram, plot_bloch_multivector
```

```python3
qc = QuantumCircuit(3)
# Apply H-gate to each qubit:
for qubit in range(3):
    qc.h(qubit)
# See the circuit:
qc.draw()
```

![输出图片](multiple-qubits-entangled-states_files/output_1.svg)

Each qubit is in the state $|+\\rangle$, so we should see the vector:

$$
|{+++}\\rangle = \\frac{1}{\\sqrt{8}}\\begin{bmatrix} 1 \\ 1 \\ 1 \\ 1 \\
1 \\ 1 \\ 1 \\ 1 \\
\\end{bmatrix}
$$

```python3
# Let's see the result
svsim = Aer.get_backend('aer_simulator')
qc.save_statevector()
qobj = assemble(qc)
final_state = svsim.run(qobj).result().get_statevector()

# In Jupyter Notebooks we can display this nicely using Latex.
# If not using Jupyter Notebooks you may need to remove the 
# array_to_latex function and use print(final_state) instead.
from qiskit.visualization import array_to_latex
array_to_latex(final_state, prefix="\\text{Statevector} = ")
```

```
<IPython.core.display.Latex object>
```

And we have our expected result.

### 1.2 Quick Exercises: <a id="ex1"></a>

1. Write down the kronecker product of the qubits:\
   a) $|0\\rangle|1\\rangle$\
   b) $|0\\rangle|+\\rangle$\
   c) $|+\\rangle|1\\rangle$\
   d) $|-\\rangle|+\\rangle$
1. Write the state:
   $|\\psi\\rangle = \\tfrac{1}{\\sqrt{2}}|00\\rangle + \\tfrac{i}{\\sqrt{2}}|01\\rangle $
   as two separate qubits.

## 2. Single Qubit Gates on Multi-Qubit Statevectors <a id="single-qubit-gates"></a>

We have seen that an X-gate is represented by the matrix:

$$
X = \\begin{bmatrix} 0 & 1 \\ 1 & 0 \\end{bmatrix}
$$

And that it acts on the state $|0\\rangle$ as so:

$$
X|0\\rangle = \\begin{bmatrix} 0 & 1 \\ 1 & 0 \\end{bmatrix}\\begin{bmatrix} 1 \\ 0 \\end{bmatrix} = \\begin{bmatrix} 0 \\ 1\\end{bmatrix}
$$

but it may not be clear how an X-gate would act on a qubit in a multi-qubit vector. Fortunately, the rule is quite simple; just as we used the kronecker product to calculate multi-qubit statevectors, we use the tensor product to calculate matrices that act on these statevectors. For example, in the circuit below:

```python3
qc = QuantumCircuit(2)
qc.h(0)
qc.x(1)
qc.draw()
```

![输出图片](multiple-qubits-entangled-states_files/output_2.svg)

we can represent the simultaneous operations (H & X) using their kronecker product:

$$
X|q_1\\rangle \\otimes H|q_0\\rangle = (X\\otimes H)|q_1 q_0\\rangle
$$

The operation looks like this:

$$
X\\otimes H = \\begin{bmatrix} 0 & 1 \\ 1 & 0 \\end{bmatrix} \\otimes \\tfrac{1}{\\sqrt{2}}\\begin{bmatrix} 1 & 1 \\ 1 & -1 \\end{bmatrix}
$$

$$
= \\frac{1}{\\sqrt{2}}
\\begin{bmatrix} 0 \\times \\begin{bmatrix} 1 & 1 \\ 1 & -1 \\end{bmatrix}
& 1 \\times \\begin{bmatrix} 1 & 1 \\ 1 & -1 \\end{bmatrix}
\\
1 \\times \\begin{bmatrix} 1 & 1 \\ 1 & -1 \\end{bmatrix}
& 0 \\times \\begin{bmatrix} 1 & 1 \\ 1 & -1 \\end{bmatrix}
\\end{bmatrix}
$$

$$
= \\frac{1}{\\sqrt{2}}
\\begin{bmatrix} 0 & 0 & 1 & 1 \\
0 & 0 & 1 & -1 \\
1 & 1 & 0 & 0 \\
1 & -1 & 0 & 0 \\
\\end{bmatrix}
$$

Which we can then apply to our 4D statevector $|q_1 q_0\\rangle$. This can become quite messy, you will often see the clearer notation:

$$
X\\otimes H =
\\begin{bmatrix} 0 & H \\
H & 0\\
\\end{bmatrix}
$$

Instead of calculating this by hand, we can use Qiskit’s `aer_simulator` to calculate this for us. The Aer simulator multiplies all the gates in our circuit together to compile a single unitary matrix that performs the whole quantum circuit:

```python3
usim = Aer.get_backend('aer_simulator')
qc.save_unitary()
qobj = assemble(qc)
unitary = usim.run(qobj).result().get_unitary()
```

and view the results:

```python3
# In Jupyter Notebooks we can display this nicely using Latex.
# If not using Jupyter Notebooks you may need to remove the 
# array_to_latex function and use print(unitary) instead.
from qiskit.visualization import array_to_latex
array_to_latex(unitary, prefix="\\text{Circuit = }\n")
```

```
<IPython.core.display.Latex object>
```

If we want to apply a gate to only one qubit at a time (such as in the circuit below), we describe this using kronecker product with the identity matrix, e.g.:

$$ X \\otimes I $$

```python3
qc = QuantumCircuit(2)
qc.x(1)
qc.draw()
```

![输出图片](multiple-qubits-entangled-states_files/output_3.svg)

```python3
# Simulate the unitary
usim = Aer.get_backend('aer_simulator')
qc.save_unitary()
qobj = assemble(qc)
unitary = usim.run(qobj).result().get_unitary()
# Display the results:
array_to_latex(unitary, prefix="\\text{Circuit = } ")
```

```
<IPython.core.display.Latex object>
```

We can see Qiskit has performed the kronecker product:
$$
X \\otimes I =
\\begin{bmatrix} 0 & I \\
I & 0\\
\\end{bmatrix} =
\\begin{bmatrix} 0 & 0 & 1 & 0 \\
0 & 0 & 0 & 1 \\
1 & 0 & 0 & 0 \\
0 & 1 & 0 & 0 \\
\\end{bmatrix}
$$

### 2.1 Quick Exercises: <a id="ex2"></a>

1. Calculate the single qubit unitary ($U$) created by the sequence of gates: $U = XZH$. Use Qiskit's Aer simulator to check your results.
1. Try changing the gates in the circuit above. Calculate their kronecker product, and then check your answer using the Aer simulator.

**Note:** Different books, softwares and websites order their qubits differently. This means the kronecker product of the same circuit can look very different. Try to bear this in mind when consulting other sources.

## 3. Multi-Qubit Gates <a id="multi-qubit-gates"></a>

Now we know how to represent the state of multiple qubits, we are now ready to learn how qubits interact with each other. An important two-qubit gate is the CNOT-gate.

### 3.1 The CNOT-Gate <a id="cnot"></a>

You have come across this gate before in _[The Atoms of Computation](../ch-states/the-atoms-of-computation)._ This gate is a conditional gate that performs an X-gate on the second qubit (target), if the state of the first qubit (control) is $|1\\rangle$. The gate is drawn on a circuit like this, with `q0` as the control and `q1` as the target:

```python3
qc = QuantumCircuit(2)
# Apply CNOT
qc.cx(0,1)
# See the circuit:
qc.draw()
```

![输出图片](multiple-qubits-entangled-states_files/output_4.svg)

When our qubits are not in superposition of $|0\\rangle$ or $|1\\rangle$ (behaving as classical bits), this gate is very simple and intuitive to understand. We can use the classical truth table:

| Input (t,c) | Output (t,c) |
|:-----------:|:------------:|
| 00 | 00 |
| 01 | 11 |
| 10 | 10 |
| 11 | 01 |

And acting on our 4D-statevector, it has one of the two matrices:

$$
\\text{CNOT} = \\begin{bmatrix} 1 & 0 & 0 & 0 \\
0 & 0 & 0 & 1 \\
0 & 0 & 1 & 0 \\
0 & 1 & 0 & 0 \\
\\end{bmatrix}, \\quad
\\text{CNOT} = \\begin{bmatrix} 1 & 0 & 0 & 0 \\
0 & 1 & 0 & 0 \\
0 & 0 & 0 & 1 \\
0 & 0 & 1 & 0 \\
\\end{bmatrix}
$$

depending on which qubit is the control and which is the target. Different books, simulators and papers order their qubits differently. In our case, the left matrix corresponds to the CNOT in the circuit above. This matrix swaps the amplitudes of $|01\\rangle$ and $|11\\rangle$ in our statevector:

$$
|a\\rangle = \\begin{bmatrix} a\_{00} \\ a\_{01} \\ a\_{10} \\ a\_{11} \\end{bmatrix}, \\quad \\text{CNOT}|a\\rangle = \\begin{bmatrix} a\_{00} \\ a\_{11} \\ a\_{10} \\ a\_{01} \\end{bmatrix} \\begin{matrix} \\ \\leftarrow \\ \\ \\leftarrow \\end{matrix}
$$

We have seen how this acts on classical states, but let’s now see how it acts on a qubit in superposition. We will put one qubit in the state $|+\\rangle$:

```python3
qc = QuantumCircuit(2)
# Apply H-gate to the first:
qc.h(0)
qc.draw()
```

![输出图片](multiple-qubits-entangled-states_files/output_5.svg)

```python3
# Let's see the result:
svsim = Aer.get_backend('aer_simulator')
qc.save_statevector()
qobj = assemble(qc)
final_state = svsim.run(qobj).result().get_statevector()
# Print the statevector neatly:
array_to_latex(final_state, prefix="\\text{Statevector = }")
```

```
<IPython.core.display.Latex object>
```

As expected, this produces the state $|0\\rangle \\otimes |{+}\\rangle = |0{+}\\rangle$:

$$
|0{+}\\rangle = \\tfrac{1}{\\sqrt{2}}(|00\\rangle + |01\\rangle)
$$

And let’s see what happens when we apply the CNOT gate:

```python3
qc = QuantumCircuit(2)
# Apply H-gate to the first:
qc.h(0)
# Apply a CNOT:
qc.cx(0,1)
qc.draw()
```

![输出图片](multiple-qubits-entangled-states_files/output_6.svg)

```python3
# Let's get the result:
qc.save_statevector()
qobj = assemble(qc)
result = svsim.run(qobj).result()
# Print the statevector neatly:
final_state = result.get_statevector()
array_to_latex(final_state, prefix="\\text{Statevector = }")
```

```
<IPython.core.display.Latex object>
```

We see we have the state:

$$
\\text{CNOT}|0{+}\\rangle = \\tfrac{1}{\\sqrt{2}}(|00\\rangle + |11\\rangle)
$$

This state is very interesting to us, because it is _entangled._ This leads us neatly on to the next section.

### 3.2 Entangled States <a id="entangled"></a>

We saw in the previous section we could create the state:

$$
\\tfrac{1}{\\sqrt{2}}(|00\\rangle + |11\\rangle)
$$

This is known as a _Bell_ state. We can see that this state has 50% probability of being measured in the state $|00\\rangle$, and 50% chance of being measured in the state $|11\\rangle$. Most interestingly, it has a **0%** chance of being measured in the states $|01\\rangle$ or $|10\\rangle$. We can see this in Qiskit:

```python3
plot_histogram(result.get_counts())
```

![输出图片](multiple-qubits-entangled-states_files/output_7.svg)

This combined state cannot be written as two separate qubit states, which has interesting implications. Although our qubits are in superposition, measuring one will tell us the state of the other and collapse its superposition. For example, if we measured the top qubit and got the state $|1\\rangle$, the collective state of our qubits changes like so:

$$
\\tfrac{1}{\\sqrt{2}}(|00\\rangle + |11\\rangle) \\quad \\xrightarrow[]{\\text{measure}} \\quad |11\\rangle
$$

Even if we separated these qubits light-years away, measuring one qubit collapses the superposition and appears to have an immediate effect on the other. This is the [‘spooky action at a distance’](https://en.wikipedia.org/wiki/Quantum_nonlocality) that upset so many physicists in the early 20th century.

It’s important to note that the measurement result is random, and the measurement statistics of one qubit are **not** affected by any operation on the other qubit. Because of this, there is **no way** to use shared quantum states to communicate. This is known as the no-communication theorem.[1]

### 3.3 Visualizing Entangled States<a id="visual"></a>

We have seen that this state cannot be written as two separate qubit states, this also means we lose information when we try to plot our state on separate Bloch spheres:

```python3
plot_bloch_multivector(final_state)
```

![输出图片](multiple-qubits-entangled-states_files/output_8.svg)

Given how we defined the Bloch sphere in the earlier chapters, it may not be clear how Qiskit even calculates the Bloch vectors with entangled qubits like this. In the single-qubit case, the position of the Bloch vector along an axis nicely corresponds to the expectation value of measuring in that basis. If we take this as _the_ rule of plotting Bloch vectors, we arrive at this conclusion above. This shows us there is _no_ single-qubit measurement basis for which a specific measurement is guaranteed. This contrasts with our single qubit states, in which we could always pick a single-qubit basis. Looking at the individual qubits in this way, we miss the important effect of correlation between the qubits. We cannot distinguish between different entangled states. For example, the two states:

$$\\tfrac{1}{\\sqrt{2}}(|01\\rangle + |10\\rangle) \\quad \\text{and} \\quad \\tfrac{1}{\\sqrt{2}}(|00\\rangle + |11\\rangle)$$

will both look the same on these separate Bloch spheres, despite being very different states with different measurement outcomes.

How else could we visualize this statevector? This statevector is simply a collection of four amplitudes (complex numbers), and there are endless ways we can map this to an image. One such visualization is the _Q-sphere,_ here each amplitude is represented by a blob on the surface of a sphere. The size of the blob is proportional to the magnitude of the amplitude, and the colour is proportional to the phase of the amplitude. The amplitudes for $|00\\rangle$ and $|11\\rangle$ are equal, and all other amplitudes are 0:

```python3
from qiskit.visualization import plot_state_qsphere
plot_state_qsphere(final_state)
```

![输出图片](multiple-qubits-entangled-states_files/output_9.svg)

Here we can clearly see the correlation between the qubits. The Q-sphere's shape has no significance, it is simply a nice way of arranging our blobs; the number of `0`s in the state is proportional to the states position on the Z-axis, so here we can see the amplitude of $|00\\rangle$ is at the top pole of the sphere, and the amplitude of $|11\\rangle$ is at the bottom pole of the sphere.

### 3.4 Exercise: <a id="ex3"></a>

1. Create a quantum circuit that produces the Bell state: $\\tfrac{1}{\\sqrt{2}}(|01\\rangle + |10\\rangle)$.
   Use the statevector simulator to verify your result.

1. The circuit you created in question 1 transforms the state $|00\\rangle$ to $\\tfrac{1}{\\sqrt{2}}(|01\\rangle + |10\\rangle)$, calculate the unitary of this circuit using Qiskit's simulator. Verify this unitary does in fact perform the correct transformation.

1. Think about other ways you could represent a statevector visually. Can you design an interesting visualization from which you can read the magnitude and phase of each amplitude?

## 4. References

[1] Asher Peres, Daniel R. Terno, _Quantum Information and Relativity Theory,_ 2004, https://arxiv.org/abs/quant-ph/0212023

```python3
import qiskit.tools.jupyter
%qiskit_version_table
```

```
<IPython.core.display.HTML object>
```
