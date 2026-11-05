********************************
Using MCPL from the command line
********************************

The command-line tool ``mcpltool`` (from the ``mcpl-python`` package) inspects
MCPL files, shows statistics and plots of their contents, edits particles with
expressions, and merges, extracts, or repairs files. Before MCPL 3.0.0, it was
called ``pymcpltool``. `The MCPL paper (section 2.3)
<https://mctools.github.io/mcpl/mcpl.pdf#nameddest=subsection.2.3>`__ describes
the earlier version of the tool (written in C).

.. _usage_cmdline-examples:

Examples
--------

A small example file is available at `examples/example.mcpl
<https://github.com/mctools/mcpl/raw/HEAD/examples/example.mcpl>`__, and
``mcpltool --create-examples`` creates three larger ones (with a million
particles each, or N with ``--create-examples=N``).

.. _usage_cmdline-inspect-file-contents:

Inspect file contents
~~~~~~~~~~~~~~~~~~~~~

Without other options, ``mcpltool`` prints the header and the first ten
particles of a file:

.. literalinclude:: ../build/autogen/cmdline_inspect.txt
   :language: console

The ``-l`` (limit) and ``-s`` (skip) flags can be used to change which
particles are printed (use ``-l0`` to print *all* particles), ``-n`` suppresses
the header information, and ``-j`` shows only the header.

.. _usage_cmdline-extract-some-particles-from-a-file:

Extract some particles from a file
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

With ``-x`` (``--extract``), particles are copied to a new file. With ``-e``
(``--edit``), they are filtered and changed with an :doc:`edit expression
<usage_expressions>`, for instance by `particle type
<https://pdg.lbl.gov/2024/reviews/rpp2024-rev-monte-carlo-numbering.pdf>`__
(2112 for neutrons, 22 for gammas, or the names of :ref:`common particles
<usage_expressions-operators-functions-and-names>`). The comment which ``-x``
adds to the header of the new file describes how the particles were extracted
(like ``mcpltool: extracted particles with -e "pdgcode==neutron"``), so that
files extracted in the same way can be merged. ``--no-comment`` leaves it out.

.. literalinclude:: ../build/autogen/cmdline_extract_e.txt
   :language: console

The output file is compressed with gzip if its name ends with ``.mcpl.gz``.
Existing files are not overwritten, unless the ``--allow-overwrite`` option is
given (this holds for all files written by ``mcpltool``, while the viewers
ask first).

With ``-l`` and ``-s``, particles are extracted by their position in the file,
here one particle at position 123:

.. literalinclude:: ../build/autogen/cmdline_extract_ls.txt
   :language: console

.. _usage_cmdline-merging-compatible-files:

Merging compatible files
~~~~~~~~~~~~~~~~~~~~~~~~

With ``-m`` (``--merge``), compatible files are merged into a new file:

.. literalinclude:: ../build/autogen/cmdline_merge.txt
   :language: console

Files are compatible if they have the same settings and metadata (like
comments and blobs), which the merged file then also has.

.. _usage_cmdline-merging-incompatible-files-forcemerge:

Merging incompatible files ("forcemerge")
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Files which are not compatible can still be merged with ``--forcemerge``, but
their comments and blobs are left out, and also their userflags (unless
``--keepuserflags`` is given) and userdata (unless all files have the same
userdata layout). Here the example file is merged with a file made from it with
``-e``, which has more comments:

.. literalinclude:: ../build/autogen/cmdline_forcemerge.txt
   :language: console

The merged file uses settings which can hold the particles of all files (for
instance double precision, if any of the files uses it). Because of the lost
metadata, use ``--forcemerge`` only as a last resort.

.. _usage_cmdline-dry-runs:

Dry runs
~~~~~~~~

To see what a command would do without actually modifying any files, add
``--dry-run`` (or ``-d``):

.. literalinclude:: ../build/autogen/cmdline_dryrun.txt
   :language: console

.. _usage_cmdline-selecting-editing-and-plotting-particles-with-expressions:

Editing and plotting particles with expressions
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Particles can be filtered and changed with an edit expression with the ``-e``
(``--edit``) option: statements separated by ``;``, executed in order, where
filter conditions keep only the particles for which they are true. ``-H HIST``
(``--hist``) plots a histogram of expressions. Here neutrons below 1 MeV are
extracted, while setting their z coordinates to 0 and their wavelengths to 1.8
Aa, and only those within 10 cm of the z axis are kept:

.. literalinclude:: ../build/autogen/cmdline_edit.txt
   :language: console

With ``--code=c`` (or ``--code=cpp``), ``-x`` instead prints a complete C (or
C++) program doing the same, with the other options, for files like the given
one (with the same userdata layout). The program takes the input and output
files as arguments, and is built against MCPL like any other program using it
(see :doc:`usage_c` and :doc:`usage_cpp`):

.. literalinclude:: ../build/autogen/cmdline_code.txt
   :language: none

And here the energy spectrum of all particles is plotted, with a curve for each
particle type (the options of the histogram follow the expression, separated
by ``;``):

.. code:: console

   $ mcpltool -H "ekin/MeV;logx" example.mcpl

.. image:: ../build/autogen/cmdline_hist.png
   :alt: Energy spectrum of each particle type

The plot is shown in a window with matplotlib, or in the terminal with
``mcpltool -t -H ...``:

.. literalinclude:: ../build/autogen/cmdline_hist_term.txt
   :language: none

In terminals, such plots are shown in colour (``--color=never`` turns this
off). With ``-o FILE``, the plot is saved in a file instead of being shown, in
the format given by the extension: ``.png``, ``.pdf``, or ``.svg`` for an image,
or ``.txt`` for the plot drawn as text.

The expressions, and many more examples, are described on :doc:`a page of their
own <usage_expressions>`.

.. _usage_cmdline-get-full-usage-instructions:

Get usage instructions
~~~~~~~~~~~~~~~~~~~~~~

A summary of the most common options is shown with ``-h`` (``--help``):

.. code:: console

   $ mcpltool -h

.. literalinclude:: ../build/autogen/mcpltool_help.txt
   :language: none

All options are shown with ``--full-help``, and how to write the edit
expressions of ``-e`` and the histograms with ``-e help`` and
``--hist-help``.
All of these are also listed in the :doc:`command reference <cmdline>`.

.. _usage_cmdline-extract-statistics-from-a-file:

Extract statistics from a file
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

With ``-S`` (``--stats``), ``mcpltool`` shows statistics of the particles and of
their fields (also for only some of them, with ``-e``, ``-l``, and ``-s``):

.. code:: console

   $ mcpltool -S example.mcpl

.. literalinclude:: ../build/autogen/stats_example.txt
   :language: none

For plots of the particles, use the :doc:`viewers <viewers>` (``-w`` or ``-t``)
or histograms (``-H HIST``).

.. _usage_cmdline-view-the-particles-interactively:

View the particles interactively
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

With ``-w`` (``--window``) or ``-t`` (``--terminal``), ``mcpltool`` opens the
GUI viewer or the terminal viewer, described on the :doc:`Viewers <viewers>`
page:

.. code:: console

   $ mcpltool -w example.mcpl

.. _usage_cmdline-extract-file-contents-to-text-file:

Extract file contents to text file
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

With ``--text``, the particles are written to a text file with one column per
field, for software which needs such files (they are much larger than MCPL
files):

.. literalinclude:: ../build/autogen/cmdline_text.txt
   :language: console

The first lines of the resulting file:

.. literalinclude:: ../build/autogen/cmdline_text_head.txt
   :language: none

