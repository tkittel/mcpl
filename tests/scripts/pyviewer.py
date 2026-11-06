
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

# Test the core of the viewer without a display: the views and their figures
# (which must be identical to those of mcpltool -S and of the histograms), the
# fields with their checks, completions, and history, the commands, writing
# files, the align helper, and the terminal viewer on a screen in
# memory.

import copy
import pathlib
import runpy
import shlex
import shutil
import subprocess
import sys
import threading

import mcpldev as mcpl
from mcpldev import _termviewer as tv
from mcpldev import _viewer_ui as ui
from mcpldev._figures import Figure
from mcpldev._histfigures import figure
from mcpldev._histfill import _fill
from mcpldev._histstring import _parse_hist
from mcpldev._plotbackend_test import describe
from mcpldev._plotbackend_text import AsciiBackend
from mcpldev._reader import MCPLFile
from mcpldev._termviewercurses import TermViewerCurses, _ansi_segments
from mcpldev._viewer import Viewer
from mcpldev._viewer_output import edited_blocks, write
from MCPLTestUtils.common import rounded_numbers
from MCPLTestUtils.dirs import test_data_dir
from MCPLTestUtils.plots import hist_figure

shutil.copy( test_data_dir / 'example.mcpl', 'example.mcpl' )
ex = 'example.mcpl'

def same( a, b ):
    return describe([a]) == describe([b])

#The added plots of test_figures:
_plots = [ 'ekin/MeV;logx=1;display_by=pdgcode', 'x/cm : y/cm;bins=10', 'wavelength;logy=1' ]

def test_figures():
    for skip, limit, edit in ( (0,None,None),
                               (0,None,'pdgcode == neutron'),
                               (100,500,'ekin > 1MeV; z += 1m'),
                               (0,None,'mod(fileidx,3) == 0; weight *= 2'),
                               (0,None,'rotate_y(90deg); x > 0cm') ):
        v = Viewer(ex,skip=skip,limit=limit,edit=edit,state={'custom':_plots})
        v.multi_overview = True#(as in the window)
        v.start()
        v.wait()
        keys = [ k for k, _ in v.views ]
        figs = { k : v.figure(i) for i, k in enumerate(keys) }
        #Each plot is as with mcpltool -H (with the edit expression as
        #title), and the overviews have the plots of their groups:
        src = MCPLFile(ex,skip=skip,limit=limit,edit=edit)
        ok, failed = True, []
        #(the plots of the groups depend on the file, e.g. the particle type
        #of the correlations, see PlotGroups.setting):
        for p in dict.fromkeys( [ p for p, _, _ in v._groups.cards() ] + _plots ):
            try:
                h = _fill(src,_parse_hist(p))
            except mcpl.MCPLError as e:
                failed.append( ( p, str(e) ) )
                ok &= str(e) in str(describe([figs[v._view_key(p)]]))
                continue
            ok &= same(figs[v._view_key(p)],figure(h))
        ov = figs['overview:spectra']
        ok &= [ describe([Figure(panels=[pn])]).split('\n',1)[1]
                for pn in ov.panels ] == [
                    describe([Figure(panels=[ figs[k].panels[0] ])]).split('\n',1)[1]
                    .replace(f"Panel {figs[k].panels[0].title!r}","Panel None",1)
                    for k in v.overview_keys('overview:spectra') ]
        print(f'skip={skip} limit={limit} edit={edit!r}:')
        print(f'   {v.status_lines()[0]}')
        print(f'   {len(v.views)} views, same figures as mcpltool -H: {ok}')
        for p, e in failed:
            print(f'   plot {p!r} shows: {e}')
        assert ok
        v.stop()

def test_groups():
    import shlex

    from mcpldev._viewer import _auto_title
    from mcpldev._viewer_groups import PlotGroups
    from mcpldev._viewer_stdviews import _default_groups, _groups, _plot_item
    assert all( k in _groups for k in _default_groups )
    #All plots of all groups work, and plots whose title follows from their
    #expressions have no title of their own (so it follows changes of the
    #expressions, see _viewer._auto_title):
    g = PlotGroups()
    g.use(list(_groups))
    for key, ( title, items, opts ) in _groups.items():
        plots = [ _plot_item(i) for i in items ]
        assert len({ p for p, _ in plots }) == len(plots)
        for p, t in plots:
            assert t is None or _auto_title(p) is None, ( f'{key}: the plot {p!r} has the title'
                                                         f' {t!r}, but gets one from its expression' )
        ov = dict(g.overviews())[key]
        for p in ov.plots:
            assert Viewer(ex).check('plot',p)[0], p
            mcpl.histogram(ex,p)
        print(f'group {key}: {title}, {len(ov.plots)} plots in {ov.nrows}x{ov.ncols}'
              f'{" (correlation plot)" if ov.correlation_plot else ""}{" (folded)" if opts.get("folded") else ""}')
    print('default groups:', ', '.join(_default_groups))
    v = Viewer(ex,state={'groups':['beamz'],'custom':['x;bins=5']})
    v.multi_overview = True
    print('groups beamz:', v.field_text('groups'), v.groups, [ k for k, _ in v.views ][:2],
          '| state:', v.state(), '| command:', v.commands()['view'])
    #(a plot of a standard group is copied into the custom group when it is
    #changed, with its title, and is not removed; custom plots are):
    print('changed:', v.change_plot('x : y','x/mm : y/mm'), v.current_key,
          v.plot_info(v.current_key)['name'], v.plot_info(v.current_key)['group'],
          '| still there:', 'plot:x : y' in dict(v.views), '| state:', v.state())
    print('removing a standard plot:', v.change_plot('x : y',''))
    print('removing a custom plot:', v.change_plot('x/mm : y/mm',''), v._groups.custom)
    #(also when the changed plot is in another group, or among the custom
    #plots, which shows a copy of it, keeping the other settings):
    v.set('groups','spectra,fields')
    print('changed to a plot of another group:', v.change_plot('ekin;logy','ekin'),
          v.current_key, v.plot_info(v.current_key)['group'], v._groups.custom)
    print('again, a setting:', v.change_plot('plot:x','x;bins=20'), v.current_key, v._groups.custom)
    print('the custom one:', v.change_plot('custom:ekin','ekin;logy'), v.current_key, v._groups.custom,
          '| state:', v.state())
    print('check:', v.check('groups','beam'), v.check('groups',''), v.check('groups','3d'),
          v.check('groups','spectra, 3d'))
    print('completions:', v.complete('groups','beam'), v.complete('groups','spectra,be'),
          '| hint:', v.hint('groups','beamx'), v.hint('groups','spectra,beamx'))
    print('switched:', v.set('groups','beamx,correlations'), v.groups, [ k for k, _ in v.views ][:2],
          'custom plot kept:', v._s.plots[-1], '| state:', v.state())
    print('group shown:', v.show_group('3d'), v.groups, 'again:', v.show_group('3d'),
          '| hidden:', v.show_group('beamx',False), v.groups, '| state:', v.state())
    #(the state is the argument after -w):
    w = Viewer(ex,state=shlex.split(v.commands()['view'])[2])
    print('opened with the command: same state:', w.state() == v.state())
    #(a state given as a dict, as in the Python API):
    w = Viewer(ex,state=v.state())
    print('opened with the state as a dict: same state:', w.state() == v.state())
    #Custom plots are kept in their canonical forms (also in the state), and
    #have no titles of their own (the standard plots have theirs):
    t = Viewer(ex)
    t.set('plot','hypot(x,y)/cm;logy')
    t.set('plot','uz;bins=20')
    print('custom plots:', t._groups.custom)
    t.change_plot('hypot(x,y)/cm;logy','hypot( x, y )/mm')
    print('info of a changed custom plot:', t.plot_info('custom:hypot(x,y)/mm'))
    print('info of a standard plot:', t.plot_info('plot:polx'))
    print('moved:', t.move_to('uz;bins=20',0), t._groups.custom, '| a standard plot:',
          t.move_to('polx',0))
    st = t.state()
    print('state:', st)
    print('opened with it: same state:', Viewer(ex,state=st).state() == st)
    for bad in ( "{'custom':[{'plot':'x','title':'A'}]}", "{'custom':[3]}", "{'custom':{}}",
                 "{'groups':'nope'}", "{'groups':3}", "{'groups':['fields','nope']}" ):
        try:
            Viewer(ex,state=bad)
        except mcpl.MCPLError as e:
            print(f'state {bad!r}: {e}')

