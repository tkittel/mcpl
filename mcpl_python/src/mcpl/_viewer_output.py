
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

#The saved state of the viewer, the commands and code doing the same as it,
#and writing its particles to new files.

__all__ = []

import os
import pathlib

from ._common import MCPLError
from ._viewer_groups import PlotGroups, file_settings, settings_without_file
from ._viewer_stdviews import _groups
from ._viewer_ui import plot_of


class _Output:
    #The state:

    def state( self ):
        res = {}
        if self._s.skip:
            res['skip'] = self._s.skip
        if self._s.limit is not None:
            res['limit'] = self._s.limit
        edit = _state_edit(self._edit_lines)
        if edit:
            res['edit'] = edit
        res.update(self._groups.state())
        key = self.views[self.current][0] if self.views else None
        if key is not None and key != self.views[0][0]:
            #(plots as their histogram strings, with custom: only for custom
            #plots which are also in a standard group, see _view_key):
            plot = plot_of(key)
            res['view'] = key if plot is None or self._view_key(plot) != key else plot
            #(the plots of a group depend on the defaults of its settings which
            #depend on the file, e.g. the most common particle type, which are
            #only known after reading, so they are kept for the view):
            group = next( ( g for p, _, g in self._groups.cards() if p == plot ), None )
            if group is not None:
                chosen = res.setdefault('settings',{}).setdefault(group,{})
                for name in self._groups.setting_names(group):
                    value = self._groups.setting(group,name)
                    if name in file_settings and name not in chosen and value is not None:
                        chosen[name] = value
                res['settings'] = { k : v for k, v in res['settings'].items() if v }
                if not res['settings']:
                    del res['settings']
            res['view'] = res.pop('view')#(last, as in the documentation)
        return res

    def _apply_state( self, state ):
        groups = state.get('groups')
        if groups is not None:
            self._groups.use(groups)
        for k in ( 'skip', 'limit', 'edit' ):
            if state.get(k):
                self._set_or_raise(k,str(state[k]))
        for p in state.get('custom',[]):
            self._set_or_raise('plot',p)
        for k, settings in state.get('settings',{}).items():
            for name, value in settings.items():
                self._groups.set_setting(k,name,value)
        self._sync()
        self._current = None

    def suggested_state_filename( self ):
        return _free_filename(self.filename,'_viewer','.json')

    def try_save_state( self, filename, allow_overwrite = False ):
        import json
        if not allow_overwrite and os.path.lexists(filename):
            return False, f'The output file "{filename}" already exists'
        if self._dry_run:
            return True, f'Dry run: the viewer state was not saved in {filename}'
        try:
            pathlib.Path(filename).write_text(json.dumps(self.state(),indent=1) + '\n')
        except OSError as e:
            return False, f'Can not write {filename} ({e})'
        return True, f'Saved the viewer state in {filename}'

    #Commands:

    def _options( self ):
        from ._extract import _range_options
        s = self._s
        return _range_options(s.skip,s.limit,s.expression)

    def commands( self, option = '-w' ):
        import json

        from ._extract import _range_options, _shell_path
        prog, fn = self._progname, _shell_path(self.filename)
        #(the state, with skip, limit, and edit as options, and the edit with
        #its parts which are switched off, as in saved states):
        state = self.state()
        edit = state.pop('edit',None)
        state.pop('skip',None)
        state.pop('limit',None)
        view_opts = _range_options(self._s.skip,self._s.limit,edit)
        #The rest of the state as JSON with the strings in single quotes (see
        #_as_state), in double quotes (which work in all shells, as the texts
        #contain none of the characters which are special in some of them):
        if not state:
            view = option
        else:
            text = json.dumps(state,separators=(',',':')).replace('"',"'")
            view = f'{option} "{text}"'
        return { 'view' : ' '.join([ prog, view ] + view_opts + [ fn ]),
                 'extract' : ' '.join([ prog, '-x' ] + self._options()
                                      + [ fn, self.suggested_filename() ]) }

    def code( self, plots = None, filename = None, exact = False ):
        from ._reader import MCPLFile
        from ._viewer_code import _Job, code
        s = self._s
        statsums, layout, comment = None, None, None
        if plots is None:
            from ._extract import _extraction_comment
            with MCPLFile(self.filename,skip=s.skip,limit=s.limit,edit=s.edit) as f:
                #(as by mcpltool -x):
                scale, reason = f._stat_sum_scale
                if scale is not None:
                    statsums = 'unavailable' if reason == 'fileidx' else 'scaled'
                layout = f.userdata_layout
            comment = _extraction_comment(s.skip,s.limit,s.edit)
        limit = s.limit
        if plots is not None and exact and not self.cache_info()['fits']:
            limit = self.cache_info()['nused']
        job = _Job(self.filename,s.skip,limit,s.expression,plots,
                   filename or self.suggested_filename(),statsums,layout,comment)
        return code(job,self._progname)

    def arguments( self ):
        return { 'filename' : self.filename, 'state' : self.state(),
                 'dry_run' : self._dry_run, 'progname' : self._progname }

    def for_file( self, filename, particles = True ):
        drop = ( 'skip', 'limit' ) + ( () if particles else ( 'edit', ) )
        kw = self.arguments()
        state = { k : v for k, v in kw.pop('state').items() if k not in drop }
        if 'settings' in state:
            state['settings'] = settings_without_file(state['settings'])
        del kw['filename']
        try:
            return type(self)(filename,state=state,**kw), ''
        except MCPLError as e:
            problem = e
        for drop, what in ( ( ( 'view', ), 'the plot shown' ),
                            ( ( 'edit', 'view' ), 'the edit' ),
                            ( ( 'edit', 'custom', 'view' ), 'the edit and plots' ) ):
            try:
                return ( type(self)(filename,state={ k : v for k, v in state.items() if k not in drop },**kw),
                         f'Not kept for this file: {what} ({problem})' )
            except MCPLError:
                pass
        return type(self)(filename,**kw), f'Not kept for this file: the state of the viewer ({problem})'

    #Writing:

    @property
    def changes_particles( self ):
        s = self._s
        return bool( s.skip or s.limit is not None or s.edit is not None )

    #(the reason why writing is not possible, see changes_particles):
    nothing_to_write = 'Edit or choose a range of particles first, to write them to a new file'

    def particles( self ):
        s = self._s
        return self.filename, s.skip, s.limit, s.edit

    def suggested_filename( self ):
        return _free_filename(self.filename,'_selected','.mcpl','.mcpl.gz')

    def file_to_overwrite( self, action, filename ):
        #Also None for names which are refused anyway (e.g. the file viewed), so
        #that no question is asked before the error.
        if action == 'state':
            return filename if os.path.lexists(filename) else None
        from ._writer import _is_same_file, _outfile_name
        try:
            fn, gzip = _outfile_name(filename)
        except MCPLError:
            return None
        final = fn + '.gz' if gzip else fn
        if any( _is_same_file(f,self.filename) for f in ( fn, final ) ):
            return None
        return next( ( f for f in ( final, fn ) if os.path.lexists(f) ), None )

    def write_arguments( self, filename = None, allow_overwrite = False ):
        return ( *self.particles(), filename or self.suggested_filename(),
                 allow_overwrite, self._dry_run )

    def try_write( self, filename = None, allow_overwrite = False ):
        return try_write(*self.write_arguments(filename,allow_overwrite))

