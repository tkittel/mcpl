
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

#The trees of parsed particle expressions (immutable nodes, equal when
#their contents are), and the operators with their precedences.

__all__ = []

import collections
import dataclasses
import typing

_frozen = dataclasses.dataclass(frozen=True)

#Values:

@_frozen
class Int:
    value: int
    hex: bool = False

@_frozen
class Float:
    value: float

@_frozen
class Quantity:
    number: typing.Any#(an Int or a Float)
    unit: str
    power: float = 1#(an int, or a float for half powers)

@_frozen
class Unit:
    unit: str
    power: float = 1#(an int, or a float for half powers)

@_frozen
class Name:
    id: str

@_frozen
class Particle:
    name: str

@_frozen
class Userdata:
    field: str
    index: typing.Any = None#(an int, or None)

    @property
    def text( self ):
        return f'userdata.{self.field}' + ( '' if self.index is None else f'.at({self.index})' )

@_frozen
class Vector:
    components: tuple

    def __post_init__( self ):
        if len(self.components) not in ( 2, 3 ):
            raise ValueError('Vectors have two or three values')

    @property
    def dimension( self ):
        return len(self.components)

@_frozen
class Part:
    vector: typing.Any
    index: int

#Operations:

@_frozen
class Unary:
    op: str
    operand: typing.Any

@_frozen
class Binary:
    op: str
    left: typing.Any
    right: typing.Any

@_frozen
class Logical:
    op: str
    values: tuple

@_frozen
class Compare:
    first: typing.Any
    ops: tuple
    values: tuple

@_frozen
class In:
    value: typing.Any
    negated: bool
    values: tuple

@_frozen
class Call:
    name: str
    args: tuple

#Statements, and the expressions they are part of:

@_frozen
class Assign:
    target: str
    op: typing.Any#(a str, or None)
    value: typing.Any

@_frozen
class Value:
    expr: typing.Any

@_frozen
class Edit:
    statements: tuple

def _children( node ):
    for f in dataclasses.fields(node):
        v = getattr(node,f.name)
        for c in ( v if isinstance(v,tuple) else ( v, ) ):
            if dataclasses.is_dataclass(c):
                yield c

def _walk( node ):
    #(breadth first, so checks report the outermost problem first)
    todo = collections.deque([ node ])
    while todo:
        n = todo.popleft()
        todo.extend(_children(n))
        yield n

def _names( node ):
    res = set()
    for n in _walk(node):
        if isinstance(n,Name):
            res.add(n.id)
        elif isinstance(n,(Particle,Call)):
            res.add(n.name)
        elif isinstance(n,Userdata):
            res.add(n.text)
    return frozenset(res)

#The operators and their precedences (higher binds tighter):
_prec_or, _prec_and, _prec_not, _prec_cmp = 1, 2, 3, 4
_prec_unary, _prec_implied, _prec_power, _prec_atom = 10, 10.5, 11, 12
#("and" and "or"):
_logical_ops = { 'or' : _prec_or, 'and' : _prec_and }
#(left-associative):
_binary_ops = { '|' : 5, '&' : 6, '+' : 8, '-' : 8, '*' : 9, '/' : 9, '//' : 9 }
#(right-associative, written as ^, also as ** when parsed):
_power_ops = ( '^', '**' )
_compare_ops = ( '==', '!=', '<', '<=', '>', '>=' )
_unary_ops = ( '-', '+' )
#(the assignments, as op= with the operator, or None for =):
_assign_ops = { '=' : None, **{ f'{s}=' : s for s in _binary_ops },
                **{ f'{s}=' : '^' for s in _power_ops } }
#The names of the values of vectors (as in pos.x):
_vector_parts = ( 'x', 'y', 'z' )