def test_state():
    import json
    import shlex
    v = Viewer(ex)
    v.multi_overview = True
    print('state at the start:', v.state(), '| command:', v.commands()['view'])
    v.set('plot','hypot(x,y)/cm')
    v.set('plot','uz;bins=20')
    print('move up:', v.move(-1), 'again:', v.move(-1), 'down:', v.move(1), '| current:', v.current_key,
          v._groups.custom)
    v.select(0)
    print('move the overview:', v.move(1))
    v.select_key('plot:x')
    print('move a standard plot:', v.move(1))
    v.change_plot('ekin;logy','ekin/keV;logy=1')
    v.change_plot('hypot(x,y)/cm','')
    v.set('edit','pdgcode != gamma')
    v.set('limit','500')
    print('state:', v.state())
    print('state:', v.state())
    cmd = v.commands()['view']
    print('command:', cmd)
    args = shlex.split(cmd)
    w = Viewer(ex,state=args[2],edit=args[5],limit=500)
    w.multi_overview = True
    print('opened with the command: same state:', w.state() == v.state(),
          '| current:', w.views[w.current][0])
    fn = 'example_viewer.json'
    print('suggested state file:', v.suggested_state_filename())
    print('save:', v.try_save_state(fn))
    print('save again:', v.try_save_state(fn))
    print('  to overwrite:', v.file_to_overwrite('state',fn))
    print('  allowed to overwrite:', v.try_save_state(fn,allow_overwrite = True))
    print('suggested state file now:', v.suggested_state_filename())
    print('saved:', json.loads(pathlib.Path(fn).read_text()) == v.state())
    w = Viewer(ex,state=fn)
    w.multi_overview = True
    print('opened from the file: same state:', w.state() == v.state())
    w = Viewer(ex,state=fn,limit=7)
    print('arguments after the state:', w.field_text('limit'))
    d = Viewer(ex,dry_run=True)
    print('dry run:', d.try_save_state('dry.json'), pathlib.Path('dry.json').exists())
    for view in ( 'x', ' x ', 'overview', 'overview:fields', 'pdgcode;bar = auto ; logy=auto' ):
        w = Viewer(ex,state={'view':view})
        w.multi_overview = True
        print(f'view {view!r}:', w.views[w.current][0])
    for bad in ( "{'foo':1}", '{"limit":"a"}', "{bad", "[1]", "nope.json", 'nope', 'overview:nope' ):
        try:
            Viewer(ex,state=bad)
            print(f'state {bad!r}: no error')
        except mcpl.MCPLError as e:
            print(f'state {bad!r}: {e}')

def test_state_of_correlation_cells():
    #The plots of the correlation group depend on the most common particle
    #type found while reading, which the state keeps for a cell shown:
    v = Viewer(ex,state={'groups':['correlations']})
    v.multi_overview = True
    v.start()
    v.wait()
    cell = next( k for k, _ in v.views if ' : ' in k )
    v.select_key(cell)
    print('correlation cell:', cell, '| state:', v.state())
    w = Viewer(ex,state=v.state())
    w.multi_overview = True
    print('opened again, current:', w.views[w.current][0])
    v.stop()


def test_fields():
    v = Viewer(ex)
    print('views:', ', '.join( k for k, _ in v.views ))
    for field, text in ( ('skip','10'), ('skip','x'), ('limit','all'),
                         ('limit','-5'), ('limit',' 1e6 '), ('limit','2.5e3'),
                         ('limit','1.5'), ('limit','1e400'), ('limit','nan'),
                         ('edit','pdgcode == neutron'),
                         ('edit','x > 1'), ('edit','x > 0 && y > 0'),
                         ('edit','z += 1cm;weight *= 0.5'), ('edit','x = 2'),
                         ('edit','fileidx = 1'), ('plot','ekin/MeV;logx=1'),
                         ('plot','ekin'), ('plot','ekin/MeV;print=1'),
                         ('plot',''), ('plot','x/cm : y/cm;range=1:2') ):
        print(f'check({field!r},{text!r}): {v.check(field,text)}')
    for field, text, cursor in ( ('edit','pdgcode == neu',None),
                                 ('edit','ek',None), ('edit','sq',None),
                                 ('edit','rot',None), ('plot','ekin/MeV;lo',None),
                                 ('plot','hyp',None), ('skip','1',None) ):
        print(f'complete({field!r},{text!r}): {v.complete(field,text,cursor)}')
    for text, cursor in ( ('ekin > 1MeV',2), ('pdgcode == gamma',None), ('x',None),
                          ('1 + 2',None) ):
        print(f'hint({text!r},{cursor}): {v.hint("edit",text,cursor)}')
    for field, typed in ( ('plot',''), ('plot','ek'), ('plot','ekin/MeV'), ('skip','x') ):
        e = tv.TermViewerLineEditor(v,field)
        for c in typed:
            e.key(c)
        print(f'hint line while editing {field} with {typed!r}:', ui.hint_line(e))
    #Choosing a completion with Up and Down, and inserting it:
    e = tv.TermViewerLineEditor(v,'plot')
    for k in ['e','Tab','Down','Down']:
        e.key(k)
    print('completions of "e":', [ n for n, _ in e.choices ], 'chosen:', e.choices[e.selected][0],
          '| list line:', ui.hint_line(e)[0], '| popup line:', ui.hint_line(e,popup=True)[0])
    print('Enter inserts it:', e.key('Enter'), repr(e.text), 'completions left:', e.choices)
    for k in ['Backspace','Backspace','Tab','Up']:
        e.key(k)
    print('Up from the first wraps to:', e.choices[e.selected][0], end=' ')
    print('| Esc closes without inserting:', e.key('Esc'), repr(e.text), e.choices)
    print('unknown view:', end=' ')
    try:
        Viewer(ex,state={'view':'foo'})
    except mcpl.MCPLError as e:
        print(e)
    try:
        Viewer(ex,edit='x > 1')
    except mcpl.MCPLError as e:
        print('invalid edit:', e)

