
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

#MCPLError, the version, and small helpers used by the other modules.

__all__ = ['MCPLError']

__version__ = '2.2.9'

import os
import sys


def _checkpyversion():
    pyversion = sys.version_info[0:3]
    _minpyv=(3,9,0)
    if pyversion < _minpyv:
        a = '.'.join(str(i) for i in pyversion)
        b = '.'.join(str(i) for i in _minpyv)
        raise ImportError('MCPL Error: Unsupported python version'
                          f' {a} detected (needs {b} or later).')
_checkpyversion()


#For raw output of byte-array contents to stdout, without any troubles depending
#on encoding or python versions:
def _output_bytearray_raw(b):
    sys.stdout.flush()
    getattr(sys.stdout,'buffer',sys.stdout).write(b)
    sys.stdout.flush()


class MCPLError(Exception):
    """The exception raised for errors in the mcpl package"""

def _basename( path ):
    #(the name of a file without its directories, for messages, as in mcpl.c)
    return str(path).replace('\\','/').rsplit('/',1)[-1]

def _native_endianness():
    return 'L' if sys.byteorder == 'little' else 'B'

def _parse_count( text ):
    import re
    #(not more than 64 bits, as in C):
    if re.fullmatch(r'[0-9]+',text):
        return int(text) if int(text) < 2**64 else None
    if not re.fullmatch(r'([0-9]+\.?[0-9]*|\.[0-9]+)([eE][+-]?[0-9]+)?',text):
        return None
    from decimal import Decimal
    d = Decimal(text)
    #(which also keeps exponents like 1e999999 cheap):
    if d >= 2**64 or d != d.to_integral_value():
        return None
    return int(d)

def _as_limit( value ):
    #A limit of None or 0 means all particles.
    return None if value is None else ( _as_count(value,'limit') or None )

def _as_skip( value ):
    return 0 if value is None else _as_count(value,'skip')

def _as_count( value, what ):
    try:
        ok = not isinstance(value,(bool,str)) and int(value) == value and value >= 0
    except (TypeError,ValueError,OverflowError):
        ok = False
    if not ok:
        raise MCPLError(f'{what} must be a number of particles (not {value!r})')
    return int(value)

def _listed( words, conjunction = 'and' ):
    words = list(words)
    if len(words) < 3:
        return f' {conjunction} '.join(words)
    return ', '.join(words[:-1]) + f', {conjunction} ' + words[-1]

def _particle_range( n, skip, limit ):
    first = min( skip or 0, n )
    return first, n if limit is None else min( n, first + limit )

def _determine_version():
    if os.environ.get('PYMCPLTOOL_FAKE_PYVERSION','').strip():
        return '99.99.99'
    else:
        return __version__
