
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

#The checks of parsed particle expressions which do not need particles:
#names, functions, statements, and variables (units and types are checked
#when evaluated).

__all__ = []

import math

from ._common import MCPLError
from ._expr_ast import (
    Call,
    Float,
    Int,
    Logical,
    Name,
    Particle,
    Quantity,
    Unary,
    Userdata,
    Value,
    _names,
    _walk,
)
from ._expr_ast2str import _expr_ast2str
from ._expr_vocab import (
    _assignable,
    _edit_statements,
    _expr_constants,
    _expr_fields,
    _expr_functions,
    _expr_vectors,
    _function_args,
    _int_constant_type,
    _is_filter,
    _rotation_matrix_args,
    _rotation_matrix_usage,
)
from ._exprunits import _expr_units
from ._particles import _particle_names


def _expr_astcheck( tree, text, unused_ok = False ):
    if isinstance(tree,Value):
        _check_names(tree.expr,text)
        return
    variables, used = set(), set()
    for st in tree.statements:
        _check_statement(st,text,variables,used)
    unused = sorted(variables - used)
    if unused and not unused_ok:
        raise MCPLError(f'Variable "{unused[0]}" is assigned but never used, in expression'
                        f' "{text}" (if it should be a field, the fields which can be'
                        ' assigned are: ' + ', '.join(_assignable) + ')')

def _as_float( v ):
    try:
        return float(v)
    except OverflowError:
        return math.inf

def _check_names( node, text, variables = () ):
    #(the numbers of quantities, like 2 in 2cm, are not integers of C):
    numbers = { id(n.number) for n in _walk(node) if isinstance(n,Quantity) }
    for n in _walk(node):
        if ( isinstance(n,Float) and not math.isfinite(n.value) ) or (
                isinstance(n,Quantity) and not math.isfinite(_as_float(n.number.value)) ):
            #(like 1e400, or 1e400cm also when written with all its digits):
            raise MCPLError(f'A number is too large, in expression "{text}"')
        if isinstance(n,Int) and id(n) not in numbers and _int_constant_type(n.value) is None:
            raise MCPLError(f'The integer {n.value} is too large (integers must fit in 64 bits),'
                            f' in expression "{text}"')
        if isinstance(n,Call) and n.name in _edit_statements:
            raise MCPLError(f'{n.name}(..) is a statement, which can not be used as a'
                            f' value (statements are separated by ";", as in'
                            f' "{n.name}(..); x > 0cm"), in expression "{text}"')
        if isinstance(n,Call) and n.name not in _expr_functions:
            raise MCPLError(f'Unknown function "{n.name}", in expression "{text}" (the'
                            ' functions are: ' + ', '.join(sorted(_expr_functions)) + ')')
        if isinstance(n,Call):
            _check_args(n,text)
        if isinstance(n,Name) and not ( n.id in _expr_fields or n.id in _expr_vectors
                                        or n.id in variables or n.id in _expr_constants ):
            if n.id == 'userdata':
                raise MCPLError(f'Fields of the userdata are written as userdata.NAME,'
                                f' in expression "{text}"')
            raise MCPLError(f'Unknown name "{n.id}", in expression "{text}"'
                            f' ({_unknown_name_hint(n.id,variables)})')

def _unknown_name_hint( name, variables ):
    #A known name differing only in case, or else by one typo (one letter
    #changed, added, removed, or two neighbours swapped, for names of three or
    #more letters, so that e.g. r is not taken for x), is suggested:
    known = [ *_expr_fields, *_expr_vectors, *_expr_constants, *_particle_names, *variables ]
    close = ( [ k for k in known if k.lower() == name.lower() ]
              or [ k for k in known if len(name) >= 3 and _one_typo(name,k) ] )
    if close:
        return f'did you mean {close[0]}?'
    *fields, last = _expr_fields
    return ( f'names are the particle fields {", ".join(fields)}, and {last}, the vectors'
             ' pos, dir, and pol, pi, particle names like neutron, and variables assigned'
             ' before' )

def _one_typo( a, b ):
    if a == b or abs(len(a) - len(b)) > 1:
        return False
    i = next( ( i for i, ( x, y ) in enumerate(zip(a,b)) if x != y ), min(len(a),len(b)) )
    return ( a[i+1:] == b[i+1:] or a[i+1:] == b[i:] or a[i:] == b[i+1:]
             or ( a[i+2:] == b[i+2:] and a[i:i+2] == b[i:i+2][::-1] ) )

_numbers = { 1 : 'one', 2 : 'two', 3 : 'three', 4 : 'four' }

def _fileidx_error( text ):
    return MCPLError('fileidx (the position of the particles in the file) can not be'
                     f' changed, in expression "{text}"')