def test_reading():
    v = Viewer(ex,state={'custom':['time/ms;logx=1'],'view':'ekin'})
    print('view shown first:', v.views[v.current])
    v.start()
    v.wait()
    print(v.status_lines())
    for field, text in ( ('edit','pdgcode == gamma'), ('skip','1000'), ('limit','3'),
                         ('edit','x > 1km'), ('edit',''), ('skip','0'), ('limit','') ):
        ok, _ = v.set(field,text)
        v.wait()
        print(f'set({field!r},{text!r}): {ok}, {v.status_lines()}')
    v.set('plot','ekin/MeV')
    v.set('plot','time/ms;logx=1')#(already there, so it is shown)
    print('views after adding plots:', [ k for k, _ in v.views ][-2:], 'current:',
          v.views[v.current][0])
    v.set('limit','1e3')
    print('limit 1e3:', v.field_text('limit'), v.commands()['view'])
    v.set('limit','')
    print('history of edit:', v.history('edit'))
    for k, c in v.commands().items():
        print(f'command {k}: {c}')
    v.select(0)
    print('commands of the overview:', v.commands())
    #Texts written differently are compared normalised:
    w = Viewer(ex,edit='pdgcode == neutron',state={'custom':['ekin/MeV;logx=1;bins=50']})
    g = w._rs.generation
    print('same edit, written differently:', w.set('edit','pdgcode==neutron'),
          'restarted:', w._rs.generation != g, repr(w.field_text('edit')))
    print('limit 1e3 then 1000:', w.set('limit','1e3'), w.set('limit','1000'),
          'restarts:', w._rs.generation - g)
    print('same plot, written differently:', w.set('plot','ekin / MeV ; bins=50;logx=1'),
          'plots:', w._s.plots, 'current:', w.views[w.current][0])
    print('changed to the same plot:', w.change_plot('ekin/MeV;logx=1;bins=50','ekin/MeV ;bins=50; logx=1'),
          'plots:', w._s.plots)
    #Changing and removing added plots:
    print('unchanged:', v.change_plot('ekin/MeV',' ekin/MeV '), [ k for k, _ in v.views ][-2:],
          'current:', v.views[v.current][0])
    print('change to keV:', v.change_plot('ekin/MeV','ekin/keV'), [ k for k, _ in v.views ][-2:],
          'current:', v.views[v.current][0])
    print('change to an existing plot:', v.change_plot('ekin/keV','time/ms;logx=1'),
          [ k for k, _ in v.views ][-2:])
    print('invalid change:', v.change_plot('time/ms;logx=1','foo'))
    print('unknown plot:', v.change_plot('nope','ekin'))
    print('remove:', v.change_plot('time/ms;logx=1',''), [ k for k, _ in v.views ][-1:],
          'current:', v.views[v.current][0])
    v.stop()

def test_reading_nothing_or_the_same():
    #Without particles left, nothing is found (e.g. no particle types), and
    #another skip and limit with the same particles keeps the plots done:
    v = Viewer(ex)
    v.start()
    v.wait()
    print('types found:', len(v.found['types']))
    v.set('edit','x > 1km')
    v.wait()
    print('types found without particles:', v.found['types'])
    v.set('edit','')
    v.wait()
    done = v._rs.done
    v.set('limit','100000')#(more than in the file)
    v.wait()
    print('same particles with a larger limit, plots kept:', v._rs.done is done)
    v.stop()


def test_align():
    #The align helper: edits turning the mean direction of the particles into
    #a direction (keeping another axis in its plane with it, around a pivot)
    #and moving the mean position to a point, which give that result when
    #applied (weighted means, after the edit already used):
    import numpy as np
    from mcpldev import _guiviewer_align as al
    rng = np.random.default_rng(7)
    n = 3000
    d = rng.normal((0.3,-0.2,1.0),0.05,(n,3))
    d /= np.linalg.norm(d,axis=1)[:,None]
    with mcpl.MCPLOutFile('tilted.mcpl') as o:
        o.add_particles(x=rng.normal(2,1,n),y=rng.normal(-1,1,n),z=rng.normal(5,1,n),
                        direction=d,ekin=1.0,weight=rng.uniform(0.5,1.5,n),
                        pdgcode=np.where(rng.random(n) < 0.8,2112,22))
    def means( v, edit = None ):
        if edit:
            v = Viewer(v.filename,edit=f'{v.field_text("edit")};{edit}')
        s = al.GUIViewerAlignStats()
        for b in edited_blocks(*v.particles()):
            s.add(b)
        return s
    def fmt( a ):
        return '(' + ', '.join( f'{x:.6f}' if abs(x) > 1e-9 else '0' for x in a ) + ')'
    v = Viewer('tilted.mcpl',edit='pdgcode == neutron; x += 1cm')
    s = means(v)
    print(f'align: {s.n} particles, position {fmt(s.mean_pos)},'
          f' direction {fmt(s.mean_dir)}, spread {s.spread_deg:.3f} deg')
    for target, keep, pivot, centre, coords in (
            ( (0,0,1), None, 'mean', None, 'xyz' ),
            ( (0,0,1), (0,1,0), 'mean', None, 'xyz' ),
            ( (1,1,0), (0,0,1), (0,0,0), None, 'xyz' ),
            ( (0,0,-1), None, (1,2,3), (0,0,0), 'xy' ),
            ( None, None, 'mean', (10,0,0), 'xyz' ),
            ( al.parse_vector('(-1,0,0)','direction'), al.parse_vector('(0,1,0)','axis'), 'mean',
              (0,0,0), 'xyz' ) ):
        edit, pos, mdir = al.align_edit(s,target,keep,pivot,centre,coords)
        after = means(v,edit)
        ok = np.allclose(after.mean_pos,pos,atol=1e-9) and np.allclose(after.mean_dir,mdir,atol=1e-12)
        if target is not None:
            t = np.asarray(target,dtype=float) / np.linalg.norm(target)
            ok = ok and np.allclose(mdir,t,atol=1e-12)
        print(f'align {target} keeping {keep} around {pivot}, to {centre} in {coords}:'
              f' {rounded_numbers(edit)}, position {fmt(pos)}, direction {fmt(mdir)},'
              f' as applied: {ok}')
    #(the kept axis stays in the plane of itself and the target, on its side):
    edit, _, _ = al.align_edit(s,(0,0,1),(0,1,0))
    k = means(Viewer('tilted.mcpl',edit='dir = (0,1,0);' + edit)).mean_dir
    print('kept axis after:', fmt(k), '| in the plane of y and z:', abs(k[0]) < 1e-12 and k[1] > 0)
    for args in ( ( (0,0,1), (0.3,-0.2,1.0) ), ( (0,0,1), (0,0,2) ), ( None, None ),
                  ( (0,0,0), None ) ):
        try:
            al.align_edit(s,*args)
            print(f'align {args}: no error')
        except mcpl.MCPLError as e:
            print(f'align {args}: {e}')
    for text in ( '+y', '(0,0,1m)', '(1,2,3)', '1, 2, 3', '(1,2)', 'z', '(1,2,3)cm' ):
        try:
            print(f'vector {text!r}: {al.parse_vector(text,"point","cm").tolist()}')
        except mcpl.MCPLError as e:
            print(f'vector {text!r}: {e}')
    print('numbers:', [ al.number(x) for x in ( 1.0, -0.0, 1e-17, 0.1, 1/3, 1 + 1e-16, 2.5e-7 ) ])
    pathlib.Path('tilted.mcpl').unlink()

