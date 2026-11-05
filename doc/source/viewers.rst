#######
Viewers
#######

With ``-w`` (``--window``), ``mcpltool`` opens the GUI viewer (which needs Tk
and matplotlib), and with ``-t`` (``--terminal``) the terminal viewer:

.. code:: console

   $ mcpltool -w example.mcpl

.. image:: ../build/autogen/viewer.png
   :alt: The viewer of mcpltool

It shows histograms of the particles (as for ``-H HIST``) in groups, by default
the spectra and the particle fields, each with an overview of its plots. Further
groups (the geometry, beam profiles, 3D plots, and correlations) are activated
by clicking on them in the GUI viewer. New plots (``a``) go to the group
"Custom", and changing a plot of another group copies it there. Skip, Limit, and
Edit (like ``-s``, ``-l``, and ``-e``) choose the particles of all plots; in the
GUI viewer, the Composer builds the edit from menus and shows how many particles
are left after each part. The particles are kept in memory (up to 100 MB by
default), so changes do not read the file again; if not all particles fit, the
plots use only the first ones, while written files always get all particles.
With ``w``, the edited
particles are written to a new file, and "Show code" gives the ``mcpltool``
command and the Python, C++, and C code doing the same. ``h`` shows the help,
which describes all keys and buttons.

.. _viewers-saving-the-state:

Saving the state
================

With ``v``, the state of the viewer (the fields, the groups shown, and the
plots) is saved in a file, which ``mcpltool -w FILE.json FILE`` (or with ``-t``)
opens again. When the viewer is closed, the command opening it again in the
same state is printed (with its state as text, as in
``mcpltool -w "{'groups':['spectra','beamz']}" FILE``). In the terminal viewer,
the key ``c`` chooses which groups of plots are shown.

.. _viewers-the-terminal-viewer:

The terminal viewer
===================

The terminal viewer (``-t``) uses the ``curses`` module of Python, which
on Windows needs the ``windows-curses`` package (included in the ``curses``
and ``all`` extras of ``mcpl``). ``--color=never`` turns off its colours
(as for ``-t -H HIST``). With ``o``, it opens the current plot in a window, and
with ``g`` the GUI viewer, in the same state.
