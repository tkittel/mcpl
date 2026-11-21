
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

#Values of expressions for plots, and their units.

__all__ = []

from ._common import MCPLError
from ._expr_eval import _EmptyBlock
from ._expr_vocab import _expr_value_names
from ._expressions import ParticleValue, _Expr, _values
from ._exprunits import (
    _base_dims,
    _base_units_mcpl,
    _base_units_si,
    _dim_L,
    _dim_unknown,
    _expr_units,
    _unit_size,
)
from ._numpy import np


class _PlotValue:
    def __init__( self, expression ):
        if isinstance(expression,(ParticleValue,_PlotValue)):
            expression = expression.expression_original
        self.expr = _Expr(expression)
        self.expression, self.expression_original = self.expr.canonical, self.expr.text
        q = self.expr.evaluate(_EmptyBlock())#(also checks the units)
        #(the dimension, which for fields of the userdata is known from the
        #first block of particles, see __call__):
        self.dim = q.d
        self.wavelength = 'wavelength' in self.expr.fields
    def __call__( self, block ):
        if not self.expr.domains:
            q = self.expr.evaluate(block)
        else:
            mask = self.expr.domain_mask(block)
            q = self.expr.evaluate(block,active=mask)
        if self.dim == _dim_unknown:
            self.dim = q.d
        if not self.expr.domains:
            return _values(q,block)
        v = np.array(_values(q,block),dtype=float)
        v[~mask] = np.nan
        return v

    def domain_values( self, block ):
        if not self.expr.domains:
            return {}, True
        mask = self.expr.domain_mask(block)
        return ( { field : set( np.unique(np.broadcast_to(getattr(block,field),(len(block),))[mask]).tolist() )
                   for field, _ in self.expr.domains }, bool(mask.all()) )

    def domain_note( self, seen, unicode = False ):
        return _domain_note([ ( field, [ v for v in values if v in seen.get(field,()) ] )
                              for field, values in self.expr.domains ],unicode)

def _domain_note( domains, unicode = False ):
    names = [ _expr_value_names[field][1](v,unicode) for field, values in domains
              for v in values ]
    return f'({"/".join(names)} only)' if names else None

#Units of the base dimensions for plots (see _plot_unit), by increasing size,
#and the standard ones for logarithmic axes:
_plot_units = [ [ u for u, ( _, d ) in sorted(_expr_units.items(),key=lambda e : e[1][0])
                  if d == base ] for base in _base_dims ]
_plot_units_log = _base_units_si
_plot_units_mcpl = _base_units_mcpl
#Wavelengths in this range (in Aa) are shown in Aa:
_plot_wl_range = ( 0.5e-3, 5e3 )

def _plot_unit( dim, lo, hi, log = False, wavelength = False ):
    if dim is None or dim == _dim_unknown:#(the latter if no particles were read)
        return None, 1.0
    powers = [ ( i, e ) for i, e in enumerate(dim) if e ]
    def text( units ):
        return '*'.join( units[i] + ( '' if e == 1 else f'^{e!r}' ) for i, e in powers )
    if len(powers) != 1:
        return text(_plot_units_mcpl), 1.0
    i, e = powers[0]
    amax = max(abs(lo),abs(hi))
    #(the size of the values in the base dimension, e.g. a length for x^2):
    size = amax ** ( 1.0 / e ) if amax > 0 else 0.0
    wl_lo, wl_hi = ( v * _expr_units['Aa'][0] for v in _plot_wl_range )
    if wavelength and dim == _dim_L and lo >= wl_lo and hi <= wl_hi:
        unit = 'Aa'
    elif log:
        unit = _plot_units_log[i]
    elif size > 0:
        fits = [ u for u in _plot_units[i] if size / _expr_units[u][0] >= 1 ]
        unit = fits[-1] if fits else _plot_units[i][0]
    else:
        unit = _plot_units_mcpl[i]
    units = list(_plot_units_mcpl)
    units[i] = unit
    return text(units), _unit_size(unit,e)

def _range_value( text ):
    e = _Expr(text)
    if e.fields:
        raise MCPLError(f'Ranges of histograms must be constants (not "{text}")')
    q = e.evaluate(_EmptyBlock())
    return float(np.asarray(q.v)), q.d