def _state_edit( lines ):
    from ._expr_str2ast import _expr_str2ast, _split_statements
    def inactive( text ):
        try:
            _expr_str2ast(text,'edit')
            return [ f'inactive({st})' for st, _ in _split_statements(text) ]
        except MCPLError:
            return []
    return '; '.join( st for text, active in lines
                      for st in ( [ text ] if active else inactive(text) ) )

def edited_blocks( filename, skip, limit, edit ):
    #Opens the file itself, so this can run in another thread.
    from ._reader import MCPLFile
    with MCPLFile(filename,skip=skip,limit=limit,edit=edit) as f:
        yield from f.particle_blocks

def write( filename, skip, limit, edit, output, allow_overwrite, dry_run ):
    from ._extract import _mcpltool_extract
    from ._messages import _CollectMessages
    #(collecting the messages of this thread only, as it can run in its own):
    with _CollectMessages() as out:
        _mcpltool_extract(filename,output,limit,skip,edit,False,dry_run,allow_overwrite)
    return '\n'.join(out.lines).strip()

def try_write( *args ):
    try:
        lines = ( write(*args) or '' ).splitlines()
    except MCPLError as e:
        return False, str(e).removesuffix('.')
    return True, lines[-1] if lines else ''

def try_write_to( mailbox, *args ):
    mailbox.put(try_write(*args))

