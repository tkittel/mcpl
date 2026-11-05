
################################################################################
##                                                                            ##
##  This file is part of MCPL (see https://mctools.github.io/mcpl/)           ##
##                                                                            ##
##  Copyright 2015-2026 MCPL developers.                                      ##
##                                                                            ##
##  Licensed under the Apache License, Version 2.0 (the "License");           ##
##  you may not use this file except in compliance with the License.          ##
##  You may obtain a copy of the License at                                   ##
##                                                                            ##
##      http://www.apache.org/licenses/LICENSE-2.0                            ##
##                                                                            ##
##  Unless required by applicable law or agreed to in writing, software       ##
##  distributed under the License is distributed on an "AS IS" BASIS,         ##
##  WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.  ##
##  See the License for the specific language governing permissions and       ##
##  limitations under the License.                                            ##
##                                                                            ##
################################################################################

# For checking some file that must be kept completely synchronised.

def get_content( relpath ):
    from .dirs import reporoot
    print(f'    {relpath}')
    #(bytes, so binary files can be compared as well)
    return reporoot.joinpath(relpath).read_bytes()

def check_same( reffile, *otherfiles ):
    assert len(otherfiles) > 0
    print('  Checking for same contents:')
    ref = get_content( reffile )
    for o in otherfiles:
        if get_content(o) != ref:
            print()
            raise SystemExit(f'ERROR: Content of {o} and {reffile} differs')

def main():
    #check_same( 'README.md',
    #            'mcpl_metapkg/README.md' )

    check_same( 'mcpl_core/README.md',
                'mcpl_core/empty_pypkg/README.md' )

    check_same( 'LICENSE',
                'mcpl_core/LICENSE',
                'mcpl_core/empty_pypkg/LICENSE',
                'mcpl_python/LICENSE',
                'mcpl_metapkg/LICENSE',
                'mcpl_extra/LICENSE',
               )

    check_same( 'mcpl_core/cmake/modules/mctools_utils.cmake',
                'mcpl_extra/cmake/modules/mctools_utils.cmake' )

    for e in ['filter','read','userdata','write']:
        check_same(f'examples/example_{e}mcpl.c',
                   f'tests/src/app_examples/example_{e}mcpl.h')
    check_same('examples/example_cppmcpl.cc',
               'tests/src/app_cppexamples/example_cppmcpl.hh')

    #The tests only use files under tests/, so examples used by them are
    #kept as copies there:
    check_same( 'examples/example.mcpl',
                'tests/data/example.mcpl' )
    for e in ['edit','filter','read','userdata','write']:
        check_same(f'examples/pyexample_{e}mcpl',
                   f'tests/data/pyexamples/pyexample_{e}mcpl')
    #(the outputs on the MCNP page of the website, checked by a private test):
    for e in ['ssw2mcpl','mcpltool','mcpl2ssw','mcpl2ssw_s4']:
        check_same(f'doc/source/ssw_outputs/{e}.txt',
                   f'tests/data/sswoutputs/{e}.txt')

if __name__=='__main__':
    main()
