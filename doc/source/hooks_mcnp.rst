************************
MCPL converters for MCNP
************************

The commands ``ssw2mcpl`` and ``mcpl2ssw`` convert between MCPL files and the
SSW files of MCNPX, MCNP5, and MCNP6. These are the files of the Surface Source
Write/Read (SSW/SSR) feature of MCNP, which stops and restarts simulations at
chosen surfaces (they are sometimes also called "RSSA files"). The commands,
and the MCNP manuals describing how to enable SSW in an *input deck*, are
described in `the MCPL paper (section 3.2)
<https://mctools.github.io/mcpl/mcpl.pdf#nameddest=subsection.3.2>`__. This
page shows typical examples.

The two commands are part of the ``mcpl-extra`` package (see
:doc:`Installation <get>`).

.. _hooks_mcnp-examples:

Examples
--------


.. _hooks_mcnp-converting-an-ssw-file-to-mcpl:

Converting an SSW file to MCPL
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Give ``ssw2mcpl`` the SSW file and the name of the MCPL file to create:

.. literalinclude:: ssw_outputs/ssw2mcpl.txt
   :language: console

The output file is compressed with gzip as its name ends with ``.mcpl.gz`` (with
``newfile.mcpl`` it would be uncompressed). Existing files are not overwritten,
unless the ``--allow-overwrite`` option is given.

More information can be stored in the file: ``-d`` stores numbers in double
precision, ``-s`` stores the MCNP surface IDs in the userflags, and
``-c <input_deck>`` embeds the MCNP input deck in the header (where
``mcpltool -bmcnp_input_deck newfile.mcpl.gz`` shows it again). We recommend
``-c`` for later reference, and ``-s`` is needed to convert the file back for an
MCNP simulation with compatible surface IDs. With all three:

.. code:: shell

   ssw2mcpl -d -s -c input_deck \
     sswfile.w newfile.mcpl.gz

``mcpltool`` then shows:

.. literalinclude:: ssw_outputs/mcpltool.txt
   :language: console

.. _hooks_mcnp-converting-an-mcpl-file-to-ssw:

Converting an MCPL file to SSW
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Besides the MCPL file, ``mcpl2ssw`` needs a reference SSW file from the MCNP
setup where the new SSW file will be used, since the SSW format differs between
MCNP versions, and the files contain details of the geometry. The reference file
can be small. ``mcpl2ssw`` also needs the MCNP surface IDs of the particles:
either one for all particles, given with ``-s``, or the userflags of the MCPL
file.

With ``refsswfile.w`` from the target setup, ``myfile.mcpl.gz`` is converted
into ``newfile.w`` with:

.. literalinclude:: ssw_outputs/mcpl2ssw.txt
   :language: console

Here ``refsswfile.w`` is from MCNP6, while ``myfile.mcpl.gz`` was made by
``ssw2mcpl -s`` from an MCNPX file, so its userflags hold the surface IDs (which
must of course match the target setup). MCPL files from other codes work as
well, as in this example with a file from Geant4, where all particles get the
surface ID 4:

.. literalinclude:: ssw_outputs/mcpl2ssw_s4.txt
   :language: console

.. _hooks_mcnp-get-full-usage-instructions:

Get full usage instructions
~~~~~~~~~~~~~~~~~~~~~~~~~~~

The full usage instructions are shown by ``--help``:

.. literalinclude:: ../build/autogen/extra/ssw2mcpl_help.txt
   :language: console

and

.. literalinclude:: ../build/autogen/extra/mcpl2ssw_help.txt
   :language: console
