********
Get MCPL
********

The easiest way to install MCPL is with the prebuilt packages for pip or
conda. The ``mcpl`` package provides the :doc:`command-line tools
<usage_cmdline>`, the APIs for :doc:`Python <python>`, :doc:`C++ <usage_cpp>`,
and :doc:`C <usage_c>`, and the CMake configuration. The optional
``mcpl-extra`` package adds converters between MCPL and other file formats.

.. _get-install-via-python-tools:

PyPI
----

MCPL is provided as wheels on `PyPI <https://pypi.org/project/mcpl/>`__:

::

   pip install mcpl mcpl-extra

The ``mcpl`` package only needs NumPy. For GUI plots, add the extra ``[plot]``,
and for the terminal viewer on Windows, add ``[curses]`` (``[all]`` includes
both):

::

   pip install "mcpl[plot]"

.. _get-install-via-conda:

conda-forge
-----------

With conda, install MCPL from the `conda-forge
<https://anaconda.org/conda-forge/mcpl>`__ channel:

::

   conda install -c conda-forge mcpl mcpl-extra

We recommend that your conda environment *only* uses packages from the
conda-forge channel.

.. _get-custom-builds-expert-only:

Building from source
--------------------

How experts can build MCPL from the sources is described on the
:doc:`get_source` page.

.. toctree::
   :hidden:

   get_source
