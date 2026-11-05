********************
MCPL hooks in McStas
********************

`McStas <http://mcstas.org>`__ reads and writes MCPL files with two components,
`MCPL_input
<https://mcstas.org/download/components/current/misc/MCPL_input.html>`__ and
`MCPL_output
<https://mcstas.org/download/components/current/misc/MCPL_output.html>`__, which
are added to the instrument file where needed. They are described in more detail
in `the MCPL paper (section 3.3)
<https://mctools.github.io/mcpl/mcpl.pdf#nameddest=subsection.3.3>`__.

.. _hooks_mcstas-how-to-use-the-components:

How to use the components
-------------------------

.. _hooks_mcstas-mcpl_input:

MCPL_input
~~~~~~~~~~

To start the simulation with the particles of an MCPL file, add:

.. code:: c

   COMPONENT vin = MCPL_input(
     filename="myfile.mcpl" )
   AT(0,0,0) RELATIVE Origin

The positions in the file are taken relative to the MCPL_input component, so
here relative to the Origin component. For all options of the version of
MCPL_input you have, run:

.. code:: shell

   mcdoc MCPL_input

.. _hooks_mcstas-mcpl_output:

MCPL_output
~~~~~~~~~~~

To write the particles at a given point of the instrument to an MCPL file, add:

.. code:: c

   COMPONENT mcplout = MCPL_output(
     filename="myoutput.mcpl" )
   AT(0,0,0) RELATIVE PREVIOUS

The positions written are relative to the MCPL_output component, so here
relative to the previous component (for instance the sample). For absolute
positions, use ``ABSOLUTE`` (or place the component relative to ``Origin``):

.. code:: c

   COMPONENT mcplout = MCPL_output(
     filename="myoutput.mcpl" )
   AT(0,0,0) ABSOLUTE

For all options of the version of MCPL_output you have, run:

.. code:: shell

   mcdoc MCPL_output