def _free_filename( filename, suffix, ext, *other_exts ):
    p = pathlib.Path(filename)
    stem = p.name
    for e in ( '.gz', '.mcpl' ):
        stem = stem.removesuffix(e)
    i = 1
    while True:
        name = f'{stem}{suffix}{i if i > 1 else ""}'
        cands = [ p.with_name(name + e) for e in ( ext, ) + other_exts ]
        if not any( c.exists() for c in cands ):
            return str(cands[0]) if p.parent != pathlib.Path('.') else cands[0].name
        i += 1

#The entries of the state (see Viewer.state):
_state_keys = ( 'skip', 'limit', 'edit', 'groups', 'custom', 'settings', 'view' )

def _as_state( state ):
    import json
    if isinstance(state,dict):
        where = 'The viewer state'
    elif not isinstance(state,str):
        raise MCPLError('The viewer state must be a dict, its JSON text, or the name of a .json file')
    elif state.lstrip().startswith('{'):
        #(as JSON, or with the strings in single quotes, which is easier on
        #command lines, see Viewer.commands; the texts of the state can
        #contain neither kind of quote):
        text = state if '"' in state else state.replace("'",'"')
        where = f'The viewer state "{state}"'
        try:
            state = json.loads(text)
        except ValueError as e:
            raise MCPLError(f'{where} is not valid JSON ({e})')
    elif state.endswith('.json'):
        where = f'The viewer state in {state}'
        try:
            state = json.loads(pathlib.Path(state).read_text())
        except OSError as e:
            raise MCPLError(f'Can not read the viewer state from {state} ({e})')
        except ValueError as e:
            raise MCPLError(f'{where} is not valid JSON ({e})')
    else:
        raise MCPLError(f'The viewer state "{state}" must be a .json file or its JSON'
                        ' text, like {"edit":"pdgcode == neutron"}')
    def check( ok, what ):
        if not ok:
            raise MCPLError(f'{where} is not valid: {what}')
    check(isinstance(state,dict),'it must be a JSON object, like {"edit":"pdgcode == neutron"}')
    for k in state:
        check(k in _state_keys,f'unknown entry "{k}" (the entries are: {", ".join(_state_keys)})')
    for k in ( 'skip', 'limit' ):
        check(isinstance(state.get(k,0),int),f'{k} must be a number')
    for k in ( 'edit', 'view' ):
        check(isinstance(state.get(k,''),str),f'{k} must be a text')
    groups = state.get('groups',[])
    check(isinstance(groups,list) and all( g in _groups for g in groups ),
          f'groups must be a list of the groups of plots ({", ".join(_groups)})')
    check(groups or state.get('custom') or 'groups' not in state,
          'groups can only be empty if there are custom plots')
    settings = state.get('settings',{})
    check(isinstance(settings,dict) and all( k in _groups and isinstance(v,dict)
                                             for k, v in settings.items() ),
          'settings must give the settings of groups, like {"correlations":'
          ' {"particle_type": 2112}}')
    for k, v in settings.items():
        names = PlotGroups.setting_names(k)
        for name, value in v.items():
            check(name in names,f'the settings of the group "{k}" can be: {", ".join(names)}')
            if name == 'particle_type':
                ok = value is None or ( isinstance(value,int) and not isinstance(value,bool) )
                check(ok,'particle_type must be a PDG code (or null for all particles)')
            elif name == 'display_by':
                check(value in ( 'pdgcode', 'single' ),'display_by must be "pdgcode" or "single"')
            else:
                choices = _groups[k][2]['variables']
                check(isinstance(value,list) and len(value) >= 2 and all( c in choices for c in value ),
                      'variables must be a list of at least two of: ' + ', '.join(choices))
    custom = state.get('custom',[])
    check(isinstance(custom,list) and all( isinstance(p,str) for p in custom ),
          'custom must be a list of plots (histogram strings)')
    return state
