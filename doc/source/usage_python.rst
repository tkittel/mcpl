**********************
Using MCPL from Python
**********************

The ``mcpl`` Python module reads MCPL files (since MCPL 1.2.0), and since MCPL
3.0.0 also creates new files, and edits, merges, or plots particles. Most users
do not need to write code to use MCPL, as their simulation codes read and write
MCPL files directly (see :doc:`supported codes <hooks>`).

This page shows the basic usage with short recipes, while more details are
given on the page about :doc:`advanced usage <usage_python_advanced>`,
and all classes and functions are described in the :doc:`API
reference <python_api>`.

.. _usage_python-reading-mcpl-files:

Reading MCPL files
------------------

.. _usage_python-opening-mcpl-files-and-accessing-particle-contents:

Opening MCPL files and accessing particle contents
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

To read the particles of a file one by one:

.. code:: python

   import mcpl
   myfile = mcpl.MCPLFile("myfile.mcpl")
   for p in myfile.particles:
      print( p.x, p.y, p.z, p.ekin )

This prints the positions (in cm) and kinetic energies (in MeV) of the
particles. The names and units of all fields are listed on the
:doc:`file_contents` page.

.. _usage_python-access-blocks-of-particles-for-efficiency:

Access blocks of particles for efficiency
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

For large files, it is much faster to read many particles at once, with
``particle_blocks``:

.. code:: python

   import mcpl
   myfile = mcpl.MCPLFile("myfile.mcpl")
   for p in myfile.particle_blocks:
      print( p.x, p.y, p.z, p.ekin )

Here, fields like ``p.x`` and ``p.ekin`` are `NumPy <http://www.numpy.org/>`__
arrays. By default, each block has up to 10000 particles (fewer when an edit
filters them out; the ``blocklength`` argument of ``MCPLFile`` changes this).

.. _usage_python-access-file-level-meta-data:

Access file-level meta-data
~~~~~~~~~~~~~~~~~~~~~~~~~~~

The header of the file is also available:

.. code:: python

   import mcpl
   myfile = mcpl.MCPLFile("myfile.mcpl")
   print( 'Particles:', myfile.nparticles )
   print( 'Created by:', myfile.sourcename )
   if myfile.opt_polarisation:
       print( 'File has polarisation info' )
   for c in myfile.comments:
       print( 'Comment:', c )

``help(mcpl.MCPLFile)`` lists all of it.

.. _usage_python-quick-recipes:

Quick recipes
-------------

.. _usage_python-creating-a-file:

Creating a file
~~~~~~~~~~~~~~~

Particles are added to new files in blocks, with the particle data given as
NumPy arrays (or single values used for all particles):

.. code:: python

   import mcpl
   import numpy as np

   n = 1000
   with mcpl.MCPLOutFile( "myfile.mcpl" ) as f:
       f.add_particles(
           pdgcode = 2112,  # all are neutrons
           position = np.zeros((n,3)),
           direction = (0.0, 0.0, 1.0),  # all same
           ekin = np.linspace(1e-9, 1e-6, n),
           weight = 1.0 )

Positions are in cm, kinetic energies in MeV, and times in ms. See the
:ref:`advanced usage <usage_python_advanced-creating-mcpl-files>` for the
header information and file settings.

.. _usage_python-selecting-and-editing-particles:

Editing particles
~~~~~~~~~~~~~~~~~

Particles can be filtered and changed with short :doc:`edit expressions
<usage_expressions>`, for instance when copying them into a new file. Here
the neutrons below 25 meV within 5 cm of the z axis are copied, rotated 90
degrees around the z axis, and moved 1 m along it:

.. code:: python

   import mcpl
   edit = ( "pdgcode == neutron and ekin < 25meV"
            " and hypot(x,y) < 5cm;"
            " rotate_z(90deg); z += 1m" )
   fin = mcpl.MCPLFile( "input.mcpl.gz", edit = edit )
   with mcpl.MCPLOutFile( "output.mcpl" ) as fout:
       fout.transfer_metadata( fin )  # copy header
       for block in fin.particle_blocks:
           fout.add_particles( block )

