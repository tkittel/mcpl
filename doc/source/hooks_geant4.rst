*********************
MCPL hooks for Geant4
*********************

The ``mcpl-geant4`` package provides two classes for `Geant4
<http://geant4.cern.ch/>`__: `G4MCPLGenerator
<https://github.com/mctools/mcpl-geant4/blob/HEAD/src/mcpl_geant4/cmake/include/MCPLGeant4/G4MCPLGenerator.hh>`__
generates primary events from the particles in an MCPL file (one particle per
event), and `G4MCPLWriter
<https://github.com/mctools/mcpl-geant4/blob/HEAD/src/mcpl_geant4/cmake/include/MCPLGeant4/G4MCPLWriter.hh>`__
writes the particles entering chosen volumes of the geometry to a new MCPL file.
Both are described in detail in `the MCPL paper (section 3.1)
<https://mctools.github.io/mcpl/mcpl.pdf#nameddest=subsection.3.1>`__. This page
shows basic examples, and how to install them.

Users of the `simplebuild-dgcode
<https://mctools.github.io/simplebuild-dgcode>`__ framework have more powerful
MCPL hooks built in, described in `its own documentation
<https://mctools.github.io/simplebuild-dgcode/mcpl.html>`__.

.. _hooks_geant4-basic-usage-examples:

Basic usage examples
====================

.. _hooks_geant4-using-mcpl-files-as-simulation-input-via-g4mcplgenerator:

Using MCPL files as simulation input via G4MCPLGenerator
--------------------------------------------------------

``G4MCPLGenerator`` is a subclass of Geant4's ``G4VUserPrimaryGeneratorAction``,
and is activated like other such classes, with the name of the MCPL file given
to its constructor. When the file runs out of particles, it asks the
``G4RunManager`` to end the simulation, so to use the whole file, request a very
large number of events:

.. code:: cpp

   #include "MCPLGeant4/G4MCPLGenerator.hh"
   #include "G4RunManager.hh"
   #include <limits>

   //Not shown here: Code defining MyGeometry and
   //MyPhysicsList.

   int main( int argc, char** argv ) {

     G4RunManager runManager;
     G4RunManager& rm = runManager;
     rm.SetUserInitialization(new MyGeometry);
     rm.SetUserInitialization(new MyPhysicsList);
     rm.SetUserAction(
       new G4MCPLGenerator("myfile.mcpl") );
     rm.Initialize();
     rm.BeamOn(std::numeric_limits<G4int>::max());

     return 0;
   }

For advanced uses, a subclass of ``G4MCPLGenerator`` can skip particles, or
change them (for instance transform coordinates, shift times, or change
weights), by overriding one or two methods, as described in `the MCPL paper
(section 3.1)
<https://mctools.github.io/mcpl/mcpl.pdf#nameddest=subsection.3.1>`__.

Particles with PDG code 0, like the geantinos written by ``G4MCPLWriter``, are
skipped by default. To use them as geantinos instead, call
``SetPDGCodeZeroAsGeantino()`` or ``SetPDGCodeZeroAsChargedGeantino()`` before
the first event.

.. _hooks_geant4-creating-mcpl-files-from-simulations-via-g4mcplwriter:

Creating MCPL files from simulations via G4MCPLWriter
-----------------------------------------------------

``G4MCPLWriter`` is a subclass of Geant4's ``G4VSensitiveDetector``, and is
activated like other such classes. By default, it writes all particles entering
the volumes it is attached to into the MCPL file given to its constructor, and
ends their further simulation ("kills" them) to avoid counting them twice.
Particles are written with the PDG codes Geant4 gives them (0 for geantinos),
except optical photons, which are written as photons (22). Comments and other settings of the new file can be added as in this example
(``alogvol`` is a logical volume chosen by the user):

.. code:: cpp

   #include "MCPLGeant4/G4MCPLWriter.hh"

   //...

   //Provide output filename when creating
   //G4MCPLWriter instance:
   G4MCPLWriter * mcplwriter
     = new G4MCPLWriter("myoutput.mcpl");

   //Optional calls which add meta-data or change
   //flags:
   mcplwriter->AddComment("Some useful description");
   mcplwriter->AddData( ... );
   mcplwriter->EnableDoublePrecision();
   mcplwriter->EnablePolarisation();
   mcplwriter->EnableUniversalWeight(1.0);

   //Register with G4SDManager and on one or more
   //logical volumes to activate:
   auto sdm = G4SDManager::GetSDMpointer();
   sdm->AddNewDetector(mcplwriter);
   alogvol->SetSensitiveDetector(mcplwriter);

For advanced uses, a subclass of ``G4MCPLWriter`` can choose which particles are
captured and whether they are killed, and fill in the *userflags* of the
particles, by overriding the relevant methods, as described in `the MCPL paper
(section 3.1)
<https://mctools.github.io/mcpl/mcpl.pdf#nameddest=subsection.3.1>`__.

.. _hooks_geant4-integrating-mcpl-in-a-given-geant4-setup:

Integrating MCPL in a given Geant4 setup
========================================

The simplest way to build with these classes is to install MCPL and Geant4,
then ``pip install mcpl-geant4``, and follow the instructions and examples at
https://github.com/mctools/mcpl-geant4.
