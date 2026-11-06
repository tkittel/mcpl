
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

#Histogram strings, as in mcpltool -H, like "ekin/MeV;logx;bins=50". The
#option display_edit is last, and its value is all of the rest.

__all__ = []

import math

from ._common import MCPLError, _listed
from ._expr_eval import _dimstr
from ._expr_vocab import _expr_unit_hints
from ._exprplot import _PlotValue, _range_value
from ._exprunits import _dim_unknown

#Options of histogram strings ("EXPR;logx;bins=50"), as NAME=VALUE, with the
#kinds of their values (bool: 1 or 0, auto: also auto):
_hist_options = { 'bins' : 'bins', 'range' : 'range', 'xrange' : 'range',
                  'yrange' : 'range', 'logx' : 'auto', 'logy' : 'auto', 'logz' : 'auto',
                  'lethargy' : 'bool', 'display_by' : 'expr',
                  'bar' : 'bar', 'unweighted' : 'bool', 'print' : 'bool',
                  'maxpoints' : 'maxpoints', 'equal' : 'bool', 'display_edit' : 'edit' }
#The values of the options given without a value (as "logy" or "bar"):
_hist_implied = { 'logx' : '1', 'logy' : '1', 'logz' : '1', 'lethargy' : '1', 'unweighted' : '1',
                  'print' : '1', 'bar' : 'auto', 'equal' : '1' }
#The kinds of plots each option can be used for:
_plot_kinds = { '1D' : '1D histograms', 'bars' : 'bar charts', '2D' : '2D histograms',
                '3D' : '3D plots' }
_all_kinds = tuple(_plot_kinds)
_option_kinds = { 'bins' : ( '1D', '2D' ), 'range' : ( '1D', ), 'xrange' : ( '2D', ),
                  'yrange' : ( '2D', ), 'logx' : ( '1D', '2D' ), 'logy' : ( '1D', 'bars', '2D' ),
                  'logz' : ( '2D', ), 'lethargy' : ( '1D', ), 'display_by' : ( '1D', '3D' ),
                  'bar' : ( '1D', 'bars' ), 'unweighted' : _all_kinds, 'print' : _all_kinds,
                  'maxpoints' : ( '3D', ), 'equal' : ( '2D', '3D' ),
                  'display_edit' : _all_kinds }
#(hints for options used for the wrong kind of plot):
_option_hints = { ( 'range', '2D' ) : 'use xrange and yrange',
                  ( 'xrange', '1D' ) : 'use range', ( 'yrange', '1D' ) : 'use range',
                  ( 'logx', 'bars' ) : 'logy gives a logarithmic scale of the bars' }
#(words for booleans, which are written 1 or 0):
_bool_words = ( 'true', 'false', 'on', 'off', 'yes', 'no' )

def _hist_bool( name, value, text, auto = False ):
    if value in ( '1', '0' ):
        return value == '1'
    if auto and value == 'auto':
        return 'auto'
    if value.lower() in _bool_words:
        raise MCPLError(f'Histogram options which are on or off are given as 1 or 0'
                        f' (not "{value}"), like {name}=1, in "{text}"')
    allowed = '1, 0, or auto' if auto else '1 or 0'
    raise MCPLError(f'Histogram option "{name}" must be {allowed} (not "{value}"),'
                    f' in "{text}"')

def _hist_bar( value, text ):
    if value in ( 'auto', '0' ):
        return value == 'auto'
    if value.isdigit() and int(value) >= 2:
        return int(value)
    raise MCPLError(f'Histogram option "bar" must be auto, 0, or a number of at least 2'
                    f' (not "{value}"), in "{text}"')

#The largest number of points of 3D plots, unless given:
_default_maxpoints = 5000

def _hist_defaults( exprs ):
    return { 'exprs' : list(exprs), 'bins' : None, 'range' : None, 'xrange' : None,
             'yrange' : None, 'logx' : 'auto', 'logy' : 'auto', 'logz' : 'auto', 'lethargy' : False,
             'display_by' : None, 'unweighted' : False, 'print' : False, 'bar' : False,
             'maxpoints' : _default_maxpoints if len(exprs) == 3 else None,
             'equal' : False, 'display_edit' : None }