def test_edit_lines():
    #The statements switched off in the Composer are only kept in the
    #saved state (as inactive(..), if their syntax is valid), not in the
    #field and the commands:
    v = Viewer(ex,state={'edit':'pdgcode == neutron; inactive(z += 1m); x > 0cm'})
    print('field:', repr(v.field_text('edit')), '| lines:', v.edit_lines)
    print('state:', v.state()['edit'], '| command:', v.commands()['extract'])
    #(a new text of the field keeps the inactive statements at their places):
    v.set('edit','pdgcode == gamma')
    print('after a new text:', v.edit_lines, '| state:', v.state()['edit'])
    print('set_edit_lines:', v.set_edit_lines([ ( 'x > 0cm', True ), ( 'y +', False ),
                                                ( 'swap(x,y)', False ), ( 'z += 1cm', True ) ]))
    print('field:', repr(v.field_text('edit')), '| state:', v.state()['edit'])
    print('with an error in an active line:', v.set_edit_lines([ ( 'x >', True ) ]),
          '| lines kept:', v.edit_lines)
    w = Viewer(ex,state=v.state())
    print('reopened:', w.edit_lines == [ l for l in v.edit_lines if l[0] != 'y +' ])
    #(a line can have several statements, which count as one line, and which
    #are saved one by one when the line is switched off):
    print('a line with two statements:', v.set_edit_lines([ ( 'x > 0cm; y > 0cm', True ),
                                                             ( 'z += 1cm; x < 1m', False ) ]),
          v.edit_lines, '| state:', v.state()['edit'])
    v.start()
    v.wait()
    print('counts of the lines:', v.edit_line_counts(), '| status:', v.counts_text())
    v.stop()

def test_write():
    v = Viewer(ex,edit='pdgcode == neutron; z += 1m',dry_run=True)
    print('suggested name:', v.suggested_filename())
    print('dry run:', write(*v.write_arguments()))
    print('files after the dry run:', sorted( p.name for p in pathlib.Path('.').glob('example_selected*') ))
    v = Viewer(ex,edit='pdgcode == neutron; z += 1m')
    print('written:', write(*v.write_arguments()).splitlines()[-1])
    print('next suggested name:', v.suggested_filename())
    pathlib.Path('example_selected2.mcpl').write_bytes(b'')
    print('next suggested name:', v.suggested_filename())
    for name in ( 'example_selected.mcpl', 'example_selected.mcpl.gz', ex ):
        print(f'to overwrite with {name}:', v.file_to_overwrite('write',name))
        print('  try_write:', v.try_write(name))
    print('to overwrite with new.mcpl.gz:', v.file_to_overwrite('write','new.mcpl.gz'))
    print('allowed to overwrite:', v.try_write('example_selected.mcpl',allow_overwrite = True))
    print('allowed to overwrite the file viewed:', v.try_write(ex,allow_overwrite = True))
    with mcpl.MCPLFile('example_selected.mcpl') as f:
        print(f'written file: {f.nparticles} particles, comments: {f.comments[-1]!r}')
    #The terminal viewer asks before overwriting (y writes, other keys
    #continue the editing):
    kv = tv.TermViewerLogic(v)
    kv.editor = tv.editor_for(v,'write')
    kv.editor.text = 'example_selected.mcpl'
    for k in ( 'Enter', 'n', 'Enter', 'y' ):
        kv.editor_key(k)
        print(f'  key {k}: {kv.message!r}, editing: {kv.editor is not None}')
    print(ui.closing_text(v))
    print('without an edit:')
    print(ui.closing_text(Viewer(ex,limit=100)))

class FakeScreen:
    """A screen in memory, with the keys to give (WAIT waits for the reading,
    and functions are called between keys)"""
    colors = True
    def __init__( self, keys, h = 44, w = 110 ):
        self.h, self.w, self.keys = h, w, list(keys)
        self.clear()
    def size( self ):
        return ( self.h, self.w )
    def clear( self ):
        self.grid = [ [' '] * self.w for _ in range(self.h) ]
    def put( self, y, x, text, style = 'normal' ):
        if 0 <= y < self.h:
            for i, c in enumerate(text):
                if 0 <= x + i < self.w:
                    self.grid[y][x+i] = c
    def refresh( self ):
        pass
    def getkey( self ):
        self.last = self.text()
        self.frames = getattr(self,'frames',[]) + [ self.last ]
        while self.keys:
            k = self.keys.pop(0)
            if callable(k):
                k()
                continue
            if k == 'WAIT':
                self.viewer.wait()
                return None
            if k == 'Ctrl-C':
                raise KeyboardInterrupt
            return k
        #(Esc ends the editing of a field, if any, and q quits):
        self.ending = not getattr(self,'ending',False)
        return 'Esc' if self.ending else 'q'
    def text( self ):
        return '\n'.join( ''.join(r).rstrip() for r in self.grid ).rstrip()

