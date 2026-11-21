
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

#Particle expressions (edit expressions and values): parsed, checked, and
#normalised once, then evaluated with numpy on blocks of particles.

__all__ = [ 'ParticleEdit', 'ParticleValue' ]

import functools
import re

from ._blocks import _EditedParticleBlock
from ._common import MCPLError
from ._expr_ast import Name, _names
from ._expr_ast2astnorm import _expr_ast2astnorm
from ._expr_ast2str import _expr_ast2str
from ._expr_astcheck import _expr_astcheck
from ._expr_eval import (
    _dimstr,
    _EmptyBlock,
    _ExprEvaluator,
    _run_statements,
)
from ._expr_ints import _int_field_values
from ._expr_str2ast import _expr_normalise, _expr_str2ast
from ._expr_vocab import (
    _expr_field_domains,
    _expr_fields,
    _expr_unit_hints,
    _expr_value_names,
    _fields_used,
    _filters_on_fileidx,
    _is_filter,
    _modified_fields,
)
from ._exprunits import _dim_unknown
from ._numpy import np, np_isin_few


def _parsed( expression, kind, unused_ok = False ):
    text = _expr_normalise(expression)
    tree = _expr_str2ast(text,kind)
    _expr_astcheck(tree,text,unused_ok)
    tree = _expr_ast2astnorm(tree)
    return text, tree, _expr_ast2str(tree)

def _expr_canonical( expr, edit = False ):
    return _parsed(expr,'edit' if edit else 'value')[2]

class _Expr:
    def __init__( self, text ):
        self.text, self.tree, self.canonical = _parsed(text,'value')

    @functools.cached_property
    def names( self ):
        return _names(self.tree)

    @functools.cached_property
    def fields( self ):
        return _fields_used(self.tree)

    @property
    def field( self ):
        e = self.tree.expr
        return e.id if isinstance(e,Name) and e.id in _expr_fields else None

    @functools.cached_property
    def domains( self ):
        return [ _expr_field_domains[f] for f in sorted(self.fields) if f in _expr_field_domains ]

    def value_label( self, value, unicode = False ):
        names = _expr_value_names.get(self.field)
        return names[0](value,unicode) if names else None

    def domain_mask( self, block ):
        mask = np.ones(len(block),dtype=bool)
        for field, values in self.domains:
            mask &= np_isin_few(np.broadcast_to(getattr(block,field),(len(block),)),values)
        return mask

    def evaluate( self, block, active = None ):
        ev = _ExprEvaluator(block,self.text)
        ev.active = active
        return ev.scalar(ev(self.tree),'the value of an expression')

def _values( q, block ):
    v = np.asarray(q.v)
    if v.dtype == bool:
        v = v.astype(float)
    return np.broadcast_to(v,(len(block),))

def _is_call( e ):
    import re
    m = re.match(r'\w+\(',e)
    if not m or not e.endswith(')'):
        return False
    depth = 0
    for i, ch in enumerate(e[m.end()-1:],m.end()-1):
        depth += { '(' : 1, ')' : -1 }.get(ch,0)
        if depth == 0:
            return i == len(e)-1
    return False

class ParticleValue:
    """Numerical value calculated from particle fields with an expression
    (with the syntax of ParticleEdit), e.g. for histograms. Values with units
    must be divided by a unit, as in "ekin/MeV" or "hypot(x,y)/mm", and
    conditions (like "x > 0cm") give 1 for true and 0 for false. Example:

       val = ParticleValue("ekin/meV")
       for block in mcplfile.particle_blocks:
           print( val(block) )
    """
    def __init__( self, expression ):
        self._e = _Expr(expression)
        self._expr = self._e.text
        self(_EmptyBlock())#check units etc.
    @property
    def expression( self ):
        """The expression in its canonical form (see ParticleEdit.expression)"""
        return self._e.canonical
    @property
    def expression_original( self ):
        """The expression as given (with normalised whitespace)"""
        return self._expr
    def __call__( self, block ):
        """The values for the particles of the block (an array)"""
        q = self._e.evaluate(block)
        if q.d not in ( None, _dim_unknown ):
            u = _expr_unit_hints.get(q.d)
            if u == 'cm' and 'wavelength' in self._expr:
                u = 'Aa'
            e = self._expr.strip()
            e = e if re.fullmatch(r'\w+|userdata\.\w+(\.at\(\d+\))?',e) or _is_call(e) else f'({e})'
            hint = f', e.g. {e}/{u}' if u else ''
            raise MCPLError(f'Expression "{self._expr}" has units'
                            f' ({_dimstr(q.d)}), so it must be divided or multiplied by'
                            f' units to have none{hint}')
        return _values(q,block)
    def __repr__( self ):
        return f'ParticleValue({self._e.canonical!r})'