def _parse_hist( text ):
    from ._expr_str2ast import _check_chars
    _check_chars(text,'histogram')
    exprs = _hist_exprs(text)
    opts = _hist_parts(text)[1]
    if len(exprs) > 3 or not all(exprs):
        raise MCPLError(f'Histograms are of an expression, or two expressions'
                        f' separated by ":" for 2D histograms (or three for 3D plots),'
                        f' in "{text}"')
    res = _hist_defaults(exprs)
    given = {}
    for name, value in opts:
        if name not in _hist_options:
            raise MCPLError(f'Unknown histogram option "{name}" in "{text}"'
                            ' (the options are: ' + ', '.join(_hist_options) + ')')
        if name in given:
            raise MCPLError(f'Histogram option "{name}" given more than once'
                            f' in "{text}"')
        if value is None and name in _hist_implied:
            value = _hist_implied[name]
        elif not value:
            raise MCPLError(f'Histogram option "{name}" needs a value, like {name}=...,'
                            f' in "{text}"')
        given[name] = value
    #(bar first, as it decides the kind of plot, and options which do not
    #apply to it are refused whatever their values):
    if 'bar' in given:
        _set_option(res,'bar',given['bar'],text)
    _check_applicable(res,given,text)
    for name, value in given.items():
        if name != 'bar':
            _set_option(res,name,value,text)
    _check_combinations(res,text)
    return res

def _set_option( res, name, value, text ):
    kind = _hist_options[name]
    if kind in ( 'bool', 'auto' ):
        res[name] = _hist_bool(name,value,text,auto = kind == 'auto')
    elif kind == 'bar':
        res['bar'] = _hist_bar(value,text)
    elif kind == 'maxpoints':
        if not ( value.isdigit() and int(value) >= 1 ):
            raise MCPLError(f'Histogram option "maxpoints" must be a positive integer'
                            f' (not "{value}"), in "{text}"')
        res['maxpoints'] = int(value)
    elif name == 'bins':
        nb = [ e.strip() for e in value.split(',') ]
        if ( len(nb) > len(res['exprs']) or not all( e.isdigit() and int(e) > 0
                                                     for e in nb ) ):
            raise MCPLError(f'Histogram option "bins" must be a positive integer (or two'
                            f' for 2D histograms, like bins=50,40), in "{text}"')
        res['bins'] = int(nb[0]) if len(nb) == 1 else tuple( int(e) for e in nb )
    elif name in ('range','xrange','yrange'):
        res[name] = _as_range(value,name,text)
    elif name == 'display_edit':
        _check_display_edit(value,text)
        res['display_edit'] = value
    else:
        res['display_by'] = value

def _canonical_hist( text ):
    from ._expressions import ParticleEdit, ParticleValue, _Expr
    o = _parse_hist(text)
    defaults = _hist_defaults(o['exprs'])
    given = dict(_hist_parts(text)[1])
    parts = [ ':'.join( _PlotValue(e).expression for e in o['exprs'] ) ]
    def used_display_by( opts ):
        v = _display_by(opts)
        return None if v is None else ParticleValue(v).expression
    for name, kind in _hist_options.items():
        v = o[name]
        if v == defaults[name] and not ( name == 'maxpoints' and v ):
            continue
        #(display_by is left out if it gives the same curves as without it):
        if name == 'display_by' and used_display_by(o) == used_display_by({ **o, name : None }):
            continue
        if kind in ( 'bool', 'auto' ) or ( name == 'bar' and v is True ):
            value = None if v is True else ( 'auto' if v == 'auto' else '0' )
        elif name == 'bins':
            value = ','.join( str(b) for b in ( v if isinstance(v,tuple) else ( v, ) ) )
        elif kind == 'range':
            value = ':'.join( _Expr(e).canonical for e in given[name].split(':') )
        elif name == 'display_by':
            value = 'single' if v in _single else ParticleValue(v).expression
        elif name == 'display_edit':
            value = ParticleEdit(v).expression
        else:
            value = str(v)
        parts.append(name if value is None else f'{name}={value}')
    return ';'.join(parts)

#The values of display_by for one curve of all particles (1 has one value):
_single = ( 'single', '1' )

def _display_by( o ):
    value = o['display_by']
    if value in _single:
        return None
    if value is not None:
        return value
    return 'pdgcode' if len(o['exprs']) != 2 and o['bar'] is False else None

def _display_by_choice( o ):
    by, default = _display_by(o), _display_by(dict(o,display_by = None))
    return None if by == default else by or 'single'

def _check_display_edit( value, text = None ):
    from ._expressions import ParticleEdit
    try:
        ParticleEdit(value)
    except MCPLError as e:
        where = f' in "{text}"' if text else ''
        raise MCPLError(f'Histogram option "display_edit"{where}: {e}') from None

