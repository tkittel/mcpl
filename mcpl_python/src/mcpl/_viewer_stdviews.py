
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

#The standard groups of plots of the viewer. Plot items are histogram
#strings, or dicts with the string as "plot" and a "title".

__all__ = []

_item_keys = ( 'plot', 'title' )

def _plot_item( item ):
    if isinstance(item,str):
        return item, None
    if not isinstance(item,dict):
        raise TypeError('a plot must be a histogram string, or a JSON object with it'
                         ' as "plot", and optionally a "title"')
    for k, v in item.items():
        if k not in _item_keys:
            raise ValueError(f'unknown entry "{k}" of a plot (the entries are:'
                             f' {", ".join(_item_keys)})')
        if not isinstance(v,str) or not v.strip() or not v.isprintable():
            raise ValueError(f'the {k} of a plot must be a text on one line')
    if 'plot' not in item:
        raise ValueError('a plot without its histogram string ("plot")')
    return item['plot'].strip(), item['title'].strip() if 'title' in item else None

def _item( plot, title = None ):
    return plot if title is None else { 'title' : title, 'plot' : plot }

#The plots of a beam along z, x, or y (with the angles of the directions to
#the axis, of the two components across the beam):
def _beam( axis, a, b ):
    div_a, div_b = f'atan2(u{a},u{axis})/deg', f'atan2(u{b},u{axis})/deg'
    vector = ','.join( '1' if c == axis else '0' for c in 'xyz' )
    return ( _item(f'{a} : {b}','Beam profile'),
             _item(f'{div_a} : {div_b}','Divergences'),
             _item(f'{a} : {div_a}',f'Phase space {a}'),
             _item(f'{b} : {div_b}',f'Phase space {b}'),
             _item(f'hypot({a},{b})','Distance to axis'),
             _item(f'angle(dir,({vector}))/deg;logy',f'Angle to {axis} axis'),
             f'{axis}' )

#The titles of plots of single fields (also divided by units, as in ekin/MeV),
#when they have no title of their own (see _viewer._auto_title):
_field_titles = { 'ekin' : 'Energy', 'x' : 'Position x', 'y' : 'Position y',
                  'z' : 'Position z', 'ux' : 'Direction x', 'uy' : 'Direction y',
                  'uz' : 'Direction z', 'polx' : 'Polarisation x', 'poly' : 'Polarisation y',
                  'polz' : 'Polarisation z', 'time' : 'Time', 'weight' : 'Weight',
                  'pdgcode' : 'Particle type', 'userflags' : 'User flags',
                  'wavelength' : 'Wavelength', 'fileidx' : 'Position in the file' }

#The key and title of the group of the plots added by users:
custom_key, custom_title = 'custom', 'Custom'

#The standard groups, as key -> (title, plot items, options), with the option
#variables (the expressions which a correlation plot can have, see
#_viewer_groups):
_groups = {
    'spectra' : ( 'Spectra', (
        'ekin;logy',
        #(as usual in shielding studies):
        'ekin;lethargy;logy',
        'wavelength;logx',
        'time;logy',
        'pdgcode;bar' ), {} ),
    #(the fields in the order of mcpltool, and those of the userdata, see
    #_viewer_groups):
    'fields' : ( 'Fields', (
        'ekin;logy', 'x', 'y', 'z', 'ux', 'uy', 'uz', 'time;logy',
        'weight;logy;unweighted',
        'polx', 'poly', 'polz', 'userflags;bar' ), {} ),
    #(the positions and directions projected on the planes, in rows):
    'geometry' : ( 'Geometry', (
        'x : y', 'y : z', 'z : x', 'ux : uy', 'uy : uz', 'uz : ux' ), {} ),
    'beamz' : ( 'Z beam profile',
                _beam('z','x','y'), {} ),
    'beamx' : ( 'X beam profile',
                _beam('x','y','z'), {} ),
    'beamy' : ( 'Y beam profile',
                _beam('y','z','x'), {} ),
    '3d' : ( '3D', (
        _item('x : y : z','Positions in 3D'),
        _item('ux : uy : uz','Directions in 3D') ), {} ),
    'correlations' : ( 'Correlations', (),
                       { 'variables' : ( 'x', 'y', 'z', 'ux', 'uy', 'uz', 'ekin', 'time',
                                         'weight' ) } ),
}

#The groups shown by default:
_default_groups = ( 'spectra', 'fields' )
