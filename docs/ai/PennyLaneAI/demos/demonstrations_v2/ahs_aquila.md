<!-- 由 demo2md.py 从 ahs_aquila/demo.py 转换 -->

pennylane/devices/legacy_facade.py:194: PennyLaneDeprecationWarning: Setting shots on device is deprecated.
Please use the `set_shots` transform on the respective QNode instead.
warnings.warn(

## Creating a Rydberg Hamiltonian

To create a pulse program, we first create a :class:`~pennylane.pulse.ParametrizedHamiltonian` that describes
a Rydberg system and drive we want to implement. Once created, this can be used with the `default.qubit` device to
simulate the system's behaviour directly in PennyLane, as well as with the AWS simulator and hardware services.

Atom layout and interaction term

Recall that placing atoms in close proximity creates a blockade effect, where it is energetically
favourable for only one atom in each pair to be in the Rydberg state.

Here we define a lattice of 3 atoms, all close enough together that we would expect only one of them
to be excited at a time. We can see the hardware specifications for the atom lattice via:

units from the hardware backend are specified in SI units, in this case metres

{'area': {'width': Decimal('0.000075'), 'height': Decimal('0.000076')},
'geometry': {'spacingRadialMin': Decimal('0.000004'),
'spacingVerticalMin': Decimal('0.000004'),
'positionResolution': Decimal('1E-8'),
'numberSitesMax': 256}}

We can see that the atom field has a width of $75 , \\mu m$ and a height of $76 , \\mu m.$
Additionally, we can see that the minimum radial spacing and minimal vertical spacing between two
atoms are both $4 , \\mu m,$ and the resolution for atom placement is $0.1 , \\mu m.$ For more
details accessing and interpreting these specifications, see Amazon Braket’s starter `Aquila example notebook <https://github.com/aws/amazon-braket-examples/blob/main/examples/analog_hamiltonian_simulation/01_Introduction_to_Aquila.ipynb>`\_\_.

In PennyLane, we will specify these distances in micrometres. Let's set the coordinates to be three
points on an equilateral triangle with a side length of $5 , \\mu m,$ which should be well within
the blockade radius:

coordinates: [(0, 0), (5, 0), (2.5, 4.330127018922194)]

![](../_static/demonstration_assets/ahs_aquila/rydberg_blockade_coordinates.png)

If we want to create a Hamiltonian that we can use in PennyLane to accurately simulate a system, we
need the correct physical constants; in this case, we need an accurate value of $C_6$ to
calculate the interaction term (different atoms and different sets of energy levels will have different
physical constants). We can access these via

{'interaction_coeff': 862619.7915580727}

PennyLane provides a helper function that creates the relevant Hamiltonian,
:func:`~pennylane.pulse.rydberg_interaction`. We pass this function the atom coordinates, along with the
`settings` we retrieved above, to create the interaction term for the Hamiltonian:

Driving field

The global drive is in relation to the transition between the ground and rydberg states. It is
defined by 3 components: the *amplitude* (Rabi frequency), the *phase*, and the *detuning*. Let us consider the hardware
limitations on each of these. We can access the dictionary for hardware specifications for driving the
Rydberg transition just as we did for the lattice specifications above:

{'c6Coefficient': Decimal('5.42E-24'),
'rydbergGlobal': {'rabiFrequencyRange': (Decimal('0.0'),
Decimal('15800000.0')),
'rabiFrequencyResolution': Decimal('400.0'),
'rabiFrequencySlewRateMax': Decimal('400000000000000.0'),
'detuningRange': (Decimal('-125000000.0'), Decimal('125000000.0')),
'detuningResolution': Decimal('0.2'),
'detuningSlewRateMax': Decimal('6000000000000000.0'),
'phaseRange': (Decimal('-99.0'), Decimal('99.0')),
'phaseResolution': Decimal('5E-7'),
'timeResolution': Decimal('1E-9'),
'timeDeltaMin': Decimal('5E-8'),
'timeMin': Decimal('0.0'),
'timeMax': Decimal('0.000004')},
'rydbergLocal': None}

It is important to note that these quantities are in radians per second rather than Hz where relevant, and
are all in SI units. This means that for amplitude and detuning, we will need to convert from angular
frequency in rad/s to standard frequency in MHz (the expected input unit in PennyLane) to understand
the limits on PennyLane inputs. For example, for the largest possible detuning value specified in
PennyLane should be 19.89 MHz:

19.89436788648692

For further details on how to access the specifications and their descriptions for the device,
including accessing units and more detailed descriptions, see
`AWS Aquila Notebook 01 <https://github.com/aws/amazon-braket-examples/blob/main/examples/analog_hamiltonian_simulation/01_Introduction_to_Aquila.ipynb>`\_\_.

A summary of the general hardware restrictions for Rydberg drive in PennyLane's expected units
can be seen in the table below. Note that these can be subject to change, and for thoroughness
it is best practice to confirm these numbers by accessing the device's `hardware_capabilities`
as shown above.

All values in units of frequency (amplitude and detuning) are provided here in the input units
expected by PennyLane (MHz). For simulations, these numbers will be converted to angular frequency
(multiplied by $2 \\pi$) internally as needed.

Note that when uploaded to hardware, the amplitude and detuning will be piecewise linear functions,
while phase is piecewise constant. For amplitude and detuning, there is a maximum rate of change for
the hardware output.

```
+---------------+------------------+------------------+---------------+---------------+-------------------------+
| .. centered:: | .. centered::    | .. centered::    | .. centered:: | .. centered:: | .. centered::           |
|  Parameter    |  Minimum value   |   Maximum value  |   Resolution  |  PWC or PWL   |  Maximum rate of change |
+===============+==================+==================+===============+===============+=========================+
| Amplitude     | 0 MHz            |  2.51465 MHz     | 6.4e-5 MHz    |  PWL          | 39788735 MHz/s          |
+---------------+------------------+------------------+---------------+---------------+-------------------------+
| Phase         | -99 rad          |  +99 rad         | 5e-7 rad      |  PWC          | N/A                     |
+---------------+------------------+------------------+---------------+---------------+-------------------------+
| Detuning      | -19.89436788 MHz | +19.89436788 MHz | 3.2e-8 MHz    |  PWL          |  39788735 MHz/s         |
+---------------+------------------+------------------+---------------+---------------+-------------------------+
```

For the amplitude, there is an additional restriction that the first and last set-point in the pulse must
be 0 MHz. The phase has a similar restriction for the first set-point, though the last set-point can take
any value in the allowed range. There are no special restriction on the start and end points for detuning.

A few additional limitations to be aware of are:

- For hardware upload, the full pulse program must not exceed $4 , \\mu s.$
- The conversion from PennyLane to hardware upload will place set points every 50ns—consider this

Each of the 3 parameters can either be constant for the duration of the pulse, or they can be defined by a
callable, where the callable should respect the above hardware output capabilities at all time points.
For an initial drive term, let's start by defining a simple pulse with a time-dependent amplitude.
Phase and detuning will both be set to 0.

For the pulse shape, we'll create a gaussian envelope. Because we also want to run the
simulation in PennyLane, we need to define the pulse function using `jax.numpy`.
The time is expected to be specified in microseconds for the callable.

![](../_static/demonstration_assets/ahs_aquila/gaussian_fn.png)

We can then define our drive using via :func:`~pennylane.pulse.rydberg_drive`:

With only amplitude as non-zero, the overall driven Hamiltonian in this case simplifies to:

Now we will use our `ParametrizedHamiltonian` terms to run a pulse program!

{'110': 1, '111': 999}

## Simulating Rydberg blockade in PennyLane

To simulate the effect of Rydberg blockade, we create a new circuit that includes both
the drive and the interaction term. We can run this simulation either in PennyLane, or
using the local simulator provided by AWS:

PennyLane simulation: {'000': 76, '001': 286, '010': 300, '100': 338}
AWS local simulation: {'000': 63, '001': 354, '010': 273, '100': 310}

When we apply the pi-pulse, but now to the full Hamiltonian including the interaction term, we
observe that only one of the three qubits is in the excited state. This is indeed the expected
effect of Rydberg blockade arising from the interaction term.

The blockade radius $R_b$ is proportional to the $C_6^{1/6}$ value for the transition
(determining the scale of the coefficient $C_6/R\_{jk}^6$). However, it is not determined by the interaction term
alone-the blockade radius is also inversely proportional to how hard we drive the atoms. The blockade radius can be
estimated as

Where $\\Omega$ and $\\Delta$ describe the amplitude and detuning of the drive, respectively.

![](../_static/demonstration_assets/ahs_aquila/rydberg_blockade.png)

```
Rydberg blockade doesn't allow neighboring atoms in close proximity to all be in the excited state.
```

## Rydberg blockade on the QuEra hardware

Let’s look at how we would move this simple pulse program from local simulations to hardware.

Before uploading to hardware, it’s best to consider whether there are any constraints we need to be
aware of. Only our amplitude parameter is non-zero, so let’s review the limitations we need to
respect for defining an amplitude on hardware:

- All values must be within 0 to 2.51465 MHz
- The output will be linear between set-points, and the rate of change must never exceed 39788735 MHz/s
- The amplitude sequence must start and end at 0 MHz

start value: 0.00773 MHz

Our maximum amplitude value and maximum rate of change are well below hardware limits, so the only
constraint we need to enforce for our pulse program is ensuring the values at timestamps 0 and
$1.75 , \\mu s$ are 0. For this, we can use a convenience function provided in the pulse module,
:func:`~pennylane.pulse.rect`. We can wrap an existing function with it in order to apply a rectangular window
within which the pulse has non-zero values.

Note that the function is non-zero outside the window, and the window is defined as including the
end-points. This means to ensure that 0 and 1.75 return 0, they need to be outside the interval
defining the window; we’ll use `windows=[0.01, 1.749]`. Our modified global drive is then:

At this point we could skip directly to defining a `qnode` using the `aquila` device and running our
pulse program. However, before we do, let’s take a look at how the parameters
we’ve used to define our pulse program will be converted into hardware upload data. It can be useful
to examine this to ensure your pulse program looks as you expect it to before paying for a hardware run.

To do this, we create the operator we will be using in our circuit, and pass it to a method on the
hardware device that creates an AHS program for upload:

On a hardware device, the `create_ahs_program` method will modify both the register and the pulses
before upload (this method is called internally when a circuit is run on the `aquila` device).
Float variables are rounded to specific, valid set points, producing a discretized
version of the input (for example, atom locations in the register lock into grid points). For this
pulse, we’re interested in the amplitude and the register.

For the register, recall that we defined our coordinates in micrometres as
`[(0, 0), (5, 0), (2.5, 4.330127018922194)]`, and that we expect the hardware upload program to be
in SI units, i.e. micrometres have been converted to metres. We can access the
`ahs_program.register.coordinate_list` to see the $x$ and $y$ coordinates that will be passed to
the hardware, and plot them against the coordinates in the register we defined for the Hamiltonian:

![](../_static/demonstration_assets/ahs_aquila/rydberg_blockade_coordinates_discretized.png)

We can see that the final y-coordinate has been shifted ever so slightly when discretizing. We’re happy
with this very minor change, but in more intricate atom layouts, small adjustments in coordinates could
have a meaningful impact in executing the program.

Let's also look at the amplitude data. We can access the set-points for hardware upload from the program as
`ahs_program.hamiltonian.amplitude.time_series`, which contains both the `times()` and
`values()` for set-points. The `amplitude` can be switched for `phase` or `detuning` to
access other relevant quantities.

hardware set-points after conversion and discretization

![](../_static/demonstration_assets/ahs_aquila/gaussian_fn_vs_upload.png)

Since we are happy with this, let us send this task to hardware now. If there are any hardware incompatibilities
with the upload data that we’ve missed, we will be informed immediately.
Otherwise, the task will be sent to the remote hardware; it will be run when the hardware is online and we
reach the front of the queue.

```
 Note that running on hardware is a paid service and running the below code on hardware will result in
```

@qp.qnode(rydberg_simulator)

{'000': 71, '001': 296, '010': 321, '100': 312}

We observe the same pattern on the hardware that we can see in simulation—a single
excitation amongst the three atoms within the blockade distance of one another.
On hardware, it is possible to scale models beyond what is feasible to simulate;
while simulation can't handle large numbers of qubits, the Aquila QPU can be initialized
with up to 256 qubits!

## Conclusion

Rydberg atom systems are an interesting and developing field within quantum computing. It is now
possible to connect to the Aquila QPU via PennyLane and Amazon Braket, and perform measurements on hardware
with up to 256 qubits. Programs for the Aquila hardware can be defined using PennyLane's
:mod:`~pennylane.pulse` module, allowing users to define time-dependent control of pulse parameters.

Interfacing with the Aquila hardware provides an opportunity to take a small model of a concept that
has been tested in simulation, and scale it up to run on up to 256 qubits on hardware. Manipulating
Rydberg atom systems through pulse-level control has applications in probing new areas of fundamental
physics—like simulating quantum spin liquids at scales where it is not possible to classically
simulate the quantum dynamics of the full experimental system! [^Semeghini] [^Asthana2022]

Here, we have demonstrated a simple, amplitude-only pulse implementing the quintessential behaviour
of Rydberg atom systems: Rydberg blockade. Introducing phase and detuning to create a more complex
drive Hamiltonian, and arranging atoms to create specific configurations of inter-atom interaction,
allows more intricate systems to be studied.

## References

```
G. Semeghini, H. Levine, A. Keesling, S. Ebadi, T.T. Wang, D. Bluvstein, R. Verresen, H. Pichler,
M. Kalinowski, R. Samajdar, A. Omran, S. Sachdev, A. Vishwanath, M. Greiner, V. Vuletic, M.D. Lukin
"Probing topological spin liquids on a programmable quantum simulator"
`arxiv.2104.04119 <https://arxiv.org/abs/2104.04119>`__, 2021.


V. Lienhard, S. de Léséleuc, D. Barredo, T. Lahaye, A. Browaeys, M. Schuler, L.-P. Henry, A.M. Läuchli
"Observing the Space- and Time-Dependent Growth of Correlations in Dynamically Tuned Synthetic Ising
Models with Antiferromagnetic Interactions"
`arxiv.2104.04119 <https://arxiv.org/abs/1711.01185>`__, 2018.


Amazon Web Services: Amazon Braket
"Hello AHS: Run your first Analog Hamiltonian Simulation"
`AWS Developer Guide <https://docs.aws.amazon.com/braket/latest/developerguide/braket-get-started-hello-ahs.html>`__


Alexander Keesling, Eric Kessler, and Peter Komar
"AWS Quantum Technologies Blog: Realizing quantum spin liquid phase on an analog Hamiltonian Rydberg simulator"
`Amazon Quantum Computing Blog <https://aws.amazon.com/blogs/quantum-computing/realizing-quantum-spin-liquid-phase-on-an-analog-hamiltonian-rydberg-simulator/>`__, 2021.
```
