Outputs of ssw2mcpl, mcpl2ssw, and mcpltool shown on the MCNP page (hooks_mcnp).
They can not be generated when the website is built, since the SSW files used
can not be in this repository. The test docs_sswoutputs of the private tests
(run by the extra.yml workflow) checks that they are still what the commands
give, and describes how to update them. The copies in tests/data/sswoutputs
are kept identical by "mcpldevtool check".
