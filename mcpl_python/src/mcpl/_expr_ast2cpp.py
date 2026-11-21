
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

#The C++ language provider of _expr_ast2code (using mcplcpp.h, with errors
#as exceptions).

__all__ = []

from ._expr_ast2code import _expr_ast2code
from ._expr_clike import _c_string, _CLikeCode, _ctypes, _universal_fields
from ._expr_vocab import _expr_vector_names
from ._userdata import _types as _userdata_types
from ._userdata import userdata_fields

#The userdata types, as types of C++:
_cpp_ud_types = { t : { 'float32' : 'float', 'float64' : 'double' }.get(t,f'std::{t}_t')
                  for t in _userdata_types }

class _CppCode(_CLikeCode):
    math_prefix = 'std::'

    def __init__( self, layout, changes ):
        super().__init__(layout,changes)
        #(the userdata fields, which changes copy, and whether the particles
        #read are used):
        self.fields = userdata_fields(layout) if layout else []
        self.uses_p = False

    @staticmethod
    def ctype( t ):
        return _ctypes[t] if t == 'f64' else f'std::{_ctypes[t]}'

    def cast( self, code, t ):
        return f'static_cast<{self.ctype(t)}>( {code} )'

    @staticmethod
    def int64_constant( v, t ):
        text = f'({v+1}-1)' if v == -2**63 else f'{v}u' if t == 'u64' else str(v)
        return f'std::{_ctypes[t]}( {text} )'

    def error( self, msg ):
        return '\n'.join(self.string_call('throw std::runtime_error( ',msg,' );',10))

    def field_code( self, n ):
        if n == 'fileidx':
            return n
        if self.changes:
            return f'out.{n}()'
        self.uses_p = True
        return f'p.{n}()'

    @staticmethod
    def set_field_code( n, code ):
        return f'out.set_{n}( {code} );'

    def userdata_get( self, name, ftype, index ):
        self.uses_p = True
        return f'ud_{name}( p )' if index is None else f'ud_{name}( p, {index} )'

    def has_field( self, what ):
        return f'fin.has_{what}()'

    #The program:

    def program( self, header, body, modified, *, filenames, skip, limit, statsums, comment ):
        self.skip, self.limit = skip, limit
        if self.changes:
            copy = [ f'out.set_{v}( p.{v}() );' for v in ( *_expr_vector_names.values(), 'ekin',
                                                           'time', 'weight', 'pdgcode', 'userflags' ) ]
            copy += [ f'out.set_userdata( out_{name}, ud_{name}( p ) );' for name, _, _ in self.fields ]
            body = [ *copy, *body, *self.universal_checks(modified),
                     *self.stored_checks(modified), 'fout.add( out );' ]
        else:
            body = [ *body, 'fout.transfer_last_read_particle( fin );' ]
        out = self.header_lines(header,( '// ', '//       ' ))
        #(mcplcpp.h has the integer types and std::runtime_error):
        out += [ '', '#include "mcplcpp.h"', *( [ '#include <cmath>' ] if self.math else [] ),
                 '#include <iostream>' ]
        out += self.helper_lines()
        if filenames is None:
            out += [ '', 'int main( int argc, char ** argv )', '{', '  if ( argc != 3 ) {',
                     '    std::cout << "Usage: " << argv[0] << " INPUT.mcpl OUTPUT.mcpl" << std::endl;',
                     '    return 1;', '  }' ]
            names = ( 'argv[1]', 'argv[2]' )
        else:
            out += [ '', 'int main()', '{' ]
            names = tuple( _c_string(str(f)) for f in filenames )
        out += [ '  try {', f'    mcpl::MCPLFile fin( {names[0]} );',
                 f'    mcpl::MCPLOutFile fout( {names[1]} );', '    fout.transfer_metadata( fin );' ]
        if comment is not None:
            out += self.string_call('    fout.add_comment( ',comment,' );')
        lines = self.statsum_lines(statsums,( '// ', '// ' ))
        if skip:
            lines.append(f'fin.seek( {skip} );')
        lines += self.userdata_lines()
        lines += [ f'const {self.universal_type(f)} universal_{f} = fin.universal_{f}();'
                   for f in _universal_fields if f in modified ]
        lines += self.loop_lines(body)
        out += [ f'    {line}' for line in lines ]
        out += [ '    fout.close();', '    fin.close();', '  } catch ( const std::runtime_error& e ) {',
                 '    std::cerr << "ERROR: " << e.what() << std::endl;', '    return 1;', '  }',
                 '  return 0;', '}' ]
        return self.finish(out)

    @staticmethod
    def scale_line( scale ):
        return f'fout.scale_stat_sums( {scale} );'

    def statsum_range_lines( self ):
        lines = [ 'const std::uint64_t ntotal = fin.nparticles();' ]
        rest = 'ntotal'
        if self.skip:
            lines.append(f'const std::uint64_t nskip = std::min<std::uint64_t>( ntotal, {self.skip} );')
            rest = 'ntotal - nskip'
        nrange = rest if self.limit is None else f'std::min<std::uint64_t>( {rest}, {self.limit} )'
        return lines + [ f'const std::uint64_t nrange = {nrange};', 'if ( nrange < ntotal )',
                         '  ' + self.scale_line('nrange ? double(nrange) / ntotal : -1.0') ]

    def userdata_lines( self ):
        #(the userdata fields used, and for changes all of them, to copy them):
        lines = []
        for name, ftype, count in self.fields:
            if name in self.userdata or self.changes:
                targs = _cpp_ud_types[ftype] + ( f',{count}' if count is not None else '' )
                lines.append(f'auto ud_{name} = fin.userdata_field<{targs}>( "{name}" );')
                if self.changes:
                    lines.append(f'auto out_{name} = fout.userdata_field<{targs}>( "{name}" );')
        return lines

    def loop_lines( self, body ):
        lines = [ 'auto out = fout.new_particle();' ] if self.changes else []
        counted = self.limit is not None or self.uses_fileidx
        if counted:
            #(the particles are counted, from the first one of the range):
            lines.append('std::uint64_t n = 0;')
        #(the particles are not used when kept only by fileidx):
        unused = '' if self.uses_p or self.changes else '[[maybe_unused]] '
        lines.append(f'for ( {unused}auto p : fin ) {{')
        if self.limit is not None:
            lines += [ f'  if ( n == {self.limit} )', '    break;' ]
        if self.uses_fileidx:
            start = f'{self.skip} + ' if self.skip else ''
            lines.append(f'  const std::int64_t fileidx = static_cast<std::int64_t>( {start}n );')
        if counted:
            lines.append('  ++n;')
        return lines + [ f'  {line}' for line in body ] + [ '}' ]

def _expr_ast2cpp( tree = None, layout = None, **options ):
    return _expr_ast2code(_CppCode,tree,layout,**options)