def _check_args( call, text ):
    args = _function_args[call.name]
    n, more = len(args) - ( args[-1] == '...' ), args[-1] == '...'
    if len(call.args) == n or ( more and len(call.args) > n ):
        return
    raise MCPLError(f'{call.name}({",".join(args)}) takes {_numbers[n]}{" or more" if more else ""}'
                    f' argument{"s" if n > 1 else ""}, in expression "{text}"')

def _check_condition( node, text ):
    #PDG codes as conditions (as in "neutron") would be true for all particles:
    if isinstance(node,Logical):
        for v in node.values:
            _check_condition(v,text)
        return
    if isinstance(node,Unary) and node.op == 'not':
        _check_condition(node.operand,text)
        return
    if isinstance(node,Call) and node.name == 'abs' and len(node.args) == 1:
        node = node.args[0]
    if isinstance(node,Particle):
        raise MCPLError(f'{node.name} is a PDG code ({_particle_names[node.name]}), not a'
                        f' condition (e.g. pdgcode == {node.name}), in expression "{text}"')
    if isinstance(node,Name) and node.id == 'pdgcode':
        raise MCPLError(f'pdgcode is not a condition (e.g. pdgcode == neutron), in'
                        f' expression "{text}"')

def _check_statement( st, text, variables, used ):
    if _is_filter(st):
        _check_names(st,text,variables)
        used.update( _names(st) & variables )
        _check_condition(st,text)
        return
    if isinstance(st,Call):
        _check_call(st,text,variables,used)
        return
    name = st.target
    if name not in _assignable:
        _check_variable(name,text)
        if st.op is not None and name not in variables:
            raise MCPLError(f'Variable "{name}" used before it is assigned, in expression "{text}"')
    _check_names(st.value,text,variables)
    used.update( _names(st.value) & variables )
    if st.op is not None and name in variables:
        used.add(name)#(as in d *= 2)
    if name not in _assignable:
        variables.add(name)

def _check_variable( name, text ):
    if name in _expr_fields:#(only fileidx, the other fields can be assigned)
        raise _fileidx_error(text)
    if not ( name.isidentifier() and name == name.lower() ) or (
            name in _expr_constants or name in _particle_names or name in _expr_units
            or name in _expr_functions or name in _edit_statements
            or name in ( 'inactive', 'userdata', 'and', 'or', 'not', 'in' ) ):
        raise MCPLError(f'Can not assign to "{name}", in expression "{text}" (variables'
                        ' must be lowercase names which are not names of units, constants,'
                        ' particles, or functions; the fields which can be assigned are: '
                        + ', '.join(_assignable) + ')')

def _check_call( call, text, variables, used ):
    fname, args = call.name, call.args
    if fname == 'swap':
        #(the names of the fields or variables, also of userdata fields and
        #particles, for the messages):
        names = [ a.id if isinstance(a,Name) else a.text if isinstance(a,Userdata)
                  else a.name if isinstance(a,Particle) else None for a in args ]
        if len(names) != 2 or None in names:
            raise MCPLError('swap(..) takes two fields (or variables)'
                            f' as arguments, as in swap(x,y), in expression "{text}"')
        for n in names:
            if n == 'fileidx':
                raise _fileidx_error(text)
            if n.startswith('userdata.'):
                raise MCPLError(f'Fields of the userdata ({n}) can not be'
                                f' changed, in expression "{text}"')
            if n == 'wavelength':
                raise MCPLError('swap(..) can not be used with wavelength (which'
                                ' is computed from ekin; set it with'
                                f' "wavelength = ..." instead), in expression "{text}"')
            if n not in _assignable and n not in variables:
                raise MCPLError(f'Can not swap "{n}", in expression "{text}"'
                                ' (it is not a field or variable)')
        used.update( n for n in names if n in variables )
        return
    nargs = _rotation_matrix_args.get(fname,1)
    if len(args) != nargs:
        what = _rotation_matrix_usage.get(fname,'an angle')
        raise MCPLError(f'{fname}(..) takes {_numbers[nargs]} argument{"s" if nargs > 1 else ""}'
                        f' ({what}), in expression "{text}"')
    if fname != 'rotate_frame':
        _check_angle(fname,args[-1],text)
    for a in args:
        _check_names(a,text,variables)
        used.update( _names(a) & variables )

def _check_angle( fname, node, text ):
    #Plain numbers (other than 0) are easily meant as degrees, as in
    #rotate_x(90):
    signed = isinstance(node,Unary) and node.op in ( '-', '+' )
    v = node.operand if signed else node
    if isinstance(v,(Int,Float)) and v.value != 0:
        def with_unit( unit ):
            q = Quantity(v,unit)
            return _expr_ast2str(Unary(node.op,q) if signed else q)
        raise MCPLError(f'The angle of {fname}(..) must have a unit, as in {with_unit("deg")}'
                        f' or {with_unit("rad")} (not {_expr_ast2str(node)}), in expression "{text}"')
