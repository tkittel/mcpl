********************************
MCPL support in simulation codes
********************************

Besides the :doc:`generic tools <usage_cmdline>` for MCPL files, most users
can read and write MCPL files directly in their simulation code, with plugins
and converters ("hooks") written by experts of that code. Some of them are also
described in `the MCPL paper (section 3)
<https://mctools.github.io/mcpl/mcpl.pdf#nameddest=section.3>`__.

.. container:: mcplcards

   .. container:: mcplcard

      .. container:: mcplcard-badge

         G4

      :doc:`Geant4 <hooks_geant4>`

      Read particles from MCPL files into Geant4 simulations, or write them to MCPL files, with the classes of the mcpl-geant4 package.

   .. container:: mcplcard

      .. container:: mcplcard-badge

         McStas

      :doc:`McStas <hooks_mcstas>`

      Read or write MCPL files in McStas instruments, with the MCPL_input and MCPL_output components.

   .. container:: mcplcard

      .. container:: mcplcard-badge

         McXtrace

      :doc:`McXtrace <hooks_mcxtrace>`

      Read or write MCPL files in McXtrace instruments, with the MCPL_input and MCPL_output components.

   .. container:: mcplcard

      .. container:: mcplcard-badge

         MCNP

      :doc:`MCNP <hooks_mcnp>`

      Convert between MCPL files and the SSW files of MCNPX, MCNP5, and MCNP6, with ssw2mcpl and mcpl2ssw.

   .. container:: mcplcard

      .. container:: mcplcard-badge

         PHITS

      :doc:`PHITS <hooks_phits>`

      Convert between MCPL files and PHITS dump files, with phits2mcpl and mcpl2phits.

   .. container:: mcplcard

      .. container:: mcplcard-badge

         \+

      :doc:`Other applications <hooks_others>`

      Many more applications support MCPL natively, like OpenMC, VITESS, RESTRAX, and McVINE.

Please :doc:`get in touch <contact>` if you would like to help with hooks for
other applications, or have feedback on the existing ones.

.. toctree::
   :hidden:

   Geant4 <hooks_geant4>
   McStas <hooks_mcstas>
   McXtrace <hooks_mcxtrace>
   MCNP <hooks_mcnp>
   PHITS <hooks_phits>
   Other applications <hooks_others>
