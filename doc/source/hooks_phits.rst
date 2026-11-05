*************************
MCPL converters for PHITS
*************************

The commands ``phits2mcpl`` and ``mcpl2phits`` convert between MCPL files and
the binary dump files with which `PHITS <https://phits.jaea.go.jp/>`__ stops and
restarts simulations (tested with PHITS v3.10). The dump files are described in
`the PHITS manual <https://phits.jaea.go.jp/manual/manualE-phits.pdf>`__. Since
they must be configured to contain the right information, the configuration of
the PHITS input deck is shown first, followed by examples.

The two commands are part of the ``mcpl-extra`` package (see
:doc:`Installation <get>`).

.. _hooks_phits-configuration-for-phits-input-deck:

Configuration for PHITS input deck
----------------------------------

.. _hooks_phits-producing-binary-dump-files-with-phits:

Producing binary dump files with PHITS
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Binary dump files are written by the ``t-cross``, ``t-product``, or ``t-time``
tallies of PHITS, with lines like these in the tally section:

::

      dump = 13
      1 2 3 4 5 6 7 8 9 10 14 15 16
      file = myout

This writes the binary dump file ``myout_dmp``, and a summary text file
``myout``. These 13 parameters include the polarisation (spin direction). The
only other supported variant leaves out the polarisation, which makes the files
22% smaller:

::

      dump = 10
      1 2 3 4 5 6 7 8 9 10
      file = myout

``phits2mcpl`` recognises both variants by itself. An example of a t-cross
tally capturing all particles going from region 1 to region 2:

::

   [ t-cross ]
      part = all
      mesh = reg
      reg = 1
      r-from r-to area
       1      2   1.0
      dump = 13
      1 2 3 4 5 6 7 8 9 10 14 15 16
      file = myout

To capture only some particle types, change ``part``, for example to
``part = proton neutron photon``. More details are in the PHITS manual.

.. _hooks_phits-reading-binary-dump-files-into-phits:

Reading binary dump files into PHITS
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Give the binary dump file in the ``[ Source ]`` section, with the dump
configuration exactly as below for the files written by ``mcpl2phits``:

::

   [ Source ]
      s-type =  17
       file = phits.dmp
       dump = 13
       1 2 3 4 5 6 7 8 9 10 14 15 16

For files written by ``mcpl2phits --nopol`` (without polarisation), use
instead:

::

   [ Source ]
      s-type =  17
       file = phits.dmp
       dump = 10
       1 2 3 4 5 6 7 8 9 10

.. _hooks_phits-examples:

Examples
--------


.. _hooks_phits-converting-a-phits-file-to-mcpl:

Converting a PHITS file to MCPL
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Give ``phits2mcpl`` the dump file and the name of the MCPL file to create:

.. literalinclude:: ../build/autogen/extra/phits2mcpl.txt
   :language: console

The output file is compressed with gzip as its name ends with ``.mcpl.gz``
(with ``newfile.mcpl`` it would be uncompressed). Existing files are not
overwritten, unless the ``--allow-overwrite`` option is given.

``mcpltool`` then shows:

.. literalinclude:: ../build/autogen/extra/phits_inspect.txt
   :language: console

More information can be stored in the file: ``-d`` stores numbers in double
precision, ``-c <input_deck>`` embeds the PHITS input deck in the header, and
``-s <dump_summary>`` the dump summary file (where ``mcpltool
-bphits_input_deck newfile.mcpl.gz`` and ``mcpltool
-bphits_dump_summary_file newfile.mcpl.gz`` show them again). We recommend
embedding both for later reference. With all three:

.. code:: shell

   phits2mcpl -d -c input_deck -s dump_summary \
     phits.dmp newfile.mcpl.gz

.. _hooks_phits-converting-an-mcpl-file-to-phits:

Converting an MCPL file to PHITS
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

``mcpl2phits`` only needs the names of the input and output files:

.. literalinclude:: ../build/autogen/extra/mcpl2phits.txt
   :language: console

``mcpl2phits --help`` lists a few more options.

.. _hooks_phits-get-full-usage-instructions:

Get full usage instructions
~~~~~~~~~~~~~~~~~~~~~~~~~~~

The full usage instructions are shown by ``--help``:

.. literalinclude:: ../build/autogen/extra/phits2mcpl_help.txt
   :language: console

and

.. literalinclude:: ../build/autogen/extra/mcpl2phits_help.txt
   :language: console