def test_terminal():
    def run( keys, show = True, backend = None, window = None, **kw ):
        v = Viewer(ex,**kw)
        s = FakeScreen(keys)
        s.viewer = v
        t = TermViewerCurses(v,s,backend)
        if window is not None:
            t.open_window = window
        t.run()
        print(f'==> keys {[ k.__name__ if callable(k) else k for k in keys ]}:')
        if show:
            for line in s.text().splitlines():
                print(f'   | {line}')
        return v, t
    run(['WAIT','e'] + list('pdgcode == neu') + ['Tab','Enter','WAIT','Down','Down','Down','WAIT'])
    v, _ = run(['WAIT','e'] + list('x = 2') + ['WAIT'])
    #(the numbers of the plot shown above, to see what differs if the
    #drawing does):
    print(describe([ v.figure(key = v.current_key) ]))
    v, _ = run(['WAIT','a'] + list('hypot(x,y)/cm;lo') + ['Tab'] + list('y=1') + ['Enter','WAIT'],
               show = False)
    print('   views:', [ k for k, _ in v.views ][-1], 'current:', v.views[v.current][0])
    #Enter on an added plot changes it (and an empty text removes it):
    v, _ = run(['WAIT','a'] + list('ekin/MeV') + ['Enter','WAIT','Enter']
               + ['Backspace'] * 3 + list('keV') + ['Enter','WAIT'],show=False)
    print('   changed with Enter:', [ k for k, _ in v.views ][-1], 'current:', v.views[v.current][0])
    v, _ = run(['WAIT','a'] + list('ekin/MeV') + ['Enter','WAIT','Enter','Enter','WAIT'],show=False)
    print('   Enter twice keeps the plot:', [ k for k, _ in v.views ][-1], 'current:', v.views[v.current][0])
    w = Viewer(ex,state={'custom':['ekin/MeV'],'view':'ekin/MeV'})
    e = tv.editor_for(w,'change')
    print('   Enter on an added plot, editing:', repr(e.text), '| hint line when emptied:', end=' ')
    for _ in e.text:
        e.key('Backspace')
    print(ui.hint_line(e), e.ok)
    v, _ = run(['WAIT','a'] + list('ekin/MeV') + ['Enter','WAIT','Enter']
               + ['Backspace'] * 8 + ['Enter','WAIT'],show=False)
    print('   removed with an empty text:', [ k for k, _ in v.views ][-1], 'current:', v.views[v.current][0])
    print('   Enter on another view, editing:', tv.editor_for(Viewer(ex),'change') is not None)
    run(['WAIT','h'],show=False)
    #Moving the shown plot (Up and Down with Shift, Ctrl, Alt, ...):
    v, _ = run(['WAIT','Down','Down','MoveUp','WAIT'],show=False)
    print('   moved up:', v._s.plots[:3], 'current:', v.views[v.current][0])
    #o shows the plot, and g the viewer in the same state, in a GUI window
    #(here with a function which only notes what is shown, so no window is
    #opened in tests):
    shown = []
    def window( action, what ):
        shown.append( ( action, what ) )
    v, t = run(['WAIT','Down','o','g','WAIT'],show=False,window=window)
    print('   o shows the plot in a window:', shown[0][0], shown[0][1].panels[0].xlabel,
          '| the plot shown:', v.views[v.current][0])
    print('   g opens the GUI viewer:', shown[1][0], shown[1][1] is v,
          '| messages:', [ ln.strip() for f in t.s.frames for ln in f.splitlines()
                           if 'GUI viewer is opened' in ln ][-1:])
    def fail( action, what ):
        raise mcpl.MCPLError('Plots can not be shown in a window here (is there no display?).')
    _, t = run(['WAIT','O'],show=False,window=fail)
    print('   without a display:', next( ln.strip() for f in t.s.frames for ln in f.splitlines()
                                            if 'Not shown' in ln ))
    #l and k toggle the options logy and logx of the shown plot (from the
    #scale shown, also for auto), in its histogram string:
    v, t = run(['WAIT','l','WAIT','k','Down','WAIT','K','WAIT'],show=False)
    print('   l and k:', [ k for k, _ in v.views ][:3])
    print('   the figure:', 'logx' if v.figure().panels[0].logx else 'linear x')
    #(the reading of the changed plot is held until k is pressed):
    from mcpldev._viewer_reading import _Computation
    add2, release = _Computation.add2, threading.Event()
    def held( self, b ):
        release.wait()
        add2(self,b)
    def hold():
        _Computation.add2 = held
    def unhold():
        release.set()
        _Computation.add2 = add2
    v, t = run(['WAIT',hold,'l','k',unhold,'WAIT'],show=False)
    print('   k before the changed plot is drawn:', next( ln.strip() for f in t.s.frames
                                                          for ln in f.splitlines() if 'not drawn' in ln ))
    #c shows a menu of the collections of plots (Up and Down choose one, which
    #Enter applies; the keys work with Shift too):
    e = tv.editor_for(v,'groups')
    e.key('Down')
    e.key('Down')
    print('   c shows the collections:', [ n for n, _ in e.choices ],
          'chosen:', e.choices[e.selected][0], '| key hint:', ui.hint_line(e,popup=True)[0])
    v, t = run(['WAIT','C','Down','Down','WAIT'],show=False)
    print('   the menu on the screen:', [ ln.strip() for ln in t.s.frames[-2].splitlines()
                                          if 'beamy' in ln or 'Up/Down' in ln ])
    v, _ = run(['WAIT','c','Down','Down','Enter','WAIT'],show=False)
    print('   c changes the groups:', v.field_text('groups'), v.views[v.current][0])
    v, _ = run(['WAIT','c','Down','Esc','WAIT'],show=False)
    print('   Esc keeps the groups:', v.field_text('groups'))
    before = set(pathlib.Path('.').glob('*.json'))
    run(['WAIT','v','Enter','WAIT'],show=False)
    print('   v saves the state in:', sorted( str(f) for f in set(pathlib.Path('.').glob('*.json')) - before ))
    v, _ = run(['WAIT','s','1','2','Esc','i','5','0','Enter','WAIT','e','Up','Esc'],show=False)
    print('   skip, limit:', repr(v.field_text('skip')), repr(v.field_text('limit')),
          v.status_lines()[0])
    v, _ = run(['WAIT',('Mouse',2,3,True),'WAIT'],show=False)
    print('   view after clicking on line 3:', v.views[v.current][0])
    v, _ = run(['WAIT','e','x','Ctrl-C','e','y'],show=False)
    print('   Ctrl-C quits like q, while editing a field:', repr(v.field_text('edit')),
          'running:', v._thread is not None and v._thread.is_alive())
    #The completions in a popup above the field:
    v, t = run(['WAIT','a','e','Tab','Down'],show=False)
    lines = next( f for f in t.s.frames[::-1] if '\u2510' in f ).splitlines()
    y0 = next( i for i, line in enumerate(lines) if '\u2510' in line and '\u250c' in line )
    x0, x1 = lines[y0].index('\u250c'), lines[y0].index('\u2510')
    print('   popup of the completions:')
    for line in lines[y0:]:
        print('   |', line[x0:x1+1])
        if line[x0:x0+1] == '\u2514':
            break
    #With the ascii backend, only ASCII characters are shown:
    v, t = run(['WAIT','e'] + list('pdgcode == neu') + ['WAIT'],show=False,
               backend=AsciiBackend(),state={'view':'pdgcode;bar;logy=auto'})
    text = t.s.last
    print('   ascii backend, only ASCII characters:', text.isascii(),
          '| selected view:', [ ln.strip() for ln in text.splitlines() if ln.startswith('>') ][:1])
    print('ANSI segments:', _ansi_segments('ab\x1b[31mcd\x1b[0me\x1b[32;41mf\x1b[0m'))