def _auto_logx( lo, hi ):
    return bool( lo > 0 and hi > 100 * lo )

def _plot_kind( o ):
    n = len(o['exprs'])
    return '3D' if n == 3 else '2D' if n == 2 else 'bars' if o['bar'] is not False else '1D'

def _kinds_text( kinds ):
    names = [ _plot_kinds[k] for k in kinds if k != '2D' or '1D' not in kinds ]
    if '1D' in kinds and '2D' in kinds:
        names[0] = '1D or 2D histograms'
    return _listed(names,'or')

def _check_applicable( o, given, text ):
    kind = _plot_kind(o)
    for name in _hist_options:
        if name in given and kind not in _option_kinds[name]:
            hint = _option_hints.get((name,kind))
            kinds = _kinds_text(_option_kinds[name])
            raise MCPLError(f'Histogram option "{name}" can only be used for {kinds}'
                            + ( f' ({hint})' if hint else '' ) + f', in "{text}"')

def _check_combinations( o, text ):
    if o['equal'] and True in ( o['logx'], o['logy'] ):
        raise MCPLError('Histogram option "equal" (equal scales of the axes) can not'
                        f' be used with logarithmic axes, in "{text}"')
    if o['lethargy'] and o['logx'] is False:
        raise MCPLError('Histogram option "lethargy" needs a logarithmic x axis'
                        f' (not logx=0), in "{text}"')

class _Range:
    #lo and hi in the units of MCPL; dim None for values without units.
    def __init__( self, lo, hi, dim ):
        self.lo, self.hi, self.dim = lo, hi, dim

def _as_range( rng, name = 'range', text = None ):
    where = f', in "{text}"' if text else ''
    parts = rng.split(':')
    try:
        if len(parts) != 2:
            raise ValueError
        values = [ _range_value(e) for e in parts ]
    except ( ValueError, MCPLError ):
        values = None
    if values is not None:
        ( lo, dlo ), ( hi, dhi ) = values
        #(a plain 0 needs no units):
        dlo, dhi = ( dlo or ( dhi if lo == 0 else None ) ), ( dhi or ( dlo if hi == 0 else None ) )
    if ( values is None or dlo != dhi or not lo < hi
         or not ( math.isfinite(lo) and math.isfinite(hi) ) ):
        raise MCPLError(f'The {name} must be given as {name}=LOW:HIGH with LOW < HIGH'
                        f' (with units if the expression has units, as in {name}=0cm:10cm){where}')
    return _Range(lo,hi,dlo)

def _check_range( rng, vals, name ):
    if rng is None or rng.dim == vals.dim or vals.dim == _dim_unknown:
        return
    if rng.dim is None:
        unit = _expr_unit_hints.get(vals.dim)
        example = f', e.g. {name}=0{unit}:10{unit}' if unit else ''
        raise MCPLError(f'The {name} of "{vals.expression_original}" must be given with units, as'
                        f' it has units ({_dimstr(vals.dim)}){example}')
    if vals.dim is None:
        raise MCPLError(f'The {name} of "{vals.expression_original}" must be given without units,'
                        ' as it has none')
    raise MCPLError(f'The {name} of "{vals.expression_original}" ({_dimstr(vals.dim)}) has'
                    f' other units ({_dimstr(rng.dim)})')

def _hist_parts( text ):
    parts = [ e.strip() for e in text.split(';') ]
    opts = []
    for i, opt in enumerate(parts[1:],1):
        if opt:
            name, eq, value = ( e.strip() for e in opt.partition('=') )
            if name == 'display_edit' and eq:
                opts.append( ( name, ';'.join([ value ] + parts[i+1:]) ) )
                break
            opts.append( ( name, value if eq else None ) )
    return parts[0], opts

def _hist_exprs( text ):
    return [ e.strip() for e in _hist_parts(text)[0].split(':') ]

def _hist_join( exprs, opts ):
    return ';'.join( [ exprs ] + [ n if v is None else f'{n}={v}' for n, v in opts ] )

def _hist_set_option( text, name, value ):
    exprs, opts = _hist_parts(text)
    new = None if value is None else ( name, None if value is True else value )
    out, done = [], False
    for n, v in opts:
        if n == name:
            if new is not None and not done:
                out.append(new)
            done = True
        else:
            out.append( ( n, v ) )
    if not done and new is not None:
        last = len(out) - ( bool(out) and out[-1][0] == 'display_edit' )
        out.insert(last,new)
    return _hist_join(exprs,out)
