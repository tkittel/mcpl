***********
Development
***********

MCPL is developed openly on `GitHub <https://github.com/mctools/mcpl>`__. We
welcome ideas and general discussions in the `Discussions forum
<https://github.com/mctools/mcpl/discussions>`__, and bugs and feature requests
are tracked in the `issue tracker <https://github.com/mctools/mcpl/issues>`__.
`Pull requests <https://github.com/mctools/mcpl/pulls>`__ are of course also
very welcome, as long as the contributions can be included under the same open
source :doc:`Apache 2.0 license <license>` as the rest of MCPL.

.. _devel-contributing:

Contributing
============

How to contribute, including how to set up the developer tools and run the
tests, is described in `CONTRIBUTING.md
<https://github.com/mctools/mcpl/blob/main/CONTRIBUTING.md>`__. Everyone
taking part is expected to follow our `code of conduct
<https://github.com/mctools/mcpl/blob/main/CODE_OF_CONDUCT.md>`__.

In short: be kind and respectful, as described in the code of conduct. Base
pull requests on the ``develop`` branch. Before committing, run ``mcpldevtool
check`` (static checks) and ``mcpldevtool cmake`` (build and run all tests),
after ``. devel/setup.sh`` has put ``mcpldevtool`` on your ``PATH``.

.. _devel-releases:

Releases
========

All releases are listed on the `releases page
<https://github.com/mctools/mcpl/releases>`__, and each has a git tag named
after its version (like ``v2.2.8``). The changes in each release are described
in the `CHANGELOG <https://github.com/mctools/mcpl/blob/main/CHANGELOG>`__.
Versions have the form X.Y.Z. Versions with an odd last number (like 3.0.1) are
volatile development snapshots: they are not intended for production use, and
are only available on GitHub, never as packages on PyPI or conda-forge.

.. _devel-following-the-project:

Following the project
=====================

To be notified of new releases, you can "watch" the repository on GitHub
(choose "Custom" and then "Releases"). If you find MCPL useful, you are also
welcome to give it a star.

.. _devel-logo:

Logo
====

The MCPL logo, in several formats, is available in the `mcpl-logo
<https://github.com/mctools/mcpl-logo>`__ repository.