def test_tool():
    #(errors before a viewer is opened, and with the output in UTF-8, also on
    #Windows):
    import os
    env = { **os.environ, 'PYTHONIOENCODING' : 'utf-8' }
    for args in ( ['-w','-S'], ['-w','-o','x.pdf'], ['-H','x/cm','-H','y/cm'],
                  ['-B','ascii'], ['--view=foo'], ['-t','--color=always'],
                  ['-w','-e','x > 1'], ['-wekin'], ['-t','{bad'] ):
        #(with the errors, from standard error, in the output):
        rv = subprocess.run([sys.executable,'-m','mcpldev',*args,ex],stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT,encoding='utf-8',check=False,env=env)
        print(f'mcpltool {" ".join(args)}: exit code {rv.returncode}')
        print(f'   | {rv.stdout.splitlines()[0] if rv.stdout else ""}')
    rv = subprocess.run([sys.executable,'-m','mcpldev','-t','{}',ex,ex],stdout=subprocess.PIPE,
                        stderr=subprocess.STDOUT,encoding='utf-8',check=False,env=env)
    print(f'mcpltool -t {{}} with two files: {rv.stdout.splitlines()[-1]}')

def test_negative_commands():
    #(edits and histograms starting with "-" are in parentheses in commands,
    #as they would else be taken as options, and the commands work):
    print('Commands with edits and histograms starting with "-":')
    v = Viewer(ex,edit='-pdgcode < 0; z += 1cm')
    for code in ( v.code(['-x/cm;bins=4','-x/cm : y/cm;bins=2,3']),
                  v.code(filename = 'negative.mcpl') ):
        for command in code['command'].splitlines():
            args = shlex.split(command)[1:]
            if '-H' in args:
                args += [ '-o', 'negative.txt' ]
            rv = subprocess.run([sys.executable,'-m','mcpldev',*args],capture_output=True,
                                encoding='utf-8',check=False)
            print(f'  {command}: exit code {rv.returncode}')
            for f in ( 'negative.txt', 'negative.mcpl' ):
                pathlib.Path(f).unlink(missing_ok = True)

def test_code():
    print('The command and code of plots, and of writing files:')
    def show( code, kinds = ( 'command', 'python' ) ):
        command = '\n  '.join(code['command'].splitlines())
        print(f'  {command}  (code: {", ".join(code)})')
        for k in ( k for k in kinds[1:] if k in code ):
            print(''.join( f'     {k:>6} | {line}\n' for line in code[k].splitlines() ),end='')
    for edit, skip, limit in ( (None,0,None),
                               ('pdgcode == neutron; z += 1m;weight *= 2',0,None),
                               ('ekin > 1MeV',100,300) ):
        v = Viewer(ex,edit=edit,skip=skip,limit=limit)
        for plots in ( ['ekin;logx'], ['x','y : z;bins=10'] ):
            show(v.code(plots))
        allkinds = ( 'command', 'python', 'cpp', 'c' )
        show(v.code(['ekin;logx']) if skip else v.code(filename = 'by_python.mcpl'),
             allkinds if skip or edit else allkinds[:2])
        if skip:
            show(v.code(filename = 'by_python.mcpl'),allkinds)
        code = v.code(filename = 'by_python.mcpl')['python']
        #The code makes the same histograms (as figures, without their titles),
        #and writes the same particles, as the viewer:
        def run( code ):
            script = pathlib.Path('code.py')
            script.write_text(code.replace('import mcpl\n',''))
            return runpy.run_path(str(script),init_globals = { 'mcpl' : mcpl,
                                                               'hist_figure' : hist_figure })
        ns = run(v.code(_plots)['python'].replace('for h in hs:\n    h.plot()',
                                            'figs = [ hist_figure(mcpl,h) for h in hs ]'))
        vp = Viewer(ex,edit=edit,skip=skip,limit=limit,state={'custom':_plots})
        vp.start()
        vp.wait()
        def untitled( fig ):
            fig = copy.deepcopy(fig)
            for panel in fig.panels:
                panel.title = None
            return fig
        same_figs = all( same(untitled(a),untitled(vp.figure(key = f'plot:{p}')))
                         for a, p in zip( ns['figs'], vp._groups.custom ) )
        vp.stop()
        run(code)
        write(*v.write_arguments('by_viewer.mcpl'))
        with MCPLFile('by_python.mcpl') as a, MCPLFile('by_viewer.mcpl') as b:
            same_particles = ( a.nparticles == b.nparticles and
                               all( (x.ekin == y.ekin).all() and (x.z == y.z).all()
                                    and (x.weight == y.weight).all() for x, y in
                                    zip(a.particle_blocks,b.particle_blocks) ) )
        print(f'  same figures: {same_figs}, same particles: {same_particles}')
        for fn in ( 'by_python.mcpl', 'by_viewer.mcpl', 'code.py' ):
            pathlib.Path(fn).unlink()

def _script( code ):
    """The code, without importing mcpl (given to it), as a script"""
    script = pathlib.Path('code.py')
    script.write_text(code.replace('import mcpl\n',''))
    return script

