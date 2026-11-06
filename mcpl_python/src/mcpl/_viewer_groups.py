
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

#The plots of the viewer in groups: the standard groups shown, with their
#fixed plots, and the custom group with added (or changed) plots. Only
#custom plots can be reordered and removed.

__all__ = []

from ._viewer_overviews import Overview
from ._viewer_stdviews import (
    _default_groups,
    _groups,
    _plot_item,
    custom_key,
    custom_title,
)


class PlotGroups:
    def __init__( self, extra = None ):
        self.shown = list(_default_groups)
        self.custom = []
        self._extra = extra or {}
        self.settings = {}#(group key -> {setting name -> value} chosen, see setting)
        #(what the reading found, see _viewer_reading._Computation.found):
        self.found = { 'constants' : {}, 'types' : [], 'correlations' : {} }
        self._overviews = {}#(see overview)

    def overview( self, key, add_cell = False ):
        made_from = ( key, add_cell, tuple(self.custom) ) if key == custom_key else \
            ( key, *( _hashable(self.setting(key,n)) for n in self.setting_names(key) ) )
        ov = self._overviews.get(made_from)
        if ov is None:
            if len(self._overviews) > 100:
                self._overviews.clear()
            ov = self._overviews[made_from] = self._make_overview(key,add_cell)
        return ov

    def _make_overview( self, key, add_cell ):
        if key == custom_key:
            return Overview(custom_title,self.custom,add_cell = add_cell)
        title, items, opts = _groups[key]
        from ._particles import _particle_filter
        only = _particle_filter(self.setting(key,'particle_type'))
        if 'variables' in opts:
            return Overview(title,layout = 'correlation',display_edit = only,
                            variables = self.setting(key,'variables'))
        plots = [ _plot_item(i)[0] for i in ( *items, *self._extra.get(key,()) ) ]
        return Overview(title,plots,display_edit = only,
                        display_by = self.setting(key,'display_by'))

    def items( self, key ):
        if key == custom_key:
            return [ ( p, None ) for p in self.custom ]
        _, items, _ = _groups[key]
        ov = self.overview(key)
        if ov.correlation_plot:
            #(the 2D histograms are titled by their expressions, without the
            #options, and the others get the titles of their fields):
            from ._histstring import _hist_exprs, _hist_parts
            return [ ( p, _hist_parts(p)[0] if len(_hist_exprs(p)) == 2 else None )
                     for p in ov.plots ]
        titles = [ _plot_item(i)[1] for i in ( *items, *self._extra.get(key,()) ) ]
        return list(zip(ov.cells,titles))

    #The settings of the standard groups:

    @staticmethod
    def setting_names( key ):
        if key == custom_key:
            return []
        correlation_plot = 'variables' in _groups[key][2]
        return [ 'particle_type', 'variables' if correlation_plot else 'display_by' ]

    def setting( self, key, name ):
        #particle_type is a PDG code, or None for all particles.
        chosen = self.settings.get(key,{})
        if name in chosen:
            return chosen[name]
        opts = _groups[key][2]
        if name == 'display_by':
            return 'pdgcode'
        if name == 'particle_type':
            types = self.found['types']
            return types[0][0] if 'variables' in opts and len(types) > 1 else None
        varying = [ v for v in opts['variables'] if not self._constant(v) ]
        return varying if len(varying) >= 2 else list(opts['variables'])

    def set_setting( self, key, name, value ):
        old = self.setting(key,name)
        if value is None and name == 'variables':
            self.settings.get(key,{}).pop(name,None)
        else:
            self.settings.setdefault(key,{})[name] = value
        return self.setting(key,name) != old

    def setting_choices( self, key, name ):
        if name == 'particle_type':
            return [ None ] + [ pdg for pdg, _ in self.found['types'] ]
        if name == 'display_by':
            return [ 'pdgcode', 'single' ]
        return list(_groups[key][2]['variables'])

    def coefficients( self, key, correlations = None ):
        if key == custom_key or 'variables' not in _groups[key][2]:
            return {}
        if correlations is None:
            correlations = self.found['correlations']
        return correlations.get(self.setting(key,'particle_type'),{})

    def most_correlated( self, key, n = 4 ):
        coeffs = self.coefficients(key)
        if not coeffs:
            return None
        choices = [ v for v in self.setting_choices(key,'variables') if not self._constant(v) ]
        def score( v ):
            return max( ( abs(r) for pair, r in coeffs.items() if v in pair and r is not None
                          and all( u in choices for u in pair ) ), default = 0.0 )
        top = sorted(choices,key = lambda v : -score(v))[:n]
        return [ v for v in choices if v in top ]

    def _constant( self, expr ):
        from ._expressions import _Expr
        fields = _Expr(expr).fields
        return bool(fields) and fields <= set(self.found['constants'])

    def keys( self ):
        return [ k for k in _groups if k in self.shown ] + ( [ custom_key ] if self.custom else [] )

    def cards( self ):
        res, seen = [], set()
        for k in self.keys():
            for p, t in self.items(k):
                if p not in seen or k == custom_key:
                    seen.add(p)
                    res.append( ( p, t, k ) )
        return res

    def correlation_fields( self ):
        return list(dict.fromkeys( v for k in self.keys() if k != custom_key
                                   for v in _groups[k][2].get('variables',()) ))

    def overviews( self, add_cell = False ):
        return [ ( k, ov ) for k, ov in ( ( k, self.overview(k,add_cell) ) for k in self.keys() )
                 if ov.plots ]

    def is_custom( self, plot ):
        return plot in self.custom

    def use( self, keys ):
        self.shown = [ k for k in _groups if k in keys ]

    def show( self, key, shown = True ):
        if ( key in self.shown ) == shown:
            return False
        self.shown = [ k for k in _groups if ( k in self.shown ) != ( k == key ) ]
        return True

    #The custom plots:

    def add( self, plot, after = None ):
        i = self.custom.index(after) + 1 if after in self.custom else len(self.custom)
        self.custom.insert(i,plot)

    def remove( self, plot ):
        self.custom.remove(plot)

    def move_to( self, plot, index ):
        i = self.custom.index(plot)
        index = max( 0, min( len(self.custom) - 1, index ) )
        if index == i:
            return False
        self.custom.insert(index,self.custom.pop(i))
        return True

    #The state (see _viewer.Viewer.state):

    def state( self ):
        res = {}
        if set(self.shown) != set(_default_groups):
            res['groups'] = list(self.shown)
        if self.custom:
            res['custom'] = list(self.custom)
        if any(self.settings.values()):
            res['settings'] = { k : dict(v) for k, v in self.settings.items() if v }
        return res

#The settings of groups whose values depend on the file (see setting), which
#another file gets from its own reading:
file_settings = ( 'particle_type', 'variables' )

def settings_without_file( settings ):
    res = { k : { n : v for n, v in s.items() if n not in file_settings }
            for k, s in settings.items() }
    return { k : s for k, s in res.items() if s }

def title_of( key ):
    return custom_title if key == custom_key else _groups[key][0]

def group_names():
    return [ ( k, _groups[k][0] ) for k in _groups ]

def parse_groups( text ):
    keys = [ k.strip() for k in text.split(',') ]
    return keys if keys and all( k in _groups for k in keys ) else None

def _hashable( value ):
    return tuple(value) if isinstance(value,list) else value
