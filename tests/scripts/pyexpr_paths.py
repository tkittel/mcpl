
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

# NEEDS: numpy
# Tests of paths through expressions and histograms which the other tests do
# not take: values with units raised to varying powers, numbers whose unit
# stays as written in canonical forms, constant variables after filters,
# filters which depend on fileidx through swaps and assignments, integers with
# units, histogram options written in unusual ways, equal scales of userdata,
# bar charts with too many values, and automatic bins which are not merged.

import random

import mcpldev as mcpl
import numpy as np
from mcpldev._histfill import _fill
from mcpldev._histstring import _canonical_hist, _parse_hist
from MCPLTestUtils.dirs import test_data_dir

misc_file = test_data_dir.joinpath('ref','miscphys.mcpl.gz')
ud_file = test_data_dir.joinpath('reffmt4','reffile_ud_scalars.mcpl')

def attempt( label, fct ):
    try:
        print(f'  {label}: {fct()}')
    except mcpl.MCPLError as e:
        print(f'  {label}: MCPLError: {e}')

def kept_values( edit, field ):
    """The values of the field of the particles which the edit keeps (with
    its changes)"""
    with mcpl.MCPLFile(misc_file,edit=edit) as f:
        return np.concatenate([ getattr(b,field) for b in f.particle_blocks ])

def test_expressions():
    print('Expressions:')
    #(units only to constant powers):
    attempt('x^ux > 0cm',lambda : mcpl.ParticleEdit('x^ux > 0cm')(mcpl.MCPLFile(misc_file).read_block()))
    #(constant variables after filters, scalars and vectors, keep their values):
    for edit, field, want in ( ( 'r = 1cm; x > 0cm; y = r', 'y', 1.0 ),
                               ( 'k = 3; x > 0cm; userflags = k', 'userflags', 3 ),
                               ( 'r = (1cm,2cm,5cm); x > 0cm; pos = r', 'z', 5.0 ) ):
        v = kept_values(edit,field)
        print(f'  {edit}: {len(v)} particles, all {field} == {want}: {bool(np.all(v == want))}')
    #(inactive(..) only around whole statements, with balanced parentheses):
    attempt('inactive(x > 0cm) and (y > 0cm)',
            lambda : mcpl.ParticleEdit('inactive(x > 0cm) and (y > 0cm)').expression)

def test_fileidx():
    #(whether the particles kept depend on their positions in the file,
    #through assignments with operators and swaps):
    print('Filters depending on fileidx:')
    for edit in ( 'r = fileidx; x += 1cm; r > 3',
                  'z = fileidx*1cm; swap(x,y); x > 0cm',
                  'x = fileidx*1cm; y = fileidx*1cm; swap(x,y); x > 0cm',
                  'x = fileidx*1cm; y = 2cm*fileidx; swap(x,y); z > 0cm' ):
        print(f'  {edit}: {mcpl.ParticleEdit(edit).filters_on_fileidx}')

def test_integer_units():
    #(integers of userdata with units are not plain integers for mod):
    print('Integers with units:')
    with mcpl.MCPLOutFile('intunits.mcpl',userdata_layout='n:int32:cm',allow_overwrite=True) as o:
        o.add_particles(x=np.zeros(3),y=0.0,z=0.0,ux=0.0,uy=0.0,uz=1.0,ekin=1.0,time=0.0,weight=1.0,
                        pdgcode=2112,userdata={ 'n' : np.arange(3) })
    with mcpl.MCPLFile('intunits.mcpl') as f:
        b = f.read_block()
    for edit in ( 'userdata.n > 0cm', 'mod(userdata.n,2) == 0', 'mod(userdata.n/cm,2) == 0' ):
        attempt(edit,lambda edit=edit : mcpl.ParticleEdit(edit)._apply(b)[0].tolist())

def test_canonical_numbers():
    #Numbers with all 17 digits keep their unit in the canonical form when the
    #value in another unit is not exactly the same, and canonical forms give
    #exactly the same values and are their own canonical forms:
    print('Canonical forms of numbers:')
    print(f'  {mcpl.ParticleValue("(x - 76878.41995896799mm)/cm").expression}')
    rng = random.Random(4321)
    b = mcpl.MCPLFile(misc_file).read_block()
    counts = { 'same unit' : 0, 'other unit' : 0 }
    bad = []
    for i in range(3000):
        u = rng.choice([ 'mm', 'cm', 'm', 'km', 'um', 'nm', 'Aa', 'meV', 'eV', 'keV', 'MeV' ])
        dim, base = ( 'x', 'cm' ) if u in ( 'mm', 'cm', 'm', 'km', 'um', 'nm', 'Aa' ) else ( 'ekin', 'MeV' )
        number = f'{rng.uniform(0.0001,99999)!r}{u}'
        text = f'({dim} - {number})/{base}'
        v = mcpl.ParticleValue(text)
        canon = v.expression
        counts['same unit' if f'{u})' in canon else 'other unit'] += 1
        again = mcpl.ParticleValue(canon)
        if again.expression != canon or not np.array_equal(v(b),again(b)):
            bad.append(f'{text} -> {canon}')
    print(f'  random numbers with 17 digits: {counts["same unit"]} keep their unit,'
          f' {counts["other unit"]} get another; {len(bad)} WRONG' + ( f', like {bad[:3]}' if bad else '' ))