def test_code_of_cut_plots():
    #When the particles do not all fit in the cache, the plots in the viewer
    #use only the first particles of the range, and the code of plots uses
    #all of them, or with exact only those (also with skip and limit):
    for skip, limit in ( ( 0, None ), ( 10, 500 ), ( 10, 50 ) ):
        v = Viewer(ex,skip=skip,limit=limit)
        v.set_cache_limit(100 * v.cache_info()['size'])
        info = v.cache_info()
        print(f'  skip {skip}, limit {limit}: all fit in the cache: {info["fits"]}')
        for exact in ( False, True ):
            code = v.code(['ekin;logx'],exact = exact)
            print(f'    exact={exact}: {code["command"]}')
            print(''.join( f'      | {line}\n' for line in code['python'].splitlines()[1:2] ),end='')
    #The exact code makes the same plot as the viewer (without its title):
    vp = Viewer(ex,skip=10,limit=500,state={'custom':['ekin;logx']})
    vp.set_cache_limit(100 * vp.cache_info()['size'])
    vp.start()
    vp.wait()
    shown = copy.deepcopy(vp.figure(key = 'plot:ekin;logx'))
    vp.stop()
    for panel in shown.panels:
        panel.title = None
    for exact in ( False, True ):
        code = vp.code(['ekin;logx'],exact = exact)['python']
        ns = runpy.run_path(str(_script(code.replace('h.plot()','fig = hist_figure(mcpl,h)'))),
                            init_globals = { 'mcpl' : mcpl, 'hist_figure' : hist_figure })
        print(f'  the plot of the code with exact={exact} is the one of the viewer:',
              same(ns['fig'],shown))
    pathlib.Path('code.py').unlink()
    print('  the code of writing files is the same with exact:',
          v.code(filename = 'out.mcpl') == v.code(filename = 'out.mcpl',exact = True))

def test_c_translation():
    #The C and C++ code of the code window is generated from the expressions
    #(see pyexpr_codegen), for the file, range, comment, and stat:sum entries
    #of the viewer:
    v = Viewer(ex,edit = 'mod(fileidx,3) == 0 and ekin > 1keV; weight *= 2',skip = 5,limit = 20)
    code = v.code(filename = 'out.mcpl')
    for kind in ( 'cpp', 'c' ):
        print(f'{kind}:', [ line.strip() for line in code[kind].splitlines()
                            if any( w in line for w in ( 'main', 'open', 'File', 'seek', 'comment',
                                                         'stat_sums', 'fileidx', 'Edit:' ) ) ])
    #In files with userdata, the edited particles keep it:
    import numpy as np
    with mcpl.MCPLOutFile('ud.mcpl', userdata_layout = 'temp:float32') as f:
        f.add_particles( pdgcode = 2112, position = np.zeros((3,3)), direction = (0,0,1),
                         ekin = 1.0, weight = 1.0, userdata = { 'temp' : 300.0 } )
    code = Viewer('ud.mcpl',edit = 'z += 1cm').code(filename = 'out.mcpl')
    for kind in ( 'cpp', 'c' ):
        print(f'{kind} with userdata:', [ line.strip() for line in code[kind].splitlines()
                                          if 'userdata' in line or 'add' in line or 'out.' in line ])
    pathlib.Path('ud.mcpl').unlink()
    #The highlighting of the code (the styles of its parts):
    from mcpldev._viewer_code import highlight
    code = Viewer(ex,edit='pdgcode == neutron',skip=5).code(filename = 'out.mcpl')
    for kind in ( 'command', 'python', 'cpp', 'c' ):
        print(f'highlighted {kind}:', ' '.join( f'{style}[{code[kind][a:b]}]'
                                                for a, b, style in highlight(code[kind],kind) ))

def test_plot_changes():
    #k and l toggle logx and logy from what is shown, and the same key again
    #undoes it (also back to auto), unless the plot was changed otherwise:
    v = Viewer(ex)
    v.start()
    v.wait()
    v.select_key('plot:ekin;logy')
    for option in ( 'logx', 'logx', 'logx', 'logy', 'logx' ):
        print(f'toggle {option}:', v.toggle_scale(option), v.current_key)
        v.wait()
    v.change_plot(v.current_key,'ekin;logx=auto')
    v.wait()
    print('after another change:', v.toggle_scale('logx'), v.toggle_scale('logx'), v.current_key)
    #Changed standard plots are copied into the custom plots, which are named
    #from their expressions (also when they changed):
    p = 'wavelength;logx'
    for new in ( 'wavelength', 'wavelength/nm', 'ekin/MeV', 'ekin*2' ):
        v.change_plot(p,new)
        info = v.plot_info(v.current_key)
        print(f'after {new!r}:', v.current_key, info['title'], info['name'])
        p = v.current_key
    #Fields the file does not have:
    print('absent:', [ v.plot_info(k)['name'] for k, _ in v.views if v.plot_info(k)['absent'] ])
    v.stop()

def test_range_and_userdata():
    #A limit beyond the end of the file gives the same particles, so the
    #reading is not restarted:
    v = Viewer(ex)
    v.start()
    v.wait()
    for field, text in ( ('limit','1e9'), ('limit','500'), ('limit','all'), ('skip','2000'),
                         ('skip','3000') ):
        g = v._rs.generation
        v.set(field,text)
        print(f'{field} {text}: read again: {v._rs.generation != g}')
    v.stop()
    #The userdata fields of the file, in completions and checks:
    fn = 'ud_viewer.mcpl'
    with mcpl.MCPLOutFile(fn,userdata_layout='nscat:uint8,temp:float32,dir:float32[3]') as o:
        o.add_particles( x = [1.0,2.0], uz = 1.0, ekin = 1.0, pdgcode = 2112, weight = 1.0,
                         userdata = { 'nscat' : [0,1], 'temp' : [10.0,20.0], 'dir' : [[0,0,1]]*2 } )
    v = Viewer(fn)
    for field, text in ( ('edit','userd'), ('edit','x > 0cm and userdata.'), ('plot','userdata.t'),
                         ('edit','userdata.d') ):
        print(f'completions of {text!r}:', [ c for c, _ in v.complete(field,text)[1] ])
    for text in ( 'userdata.nscat > 0', 'userdata.nope > 0', 'userdata.dir > 0',
                  'userdata.dir.at(2) > 0', 'userdata.dir.at(3) > 0', 'userdata.nscat.at(0) > 0' ):
        print(f'check of {text!r}:', v.check('edit',text))
    w = Viewer(ex)
    print('without userdata:', w.check('plot','userdata.nscat;bar'), w.check('edit','x > 0cm and userdata.'),
          w.hint('edit','userdata.'))
    #Another file in the same state (without skip and limit, and without what
    #does not work for the other file):
    v = Viewer(fn,edit='userdata.nscat > 0; z += 1m',skip=1)
    v.set('plot','ekin;bins=20')
    #(and without the settings of groups which depend on the file):
    for name, value in ( ( 'particle_type', 2112 ), ( 'variables', [ 'x', 'y' ] ),
                         ( 'display_by', 'single' ) ):
        v.set_group_setting('correlations' if name == 'variables' else 'fields',name,value)
    print('settings:', v.state()['settings'], '| for another file:',
          v.for_file(ex)[0].state().get('settings'))
    for other, particles in ( ( ex, True ), ( fn, True ), ( fn, False ) ):
        w, msg = v.for_file(other,particles)
        print(f'for {other} (particles {particles}): edit'
              f' {w.field_text("edit")!r}, skip {w.field_text("skip")!r}, {len(w.views)} views,'
              f' message {msg!r}')
    pathlib.Path(fn).unlink()