class ParticleEdit:
    """Filters and changes particles with an edit expression: statements
    separated by ";", executed in order with numpy on blocks of particles.
    For instance:

       edit = ParticleEdit("pdgcode == neutron; rotate_z(90deg);"
                           " z += 10cm; ekin < 25meV")
       for block in mcplfile.particle_blocks:
           outfile.add_particles( edit(block) )

    Filter conditions like "ekin < 25meV" keep the particles for which they
    are true, and assignments like "z += 10cm" or "wavelength = 1.8Aa" change
    their values. More examples:

       "0cm < z < 10cm"                       z between 0 and 10 cm
       "r = hypot(x,y); r > 2cm and r < 5cm"  with a variable r
       "through_sphere((0,0,1m),5cm)"         flight line within 5 cm of a point
       "mod(fileidx,10) == 0"                 every tenth particle

    All statements, operators, fields, functions, and units are described on
    the Expressions page of the MCPL website.
    """
    _unused_ok = False#(see _EditStart)

    def __init__( self, expression ):
        self._expr, self._tree, self._canonical = _parsed(expression,'edit',self._unused_ok)
        statements = self._tree.statements
        self._modified = _modified_fields(statements)
        self._has_filters = any( _is_filter(st) for st in statements )
        self._filters_on_fileidx = _filters_on_fileidx(statements)
        self._apply(_EmptyBlock())#check units etc.

    @property
    def expression( self ):
        """The expression in its canonical form, which is the same for all
        ways of writing it which are recognised as the same (e.g. "ekin >
        5000 eV" and "ekin>5keV" are both "ekin>5keV")"""
        return self._canonical
    @property
    def expression_original( self ):
        """The expression as given (with normalised whitespace)"""
        return self._expr

    @property
    def modified_fields( self ):
        """Names of the fields which the expression can change (ekin for
        changes of the wavelength)."""
        return self._modified

    @property
    def has_filters( self ):
        """Whether the expression can filter out particles"""
        return self._has_filters

    @property
    def has_changes( self ):
        """Whether the expression can change particles"""
        return bool(self._modified)

    @property
    def has_weight_changes( self ):
        """Whether the expression can change the weights of particles"""
        return 'weight' in self._modified

    @property
    def filters_on_fileidx( self ):
        """Whether the particles which the expression filters out can depend
        on their positions in the file (fileidx), as with "mod(fileidx,10) ==
        0", or "x = fileidx*1cm; x > 5cm"."""
        return self._filters_on_fileidx

    def __call__( self, block ):
        """The particles of the block which are kept, with their changes (a
        new block)"""
        return self._edited(block)

    def _edited( self, block, counts = None ):
        kept, fields = self._apply(block,counts)
        if kept is not None:
            block = block[kept]
        return _EditedParticleBlock(block,fields) if fields else block

    def _apply( self, block, counts = None ):
        ev = _ExprEvaluator(block,self._expr)
        modified = set()
        _run_statements(ev,self._tree.statements,self._expr,modified,counts)
        state, n = ev.state, len(ev._block)
        fields = {}
        for name in sorted(modified):
            v = np.asarray(state[name].v)
            if name in ('pdgcode','userflags'):
                #(e.g. after swap(..)):
                v = _int_field_values(ev.fail,name,v)
            fields[name] = np.broadcast_to(v,(n,))
        return ev.kept, fields

    def __repr__( self ):
        return f'ParticleEdit({self._canonical!r})'

class _EditStart(ParticleEdit):
    """The first statements of an edit expression, where variables may be
    unused (as they can be used by the statements after them)"""
    _unused_ok = True

def _quantity_functions( coords ):
    #Each function returns (values, dimension), with values in cm, MeV, ms,
    #and K.
    if isinstance(coords,str) or not hasattr(coords,'items'):
        raise MCPLError('The coords parameter must be a dictionary of'
                        ' coordinate names and expressions')
    res = {}
    for name, expr in coords.items():
        if not isinstance(name,str) or not name:
            raise MCPLError('Coordinate names must be non-empty strings')
        e = _Expr(expr)
        def fct( block, e = e ):
            q = e.evaluate(block)
            return _values(q,block), q.d
        fct(_EmptyBlock())#check units etc.
        res[name] = fct
    return res

def _edit_code( lang, edit, layout = None, **kwargs ):
    edit = _as_edit(edit)
    if edit is not None and layout:
        #(the checks which need the userdata layout, as when the edit is
        #used on the particles of such files):
        from ._blocks import _ArrayBlock
        from ._numpy import np
        from ._userdata import userdata_dtype
        edit._apply(_ArrayBlock({},0,{},np.zeros(0,dtype = userdata_dtype(layout)),layout,
                                fileidx = np.zeros(0,dtype = np.int64)))
    if lang == 'c':
        from ._expr_ast2c import _expr_ast2c as generate
    else:
        from ._expr_ast2cpp import _expr_ast2cpp as generate
    return generate(None if edit is None else edit._tree,layout,**kwargs)

def _as_expression( cls, expr ):
    return cls(expr) if isinstance(expr,str) else expr

def _expr_of( value ):
    return value._e

def _as_edit(edit):
    return _as_expression(ParticleEdit,edit)