With ``skip`` and ``limit``, only a range of the particles in the file is used
(before they are edited), like with the ``-s`` and ``-l`` options of
``mcpltool``: ``mcpl.MCPLFile( "input.mcpl.gz", skip = 1000, limit = 500 )``
gives (at most) 500 particles after the first 1000.

.. _usage_python-merging-files:

Merging files
~~~~~~~~~~~~~

.. code:: python

   import mcpl
   files = [ "file1.mcpl", "file2.mcpl" ]
   with mcpl.merge_files( "out.mcpl", files ) as f:
       print( "Particles:", f.nparticles )

.. _usage_python-per-particle-userdata:

Per-particle userdata
~~~~~~~~~~~~~~~~~~~~~

Particles can carry custom data beyond the 32 bit ``userflags``, described by a
layout of named fields (see the :ref:`advanced
usage <usage_python_advanced-per-particle-userdata>`):

.. code:: python

   import mcpl
   layout = "temp:float32,volume:int32"
   f = mcpl.MCPLOutFile( "out.mcpl",
                         userdata_layout = layout )
   with f:
       f.add_particles( ..., userdata = {
           "temp" : temps, "volume" : volumes } )
   with mcpl.MCPLFile( "out.mcpl" ) as f:
       for block in f.particle_blocks:
           print( block.userdata["temp"].mean() )

.. _usage_python-plotting:

Plotting
~~~~~~~~

Histograms of any quantity can be plotted (or saved in files) with
:ref:`expressions <usage_expressions-histograms>`. Here the angles (in
degrees) between the z axis and the directions of the neutrons above 1 keV are
shown, as a curve for each half of the x-y plane:

.. code:: python

   import mcpl
   with mcpl.MCPLFile( "myfile.mcpl.gz",
                       edit = "pdgcode == neutron and ekin > 1keV" ) as f:
       h = mcpl.histogram( f, "acos(uz)/deg;range=0:90;display_by=x > 0cm" )
   h.plot()  # or h.plot( filename = "angles.pdf" )

``mcpl.view`` opens the :doc:`GUI viewer <viewers>` (or the terminal viewer,
with ``terminal = True``), optionally in a state saved earlier (as in
``state = "myfile_viewer.json"``):

.. code:: python

   import mcpl
   mcpl.view( "myfile.mcpl.gz", edit = "pdgcode == neutron" )

.. _usage_python-scipp:

Conversion to scipp
~~~~~~~~~~~~~~~~~~~

With the `scipp <https://scipp.github.io/>`__ package (``pip install
"mcpl-python[scipp]"``, for Python 3.12 or later), the particles of a file can
be converted to a scipp ``DataArray``, with the weights as data and the
particle fields (and any userdata) as coordinates, also with extra coordinates
calculated with expressions. For large files, ``scipp_blocks`` converts the
particles block by block:

.. code:: python

   import mcpl
   f = mcpl.MCPLFile( "myfile.mcpl.gz",
                      edit = "pdgcode == neutron" )
   da = f.to_scipp( coords = { "wavelength" : "wavelength" } )
   for da in f.scipp_blocks():
       print( da.sum().value )

.. _usage_python-where-to-find-more-documentation:

Where to find more documentation
--------------------------------

Python's integrated ``help()`` function shows the documentation of the
``mcpl`` module and its classes and functions, and the same documentation is in
the :doc:`Python API reference <python_api>`.

More complete examples can be found in `pyexample_readmcpl
<https://github.com/mctools/mcpl/blob/main/examples/pyexample_readmcpl>`__,
`pyexample_writemcpl
<https://github.com/mctools/mcpl/blob/main/examples/pyexample_writemcpl>`__,
`pyexample_filtermcpl
<https://github.com/mctools/mcpl/blob/main/examples/pyexample_filtermcpl>`__,
and `pyexample_editmcpl
<https://github.com/mctools/mcpl/blob/main/examples/pyexample_editmcpl>`__.