def test_cache():
    #The plots use the particles of the range which fit in the cache (the
    #others are not read), giving the same figures as reading those from the
    #file, and without a cache all particles of the range:
    import numpy as np
    from mcpldev._viewer_reading import _Cache, _ReadingState
    v = Viewer(ex,state = { 'custom' : [ 'ekin;bins=20' ] })
    info = v.cache_info()
    print('cache:', info)
    v.set_cache_limit(info['size'] * 300)
    print('with a lower limit:', { k : v.cache_info()[k] for k in ( 'limit', 'fits', 'nused', 'cached' ) })
    v.start()
    def check( edit, skip, limit ):
        v.set('edit',edit)
        v.set('skip',skip)
        v.wait()
        vals = np.concatenate([ np.asarray(it.values) for it in
                                v.figure(key = 'custom:ekin;bins=20').panels[0].items
                                if hasattr(it,'values') ])
        f = mcpl.MCPLFile(ex,edit = edit or None,skip = int(skip or 0),limit = limit)
        ref = np.concatenate([ np.asarray(c) for c in
                               _fill(f,_parse_hist('ekin;bins=20')).contents.values() ])
        print(f'  edit {edit!r}, skip {skip!r}: {v.counts_text()} | as the'
              f' {f"first {limit}" if limit else "all"} particles of the range:'
              f' {np.array_equal(vals,ref)} | nused: {v.nused}')
    for edit, skip in ( ( '', '' ), ( 'ekin < 1MeV', '' ), ( '', '100' ) ):
        check(edit,skip,v.cache_info()['nused'])
    v.set_cache_limit(None)
    print('no cache:', { k : v.cache_info()[k] for k in ( 'limit', 'fits', 'nused', 'cached' ) })
    check('','100',None)
    v.set_cache_limit(info['size'] * 300)
    v.wait()
    print('  new files get all particles of the range:', write(*v.write_arguments('cached.mcpl')).splitlines()[-1])
    v.stop()
    #The blocks kept start at the block of the first particle of the range,
    #and only those after them are read from the file again:
    rs = _ReadingState()
    rs.cache_limit = 300 * info['size']
    f = _Cache(mcpl.MCPLFile(ex,blocklength = 100),rs)
    for first, end in ( ( 150, 1006 ), ( 150, 1006 ), ( 150, 250 ), ( 0, 1006 ) ):
        offsets = [ b.file_offset for b in f.blocks(first,end) ]
        print(f'  blocks of {first} to {end}: from {offsets[0]} to {offsets[-1]},'
              f' kept: {f._start} to {f._end}')
    rs.cache_limit = 150 * info['size']
    list(f.blocks(0,1006))
    print(f'  with a lower limit, kept: {f._start} to {f._end}')
    #While blocks are put in the cache, it is being filled (shown in purple by
    #the viewer), until it is full or all fit:
    for limit in ( 2000 * info['size'], 450 * info['size'] ):
        rs.cache_limit = limit
        f = _Cache(mcpl.MCPLFile(ex,blocklength = 100),rs)
        filling = [ ( b.file_offset, rs.cache_filling ) for b in f.blocks(0,1006) ]
        print(f'  filling while reading with room for {limit / info["size"]:.0f} particles:',
              [ o for o, filling in filling if filling ], '| after:', rs.cache_filling)
        print('    again, from the cache:', [ rs.cache_filling for _ in f.blocks(0,1006) ][:3])
    #A directory is not an MCPL file:
    try:
        Viewer('..')
    except mcpl.MCPLError as e:
        print('  a directory: an MCPL error:', bool(str(e)))

def test_numbers():
    #Numbers with thousands separators, and skip and limit given in various
    #forms:
    from mcpldev._common import _parse_count
    from mcpldev._viewer_ui import count_text, number_text
    for n in ( 0, 999, 1006, 123456, 1000000, 1006000, 1234567, 2500000, 10**9 ):
        print(f'  {n}: {count_text(n)}')
    for x in ( 1e6, 726.0, 0.5, 1.5e-6, 123456.789 ):
        print(f'  {x!r}: {number_text(x)}')
    for text in ( '1e6', '1000', '1,000', '1,000,000', '1.5e3', '1.5', '-3', 'x' ):
        print(f'  count {text!r}: {_parse_count(text)}')
    v = Viewer(ex)
    for field, text in ( ( 'skip', '1e2' ), ( 'limit', '1,000' ), ( 'skip', '1.5' ) ):
        print(f'  {field} {text!r}:', v.set(field,text))

test_numbers()
test_cache()
test_figures()
test_code()
test_negative_commands()
test_code_of_cut_plots()
test_c_translation()
test_plot_changes()
test_range_and_userdata()
test_fields()
test_reading()
test_reading_nothing_or_the_same()
test_groups()
test_state()
test_state_of_correlation_cells()
test_align()
test_edit_lines()
test_write()
test_terminal()
test_tool()

def test_open_guiviewer_without_tk():
    """g in the terminal viewer, without tkinter: a message instead of a new
    process which would fail without a word"""
    from mcpldev._common import MCPLError
    from mcpldev._termviewercurses import _open_guiviewer
    saved = sys.modules.get('tkinter')
    sys.modules['tkinter'] = None#(import tkinter fails)
    try:
        _open_guiviewer(Viewer('example.mcpl'))
        print('ERROR: no error')
    except MCPLError as e:
        print('g without tkinter:', e)
    finally:
        if saved is None:
            del sys.modules['tkinter']
        else:
            sys.modules['tkinter'] = saved

test_open_guiviewer_without_tk()

def test_found_in_front_end_thread():
    """What a reading found (e.g. the fields which vary, which choose the
    plots of the correlations) changes the groups only in poll and wait, in
    the thread of the front end, so the views and their groups stay the same
    while it shows them"""
    v = Viewer('example.mcpl',state={'groups':['correlations']})
    v.multi_overview = True
    v.start()
    v.wait()
    variables = v.group_setting('correlations','variables')
    keys = [ k for k, _ in v.views ]
    #(as at the end of a reading, in its thread: a field found constant):
    found = copy.deepcopy(v.found)
    found['constants'][variables[0]] = '0'
    with v._lock:
        v._rs.found_pending = found
    print('reading until applied:', v.reading)
    print('views unchanged before poll:', [ k for k, _ in v.views ] == keys)
    print('plots without a group before poll:',
          [ k for k in keys if ui.plot_of(k) and not v.plot_info(k)['group'] ])
    v.poll()
    print('variables changed by poll:', v.group_setting('correlations','variables') == variables[1:])
    print('plots without a group after poll:',
          [ k for k, _ in v.views if ui.plot_of(k) and not v.plot_info(k)['group'] ])
    v.stop()

test_found_in_front_end_thread()