def test_hist_strings():
    print('Histogram strings:')
    for h in ( 'x;maxpoints=0', 'x:y:z;maxpoints=abc', 'x:y:z;maxpoints=0',
               'x;;bins=10', 'x;display_by=pdgcode', 'x;display_by=userflags' ):
        attempt(h,lambda h=h : _canonical_hist(h))

def test_hist_fills():
    print('Histograms:')
    #(equal scales of userdata, whose units are known when it is read):
    for h in ( 'userdata.len:userdata.len;equal', 'userdata.len:userdata.e;equal' ):
        attempt(h,lambda h=h : type(mcpl.histogram(ud_file,h)).__name__)
    #(bar charts of at most 1000 different values):
    with mcpl.MCPLOutFile('manyvalues.mcpl',opt_userflags=True,allow_overwrite=True) as o:
        o.add_particles(x=np.zeros(1001),y=0.0,z=0.0,ux=0.0,uy=0.0,uz=1.0,ekin=1.0,time=0.0,
                        weight=1.0,pdgcode=2112,userflags=np.arange(1001,dtype=np.uint32))
    def bars( edit ):
        with mcpl.MCPLFile('manyvalues.mcpl',edit=edit) as f:
            return f'{len(mcpl.histogram(f,"userflags;bar").values)} values'
    for edit in ( 'userflags < 1000', None ):
        attempt(f'userflags;bar, edit {edit}',lambda edit=edit : bars(edit))
    #(automatic bins are merged unless there are many particles per bin, here
    #with as few bins as text plots in terminals use):
    for h, maxbins in ( ( 'x', 10 ), ( 'x:userflags', ( 10, 10 ) ) ):
        with mcpl.MCPLFile('manyvalues.mcpl') as f:
            res = _fill([ f ],_parse_hist(h),_maxbins=maxbins)
        print(f'  {h} with at most {maxbins} bins: {res._display_bins} bins shown')

def test_edits_of_unstored_fields():
    print('Edits of userflags and polarisation of files (not) storing them:')
    base = { 'x' : 0.0, 'y' : 0.0, 'z' : 0.0, 'ux' : 0.0, 'uy' : 0.0, 'uz' : 1.0,
             'ekin' : 1.0, 'time' : 0.0, 'weight' : 1.0, 'pdgcode' : 2112 }
    for edit in ( 'userflags=7', 'polx=0.5', 'ekin=2MeV' ):
        for opts in ( {}, { 'opt_userflags' : True, 'opt_polarisation' : True } ):
            def write( edit = edit, opts = opts ):
                with mcpl.MCPLOutFile('edited.mcpl',edit=edit,allow_overwrite=True,**opts) as o:
                    o.add_particles(**base)
                with mcpl.MCPLFile('edited.mcpl') as f:
                    b = f.read_block()
                    return f'userflags {b.userflags[0]}, polx {b.polx[0]}, ekin {b.ekin[0]}'
            attempt(f'{edit} {"with" if opts else "without"} them',write)

def test_overflow_errors():
    print('Overflow in functions (an error, without warnings of numpy):')
    for expr in ( 'exp(x/cm*1000)', 'hypot(x*1e200,y*1e200)', 'abs(pos*1e160)' ):
        attempt(expr,lambda expr=expr : kept_values(f'{expr} > 1cm' if 'exp' not in expr
                                                     else f'{expr} > 1','x').size)

def test_statsum_labels_and_limits():
    print('stat:sum values of the particles used, and limits:')
    import contextlib
    import io
    out = io.StringIO()
    statsum_file = test_data_dir.joinpath('ref','ref_statsum.mcpl.gz')
    with mcpl.MCPLFile(statsum_file,edit = 'mod(fileidx,2) == 0') as f, contextlib.redirect_stdout(out):
        mcpl.dump_stats(mcpl.collect_stats(f))
    print(''.join( f'  {line}\n' for line in out.getvalue().splitlines() if line.startswith('stat:sum') ),end='')
    for limit in ( float('inf'), float('nan'), -1 ):
        attempt(f'limit={limit}',lambda limit=limit : mcpl.MCPLFile(misc_file,limit = limit).nparticles)

def test_code_userdata_checks():
    print('Code of edits checked against the userdata layout of the file:')
    from mcpldev._expressions import _edit_code
    with mcpl.MCPLFile(ud_file) as f:
        layout = f.userdata_layout
    for edit in ( 'userdata.len > 1cm', 'userdata.len > 1', 'userdata.e // 2 > 0', 'x = userdata.e' ):
        attempt(edit,lambda edit=edit : f'{len(_edit_code("c",edit,layout).splitlines())} lines of C')

if __name__ == '__main__':
    test_expressions()
    test_fileidx()
    test_integer_units()
    test_canonical_numbers()
    test_hist_strings()
    test_hist_fills()
    test_edits_of_unstored_fields()
    test_statsum_labels_and_limits()
    test_code_userdata_checks()
    test_overflow_errors()
