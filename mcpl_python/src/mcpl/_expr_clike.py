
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

#The code which the C and C++ language providers of _expr_ast2code share.

__all__ = []

from ._expr_ast2code import _Code
from ._expr_chelpers import _CHelpers
from ._expr_codelayout import (
    _ARGSEP,
    _BRK,
    _BRK2,
    _BRK3,
    _comment_lines,
    _layout,
    _string_call,
    _Syntax,
)
from ._expr_vocab import (
    _int_field_types,
    _rotated_vectors,
    _rotation_planes,
    _value_type,
)

_syntax = _Syntax('/*','*/','"',( ', ', '&& ', '|| ' ))

#The types of C of the types of numbers of the expressions:
_ctypes = { 'i32' : 'int32_t', 'u32' : 'uint32_t', 'i64' : 'int64_t', 'u64' : 'uint64_t',
            'f64' : 'double' }

#The fields which can have universal values in files (which edits can not
#change):
_universal_fields = ( 'pdgcode', 'weight' )

def _term( code, t, *, checked = False ):
    res = _Code(code,t,checked = checked)
    res.atom = True
    return res

def _c_string( text ):
    return '"' + text.replace('\\','\\\\').replace('"','\\"').replace('\n','\\n') + '"'

class _CLikeCode:
    #The language providers give ctype, cast, int64_constant, math_prefix,
    #error, field_code, set_field_code, userdata_get, has_field, scale_line,
    #statsum_range_lines, and program.

    def __init__( self, layout, changes ):
        self.layout, self.changes = layout, changes
        #(what the program needs: the helper functions, the math library,
        #fileidx, and the userdata fields used):
        self.helpers = _CHelpers(self)
        self.math = self.uses_fileidx = False
        self.userdata = {}
        self._names = set()

    def new_name( self, base ):
        name, i = base, 1
        while name in self._names:
            i += 1
            name = f'{base}_{i}'
        self._names.add(name)
        return name

    def fct( self, name, *args ):
        self.math = True
        return f'{self.math_prefix}{name}( {_BRK3}{_ARGSEP.join(args)} )'

    def string_call( self, start, text, end, indent = 0 ):
        return _string_call(start,text,end,_c_string,indent)

    def fail( self, cond, msg ):
        lines = self.error(msg).split('\n')
        if len(lines) == 1:
            return [ f'if ( {cond} )', f'  {lines[0]}' ]
        return [ f'if ( {cond} ) {{', *( f'  {l}' for l in lines ), '}' ]

    def fail_text( self, cond, msg ):
        return ''.join( f'  {l}\n' for l in self.fail(cond,msg) )

    @staticmethod
    def paren( x ):
        return x[0] if getattr(x,'atom',False) else f'( {x[0]} )'

    #Values:

    def int_constant( self, v, t, comment = None ):
        if t == 'i32':
            code = f'({v+1}-1)' if v == -2**31 else str(v)
        else:
            code = self.int64_constant(v,t)
        return _term(code if comment is None else f'{code}/*{comment}*/',t)

    @staticmethod
    def float_constant( v, comment = None ):
        text = repr(float(v))
        return _term(text if comment is None else f'{text}/*{comment}*/','f64')

    def field( self, n ):
        if n == 'fileidx':
            self.uses_fileidx = True
        return _term(self.field_code(n),_int_field_types.get(n,'f64'))

    def wavelength( self ):
        self.helpers.wavelength()
        return _term(f'wavelength( {self.field_code("ekin")}, {self.field_code("pdgcode")} )','f64')

    def userdata_value( self, name, ftype, count, index ):
        self.userdata[name] = ( ftype, count )
        return _term(self.userdata_get(name,ftype,index),_value_type(ftype))

    @staticmethod
    def scaled( x, factor ):
        return _Code(f'{x[0]} * {factor[0]}','f64')

    def to_float( self, x ):
        return _term(self.cast(x[0],'f64'),'f64')

    #Conditions:

    @staticmethod
    def logical( op, conditions ):
        op = ' && ' if op == 'and' else ' || '
        return _term('( ' + ( op + _BRK ).join( c()[0] for c in conditions ) + ' )','i32')

    def logical_not( self, x ):
        return _term(f'!{self.paren(x)}','i32')

    def compare( self, op, a, b ):
        return _Code(f'{self.paren(a)} {op} {self.paren(b)}','i32')

    #Operations:

    def negate( self, x ):
        #(not a single term, so -(-x) is not written as --x):
        return _Code(f'-{self.paren(x)}','f64')

    @staticmethod
    def with_others( x, others ):
        others = [ o for o in others if o.const is None ]
        if not others:
            return x
        return _term('( ' + ''.join( f'(void)( {o[0]} ), ' for o in others ) + f'{x[0]} )',
                     x[1],checked = x.checked)

    def float_op( self, op, a, b ):
        return _Code(f'{self.paren(a)} {op} {_BRK2}{self.paren(b)}','f64')

    def check_finite( self, x ):
        name = self.helpers.check_finite()
        return _term(f'{name}( {_BRK3}{x[0]} )','f64',checked = True)

    def math_call( self, fname, *args ):
        return _term(self.fct(fname,*( a[0] for a in args )),'f64')

    @staticmethod
    def int_exact( op, t, a, b ):
        sym = { 'div' : '/', 'mod' : '%' }.get(op,op)
        return _term(f'( {a[0]} {sym} {b[0]} )',t)

    def int_op( self, op, t, *args ):
        name = self.helpers.int_op(op,t)
        sep = ', ' + _BRK2 if op in ( 'add', 'sub', 'mul' ) else ', '
        return _term(f'{name}( {sep.join( a[0] for a in args )} )',t)

    def toint( self, fname, x ):
        self.helpers.toint()
        return _term(f'toint( {self.fct("rint" if fname == "round" else fname,x[0])} )','i64')

    def min_max( self, which, t, a, b ):
        name = self.helpers.min_max(which,t)
        return _term(f'{name}( {a[0]}, {_BRK2}{b[0]} )',t)

    def angle( self, a, b ):
        self.helpers.angle()
        return _term(f'angle( {_ARGSEP.join( c[0] for c in ( *a, *b ) )} )','f64')

    def through_sphere( self, to_center, d, radius ):
        name = self.helpers.sphere()
        return _term(f'{name}( {_ARGSEP.join( c[0] for c in ( *to_center, *d, radius ) )} )','i32')

    def through_box( self, to_center, d, half ):
        name = self.helpers.box()
        return _term(f'{name}( {_ARGSEP.join( c[0] for c in ( *to_center, *d, *half ) )} )','i32')

    #Statements:

    @staticmethod
    def filter( cond ):
        return [ f'if ( !( {cond[0]} ) )', '  continue;' ]

    def variable( self, name, value ):
        #(the names start with v_, so they are never names of the program,
        #like p, or of C and C++, like double):
        if isinstance(value,list):
            names = [ self.new_name(f'v_{name}_{"xyz"[i]}') for i in range(len(value)) ]
            return ( [ f'{self.ctype(t)} {n} = {c};' for n, ( c, t ) in zip(names,value) ],
                     [ _term(n,t) for n, ( _, t ) in zip(names,value) ] )
        line, value = self.temporary(f'v_{name}',value)
        return [ line ], value

    def temporary( self, base, value ):
        n = self.new_name(base)
        return f'{self.ctype(value[1])} {n} = {value[0]};', _term(n,value[1])

    def set_field( self, name, value ):
        return [ self.set_field_code(name,value[0]) ]

    def set_fields( self, names, values ):
        #All values first, as they can use the fields.
        tmp = [ self.new_name(f'new_{n}') for n in names ]
        return ( [ f'double {t} = {v[0]};' for t, v in zip(tmp,values) ]
                 + [ self.set_field_code(n,t) for n, t in zip(names,tmp) ] )

    def set_wavelength( self, value ):
        self.helpers.ekin()
        return self.set_field('ekin',_Code(f'ekin_of_wavelength( {value[0]}, {self.field_code("pdgcode")} )','f64'))

    def to_int_field( self, name, t, lo, hi, value ):
        fname = self.helpers.to_int_field(name,t,lo,hi)
        return _term(f'{fname}( {value[0]} )',t)

    def rotate_plane( self, fname, angle, value ):
        self.helpers.exact_cos_sin()
        c, s = self.new_name('c'), self.new_name('s')
        lines = [ f'double {c}, {s};', f'exact_cos_sin( {angle()[0]}, &{c}, &{s} );' ]
        for a, b in _rotation_planes[fname]:
            va, vb = value(a)[0], value(b)[0]
            ta, tb = self.new_name(f'old_{a}'), self.new_name(f'old_{b}')
            lines += [ f'double {ta} = {va}, {tb} = {vb};',
                       self.set_field_code(a,f'{c} * {ta} - {s} * {tb} + 0.0'),
                       self.set_field_code(b,f'{s} * {ta} + {c} * {tb} + 0.0') ]
        return lines

    def rotate_matrix( self, fname, args, value ):
        self.helpers.rotation_matrix(fname)
        R = self.new_name('R')
        lines, names = [ f'double {R}[9];' ], []
        for i, a in enumerate(args()):
            if isinstance(a,list):
                n = self.new_name(f'arg{i}')
                lines.append(f'double {n}[3] = {{ {", ".join( c[0] for c in a )} }};')
                names.append(n)
            else:
                names.append(a[0])
        lines.append(f'{fname}( {", ".join(names)}, {R} );')
        for comps in _rotated_vectors:
            old = [ self.new_name(f'old_{c}') for c in comps ]
            lines.append('double ' + ', '.join( f'{o} = {value(c)[0]}' for o, c in zip(old,comps) ) + ';')
            for i, c in enumerate(comps):
                terms = ' + '.join( f'{R}[{3*i+j}] * {old[j]}' for j in range(3) )
                lines.append(self.set_field_code(c,f'{terms} + 0.0'))
        return lines

    #Parts of the programs:

    @staticmethod
    def header_lines( header, marks ):
        return [ c for line in header for c in _comment_lines(line,*marks) ]

    def helper_lines( self ):
        return [ line for code in self.helpers.code.values() for line in ( '', *code.split('\n') ) ]

    @staticmethod
    def finish( lines ):
        return '\n'.join(_layout(lines,_syntax)) + '\n'

    def universal_checks( self, modified ):
        return [ line for f in _universal_fields if f in modified
                 for line in self.fail(f'universal_{f} && {self.field_code(f)} != universal_{f}',
                                       f'The {f} can not be changed in files with a universal {f}') ]

    def stored_checks( self, modified ):
        #Zero values are accepted, as in the edits (e.g. rotated zero
        #polarisations).
        lines = []
        for what, fields in ( ( 'userflags', ( 'userflags', ) ),
                              ( 'polarisation', ( 'polx', 'poly', 'polz' ) ) ):
            if not modified.intersection(fields):
                continue
            nonzero = ' || '.join( f'{self.field_code(f)} != 0' for f in fields )
            if len(fields) > 1:
                nonzero = f'( {nonzero} )'
            lines += self.fail(f'!{self.has_field(what)} && {nonzero}',
                               f'The {what} can not be changed in files without {what}')
        return lines

    def universal_type( self, f ):
        return self.ctype(_int_field_types.get(f,'f64'))

    def statsum_lines( self, statsums, marks ):
        if statsums == 'unavailable':
            return [ *_comment_lines('stat:sum values not available, as the filter depends'
                                     ' on the positions of the particles in the input file:',
                                     *marks),
                     self.scale_line('-1.0') ]
        if statsums == 'scaled':
            return [ *_comment_lines('stat:sum values scaled by the fraction of the particles'
                                     ' of the input file in the range used (mcpltool -s and -l):',
                                     *marks),
                     *self.statsum_range_lines() ]
        return []
