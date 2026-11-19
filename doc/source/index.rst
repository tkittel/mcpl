##################################
MCPL - Monte Carlo Particle Lists
##################################

.. figure:: images/mcpl_support_diagram.png
   :figwidth: 45%
   :align: right
   :alt: Applications with MCPL support (and since when)

   Applications with MCPL support

Welcome to the home of MCPL, a binary file format for use in physics
simulations. MCPL files, with extensions ``.mcpl`` and ``.mcpl.gz``, contain
lists of particle state information, and allow for easy storage and
interchange of particles between various Monte Carlo simulation
applications. The MCPL software provides APIs for C, C++, and Python, and
command-line tools for inspecting and modifying files, along with converters
and plugins for several popular simulation packages.

.. note::

   This is the new Sphinx-based MCPL website, which is still in
   development. The current MCPL website is at https://mctools.github.io/mcpl/.

.. include:: cite.inc

.. container:: mcplnews

   .. rst-class:: mcplnews-title

   Latest news

   .. include:: ../build/autogen/news_latest.rst

   More in the :doc:`news archive <news>`.

.. _index-a-quick-look-at-a-file:

A quick look at a file
======================

The particles in a file can be looked at with the viewer of ``mcpltool -w``,
here with the example file of the MCPL distribution:

.. figure:: ../build/autogen/viewer.png
   :alt: The viewer of mcpltool, with an overview of the particles in a file

.. toctree::
   :hidden:
   :maxdepth: 2
   :caption: Overview

   Home <self>
   news
   Installation <get>
   file_contents
   about

.. toctree::
   :hidden:
   :maxdepth: 2
   :caption: Tools

   Command line <usage_cmdline>
   Viewers <viewers>
   Expressions <usage_expressions>

.. toctree::
   :hidden:
   :maxdepth: 2
   :caption: Simulation codes

   Supported codes <hooks>

.. toctree::
   :hidden:
   :maxdepth: 2
   :caption: Programming (API)

   python
   C++ <usage_cpp>
   C <usage_c>

.. toctree::
   :hidden:
   :maxdepth: 2
   :caption: Reference

   format
   mcpltool options <cmdline>
   api

.. toctree::
   :hidden:
   :caption: Project

   license
   contact
   devel
   GitHub <https://github.com/mctools/mcpl>
