<!--
  Source of INSTALL.md and of the "Building from source" page of the website
  (doc/source/get_source.rst). INSTALL.md is generated from this file with
  "mcpldevtool installdoc", and "mcpldevtool check" makes sure that it is up
  to date. Only a subset of Markdown is supported: headings underlined with
  "=" or "-", paragraphs, ``` code blocks, `code`, *emphasis*, plain URLs,
  badge images (only in INSTALL.md), and these comments (which are dropped).
  The sections after the first part ("Standard installation") are shown on
  the website.
-->

Standard installation
=====================

The recommended manner in which to install MCPL is via prebuilt Conda or Python
packages which are available for most modern platforms (including Linux, macOS,
and Windows, on Intel, AMD, and ARM processors).

If using conda, the `mcpl` package can be installed from the conda-forge
channel, by running the command (the `mcpl-extra` package can be installed in a
similar manner):

```
conda install conda-forge::mcpl
```

![Conda Version](https://img.shields.io/conda/v/conda-forge/mcpl)
![Conda Platform](https://img.shields.io/conda/pn/conda-forge/mcpl-lib)
![Conda Downloads](https://img.shields.io/conda/dn/conda-forge/mcpl)

For consistency, it is recommended that your conda environment ONLY uses
packages from the conda-forge channel.

If not using conda, MCPL packages can be installed via a Python installation
tool like `pip`, via the command (again, the `mcpl-extra` package can be
installed in a similar manner):

```
pip install mcpl
```

The `mcpl` package only needs NumPy. For GUI plots, add the extra `[plot]`, and
for the terminal viewer on Windows, add `[curses]` (`[all]` includes both):

```
pip install "mcpl[plot]"
```

![PyPI - Version](https://img.shields.io/pypi/v/mcpl)
![PyPI - Downloads](https://img.shields.io/pypi/dm/mcpl)




Building from source (experts)
==============================

MCPL can be built from the sources in the repository
(https://github.com/mctools/mcpl) with standard tools, CMake and
`pyproject.toml`. If something is unclear, or you run into problems, please
ask on https://github.com/mctools/mcpl/discussions.

To avoid conflicts, first uninstall any existing MCPL packages from your
environment. In a conda environment, only enable the conda-forge channel, and
install the packages `c-compiler`, `cmake`, `make` (Unix only), `zlib`,
`numpy`, `pip`, and `python`.

The repository contains one directory for each package: `mcpl_core`
(`mcpl-core`: the C library, header files, and `mcpl-config`),
`mcpl_python` (`mcpl-python`: the `mcpl` Python module and `mcpltool`),
`mcpl_extra` (`mcpl-extra`: the converters for MCNP and PHITS), and
`mcpl_metapkg` (`mcpl`: a package which only depends on `mcpl-core` and
`mcpl-python`).




pip
---

From the root of a clone of the repository, the Python packages can be built
and installed with `pip` (Python 3.9 or later):

```
pip install ./mcpl_core ./mcpl_python ./mcpl_metapkg
```

The `mcpl-extra` package must be built against the `mcpl-core` package
installed above, which requires the build dependencies to be installed first,
and the build isolation of `pip` to be disabled:

```
pip install scikit-build-core
pip install --no-build-isolation ./mcpl_extra
```




CMake
-----

The `mcpl_core` and `mcpl_extra` directories can also be built and installed
as regular CMake projects (needing CMake 3.21 or later, 3.27 on Windows, a C
compiler, and zlib), here into the directory `/path/to/install`:

```
cmake -S mcpl_core -B build_core -DCMAKE_INSTALL_PREFIX=/path/to/install
cmake --build build_core
cmake --install build_core
cmake -S mcpl_extra -B build_extra -DCMAKE_INSTALL_PREFIX=/path/to/install \
      -DCMAKE_PREFIX_PATH=/path/to/install
cmake --build build_extra
cmake --install build_extra
```

The `mcpl-config` command in `/path/to/install/bin` provides information about
the installation (e.g. `mcpl-config --show libdir`), and downstream CMake
projects can use the installation with `find_package(MCPL)` (see the
`examples/downstream_cmake` directory).




Running the tests
-----------------

The tests in `tests/` are run with CMake on the root of the repository (not on
the `mcpl_xxx/` directories, which are only for building the packages):

```
cmake -S . -B build_tests -DMCPL_ENABLE_TESTING=ON
cmake --build build_tests
ctest --test-dir build_tests
```

Developers can also use the `devel/bin/mcpldevtool` command (e.g.
`mcpldevtool cmake` to build and run the tests, and `mcpldevtool check` for
static code checks).
