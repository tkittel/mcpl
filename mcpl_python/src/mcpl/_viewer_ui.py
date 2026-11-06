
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

#What all front ends of the viewer show and do, so they behave the same.

__all__ = []

from ._helptext import plain_text
from ._viewer_stdviews import _default_groups, _field_titles

#The fields, in the order they are shown: (field of the Viewer, label, key,
#position of the key in the label or None if it is not in it, text shown when
#the field is empty):
fields = ( ( 'skip', 'Skip', 's', 0, '0' ),
           ( 'limit', 'Limit', 'i', 1, 'all' ),
           ( 'groups', 'Plot groups', 'c', None, ','.join(_default_groups) ),
           ( 'edit', 'Edit', 'e', 0, 'all particles, no changes' ),
           ( 'plot', 'Add plot', 'a', 0, 'e.g. hypot(x,y)/cm;logy' ) )
field_names = tuple( f[0] for f in fields )

#What the fields are, for the hover texts:
field_descriptions = {
    'skip' : 'the number of particles at the start of the file which are left out',
    'limit' : 'the largest number of particles to use, after those skipped',
    'groups' : 'the groups of plots shown, chosen from a menu',
    'edit' : ( 'statements separated by ";", executed in order: filter conditions keeping'
               ' the particles for which they are true, and changes of the particles' ),
    'plot' : 'a histogram string of a new plot',
}

#The fields shown on the same line (the short ones together):
field_rows = ( ( 'skip', 'limit', 'groups' ), ( 'edit', ), ( 'plot', ) )
assert [ f for row in field_rows for f in row ] == [ f[0] for f in fields ]

#The fields chosen from a menu (see TermViewerLineEditor):
menu_fields = ( 'groups', )

#The other actions: (action, label, keys, position of the key in the label):
actions = ( ( 'write', 'Write file...', ( 'w', ), 0 ),
            ( 'state', 'Save viewer state...', ( 'v', ), 5 ),
            ( 'help', 'Help', ( 'h', '?', 'F1' ), 0 ),
            ( 'quit', 'Quit', ( 'q', ), 0 ) )

#The actions of the terminal viewer only (as the others, shown after them):
terminal_actions = ( ( 'gui_plot', 'Open plot in a window', ( 'o', ), 0 ),
                     ( 'gui_viewer', 'Open in GUI viewer', ( 'g', ), 8 ) )

#The keys for log scales of the shown plot (as the keys of matplotlib):
scale_keys = { 'l' : 'logy', 'k' : 'logx' }

#The actions asking for a file name, with the label of its field:
file_prompts = { 'write' : 'Write to: ', 'state' : 'Save to: ' }

#Keys of the views (in addition to clicking on them), as given by the front
#ends: MoveUp and MoveDown are Up and Down with Shift, Ctrl, Alt, or the
#Windows/Command key (any of them, as window managers take some):
view_keys = { 'Up' : 'previous', 'Down' : 'next', 'MoveUp' : 'move_up',
              'MoveDown' : 'move_down' }

def key_action( key, terminal = False ):
    if key in view_keys:
        return view_keys[key]
    if key == 'Enter':
        return 'change'#(of the shown plot)
    if len(key) == 1:
        key = key.lower()#(the keys of letters work with Shift or Caps Lock too)
    for f, _, k, _, _ in fields:
        if key == k:
            return f
    for a, _, keys, _ in actions + ( terminal_actions if terminal else () ):
        if key in keys:
            return a
    return None

def shortcut_text( name ):
    for f, label, k, _, _ in fields:
        if f == name:
            return ( f'{label}: {field_descriptions[f]} (key {k};'
                     f' {", ".join( f"{key} {does}" for key, does in field_keys(f) )})' )
    for a, label, keys, _ in actions + terminal_actions:
        if a == name:
            return f'{label.rstrip(".")}: press {" or ".join(keys)}'
    return tips.get(name,'')

#The tooltips of the buttons and other parts of the GUI viewer (see
#shortcut_text), and of the list of plots of the terminal viewer:
tips = {
    'menu' : 'Menu: open another file, save the viewer state, and quit (press m)',
    'help_menu' : 'Help: the viewer, the expressions, the cache, and MCPL (press h)',
    'new_plot' : 'New plot: press a',
    'remove_plot' : 'Remove plot: remove the shown custom plot, or give up a new plot (press Delete)',
    'plot_code' : ( 'Show plot code: the command of mcpltool, and the Python code, making the'
                    ' shown plot (or the plots of the shown overview)' ),
    'apply' : 'Apply what is typed (or press Enter)',
    'examples' : 'Examples of plot expressions, which can be used in the field',
    'write_code' : ( 'Show code: the command of mcpltool, and the Python, C++, and C code,'
                     ' writing the edited particles to a new file' ),
    'compose' : ( 'Open Composer: build the edit part by part with menus (filter'
                  ' conditions, changes, rotations, or aligning), seeing the particles left'
                  ' after each part (press c)' ),
    'views' : 'Groups of plots: click on one to show its overview, or press Up and Down',
    'plot_list' : 'Plots: click on one to show it, or press Up and Down',
    'back' : 'Back to the overview: press b, or right-click the plot',
    'cache' : ( 'Cache: the memory for the particles which are read, which decides how'
                ' many of them the plots use (click to change it)' ),
    'advanced' : ( 'Advanced: show the plot expression instead of the axes and settings'
                   ' (the histogram string of the plot, which has them all)' ),
    'most' : 'Show the variables with the strongest correlations, or all of them again',
    'line_on' : 'Use this part (parts switched off are kept, but not used)',
    'line_up' : 'Move this part up',
    'line_down' : 'Move this part down',
    'line_delete' : 'Delete this part',
    'add_line' : 'Add a new part at the end (press Alt+A)',
    'line_kind' : 'What this part does: a filter condition, a change, a rotation, aligning, a variable, or an expression typed in',
    'compose_apply' : 'Apply the parts to the edit (or press Enter in a part)',
    'compose_help' : 'How to write the statements of edits, with examples',
    'close' : 'Close the window (what is not applied is kept for the next time)',
    'copy' : 'Copy this to the clipboard',
    'exact_code' : ( 'Code using only the particles which the plots of the viewer use (those'
                     ' which fit in its cache), giving exactly the same plots' ),
    'browse' : 'Choose the name of the file in a file dialog',
    'write_here' : 'Write the edited particles to this file (or press Enter)',
    'write_open' : 'Write the file, and show it in the viewer',
    'details' : 'The help of these expressions (press m)',
}

#The look of the GUI viewer (for toolkits with colours): the
#colours of the line of messages and of the marks of the checks, of the
#highlighted code (see _viewer_code.highlight), of the cards of the views (see
#GUIViewerLogic.cards, where the shown card is marked in the accent colour),
#and of the parts below the plot (that of the shown plot, tinted, and that of
#the edit):
colors = { 'normal' : 'black', 'dim' : '#777777', 'ok' : '#2ca02c', 'error' : '#d62728',
           'filling' : '#9467bd', 'tooltip' : '#ffffe8' }
code_styles = { 'comment' : { 'foreground' : '#6a737d' },
                'string' : { 'foreground' : '#067d17' },
                'keyword' : { 'foreground' : '#0033b3' },
                'number' : { 'foreground' : '#1750eb' },
                'preprocessor' : { 'foreground' : '#9e5b00' },
                'option' : { 'foreground' : '#871094' } }
card_colors = { 'bg' : '#eef1f5', 'card' : '#ffffff', 'selected' : '#e2ebf6',
                'border' : '#d5dbe3', 'accent' : '#2f5f8f', 'text' : '#1d2733',
                'dim' : '#7a8594', 'badge' : '#dfe7f1', 'overview' : '#d3e0ef',
                'stack' : '#b9c9dc' }
part_colors = { 'Plot' : card_colors['selected'], 'Particles' : card_colors['bg'] }
#(the colour of the thicker line around what edits the particles, the part of
#the edit and the Composer: a slate blue of the MCPL logo):
edit_color = '#6e87a4'

#The settings of the shown plot in the GUI viewer (see
#GUIViewerLogic.plot_controls), for 1D histograms, bar charts, and 2D histograms:
#(option, label, choices), with the choices as (shown text, value of the
#option: None if it is not given, True if it is given without a value), or
#None for a text field:
#(the choices of the log options, of which auto is the default):
_scale = ( ( 'auto', None ), ( 'log', True ), ( 'linear', '0' ) )
_count = ( 'unweighted', 'Count', ( ( 'weights', None ), ( 'particles', True ) ) )
#(the particle types of the file, see GUIViewerLogic.type_choices):
_only = ( 'display_edit', 'Display edit', 'types' )
#(a curve of each particle type by default, see _histstring._display_by, or
#of each value of an expression written in the menu):
display_by_choices = ( ( 'particle type', None ), ( 'single', 'single' ) )
_by = ( 'display_by', 'Display by', display_by_choices )
#(the settings of plots in whose menus an expression can be written, with the
#choice for it, its hint, and the field whose completions and hints it has):
written_options = {
    'display_by' : ( 'Type expression...', ( 'Type what to show a curve of each value of,'
                                             ' e.g. x > 0cm or userflags, and press Enter' ),
                     'plot' ),
    'display_edit' : ( 'Type expression...', ( 'Type an edit of the particles shown,'
                                               ' e.g. ekin > 1MeV, and press Enter' ), 'edit' ) }
plot_controls = {
    '1d' : ( ( 'logx', 'X scale', _scale ), ( 'logy', 'Y scale', _scale ), _by,
             _count, ( 'bins', 'Bins', None ), ( 'range', 'Range', None ), _only ),
    'bar' : ( ( 'logy', 'Scale', _scale ), _count, ( 'bar', 'Bars', None ), _only ),
    '2d' : ( ( 'logz', 'Colour scale', _scale ),
             ( 'equal', 'Aspect', ( ( 'auto', None ), ( 'equal', True ) ) ), _count,
             ( 'bins', 'Bins', None ), ( 'xrange', 'X range', None ),
             ( 'yrange', 'Y range', None ), _only ),
    '3d' : ( _by, ( 'unweighted', 'Sample by', ( ( 'weights', None ), ( 'particles', True ) ) ),
             ( 'equal', 'Aspect', ( ( 'auto', None ), ( 'equal', True ) ) ),
             ( 'maxpoints', 'Max points', None ), _only ),
}

def quantity_plot( text ):
    t = text.strip()
    return next( ( p for name, p in quantities if t in ( name, p.split(';')[0] ) ), t )

#The quantities offered when adding a plot in the GUI viewer (as the
#start of a histogram string), besides any expression:
#(the titles of fields, as in the cards, see _viewer_stdviews._field_titles):
quantities = tuple( ( title or _field_titles[p.split(';')[0]], p ) for title, p in (
    ( None, 'ekin' ), ( None, 'wavelength' ), ( None, 'time' ),
    ( None, 'x' ), ( None, 'y' ), ( None, 'z' ), ( None, 'ux' ), ( None, 'uy' ), ( None, 'uz' ),
    ( 'Angle to z axis', 'angle(dir,(0,0,1))/deg' ), ( 'Distance to z axis', 'hypot(x,y)' ),
    ( None, 'weight' ), ( None, 'pdgcode;bar' ), ( None, 'userflags;bar' ) ) )

#(the choices of quantities in menus, as (text, expression)):
#(the first line of the lists of the axes, saying that they also take
#expressions, which only puts the cursor in the field when chosen):
axis_hint = 'or type any expression, like ekin/meV or x/cm + y/cm'
quantity_choices = tuple( ( f'{name}:  {p.split(";")[0]}', p.split(';')[0] )
                          for name, p in quantities )

#(where the groups of plots are chosen, in the GUI viewer):
groups_hint = ( 'The groups of plots are in the list of groups: the inactive ones (in grey)'
                ' are activated with a click' )

#The titles of the examples of expressions (see _exprhelp.examples), and the
#topics of the examples of the fields:
example_titles = { 'hist' : 'Examples of plot expressions' }
example_topics = { 'shown_plot' : 'hist' }
#(the titles of their help, see GUIViewerLogic.help_topics):
help_titles = { 'edit' : 'Edit expressions', 'hist' : 'Plot expressions' }

def group_of( key ):
    return key[9:] if key is not None and key.startswith('overview:') else None

def plot_of( key ):
    for prefix in ( 'plot:', 'custom:' ):
        if key is not None and key.startswith(prefix):
            return key[len(prefix):]
    return None

#The fields with Tab completion of names:
completing_fields = ( 'edit', 'plot' )

def field_keys( field, tab = True ):
    if field in menu_fields:
        return [ ( 'Up/Down', 'choose' ), ( 'Enter', 'applies' ), ( 'Esc', 'cancels' ) ]
    res = [ ( 'Enter', 'applies' ) ]
    if tab and field in completing_fields:
        res.append( ( 'Tab', 'completes' ) )
    if field not in file_prompts:
        res.append( ( 'Up/Down', 'for earlier texts' ) )
    return res + [ ( 'Esc', 'cancels' ) ]

def field_hint( field, viewer = None ):
    short = { 'applies' : 'apply', 'completes' : 'complete', 'cancels' : 'cancel',
              'for earlier texts' : 'earlier texts' }
    tab = viewer is None or not viewer.tab_used
    keys = '   '.join( f'{key}: {short.get(does,does)}' for key, does in field_keys(field,tab) )
    return f'Statements are separated by ";"   {keys}' if field == 'edit' else keys

def hint_line( editor, popup = False ):
    if editor is None:
        return '', 'dim'
    if editor.menu and popup:
        return field_hint(editor.field,editor.viewer), 'dim'
    if editor.choices:
        if popup:
            return 'Up/Down: choose   Enter or Tab: insert   Esc: close', 'dim'
        return '  '.join( f'[{n}]' if i == editor.selected else n
                          for i, (n, _) in enumerate(editor.choices) ), 'dim'
    if editor.replaces is not None and not editor.text.strip():
        return remove_plot_hint, 'dim'
    tab = ( '  (Tab: complete)' if editor.field in completing_fields
            and not editor.viewer.tab_used else '' )
    line = check_line(editor.ok,editor.message,editor.hint)
    if line is not None:
        return line[0] + tab, line[1]
    return field_hint(editor.field,editor.viewer), 'dim'

#(the hint while the text of a custom plot is empty):
remove_plot_hint = 'Enter: remove this plot   Esc: cancel'

def check_line( ok, message, hint ):
    if not ok and message:
        return message, 'error'
    if hint:
        return 'hint: ' + hint, 'dim'
    return None

#The help of the viewer, as blocks (see _helptext), and as plain text:
help_blocks = (
    ( 'text', '''The viewer shows the particles of an MCPL file in groups of plots (in the
GUI viewer with an overview of each group: its plots together, or a correlation plot of
the fields). The plots are histograms of expressions (as for
mcpltool -H). New plots are added to the custom group, where they can be changed,
removed, and reordered (changing a plot of the other groups copies it there).
Plots are updated while the file is read, and are complete when the reading
is done.''' ),
    ( 'gap', ),
    ( 'section', 'Keys' ),
    ( 'key', 'Up, Down', ( 'Show the previous or next view (in the GUI viewer: the'
      ' previous or next group, or plot of the overview of the shown plot).' ) ),
    ( 'key', 'b', ( 'Back to the overview of the shown plot (in the GUI viewer; a right click on'
      ' the plot does the same).' ) ),
    ( 'key', 'Shift+Up, Shift+Down', ( 'Move the shown plot up or down (in the terminal viewer,'
      ' also with Ctrl, Alt, or the Windows or Command key instead of Shift; in the GUI viewer,'
      ' with the menu of the plot in its overview: right click).' ) ),
    ( 'key', 'PgUp, PgDn', ( 'Scroll plots which are taller than the terminal (in the'
      ' terminal viewer).' ) ),
    ( 'key', 's, i', ( 'Skip particles at the start of the file, or limit the number of particles'
      ' used (like the -s and -l options).' ) ),
    ( 'key', 'e', ( 'Edit the particles with statements executed in order, keeping those for'
      ' which filter conditions are true and changing them, e.g. pdgcode == neutron; z += 1cm (like'
      ' -e, see mcpltool -e help).' ) ),
    ( 'key', 'a', ( 'Add a plot of an expression, with options as for mcpltool -H, e.g.'
      ' hypot(x,y)/cm;logy (see mcpltool --hist-help).' ) ),
    ( 'key', 'c', ( 'Choose the groups of plots shown, from a menu (in the terminal viewer;'
      ' the custom plots are kept). In the GUI viewer, where groups are activated in the list'
      ' of groups at the left, c opens the Composer, which builds the edit from menus.' ) ),
    ( 'key', 'Delete', ( 'Remove the shown custom plot, or deactivate the shown group (in the'
      ' GUI viewer).' ) ),
    ( 'key', 'm, Ctrl+O', ( 'Open the menu, or open another MCPL file (in the GUI'
      ' viewer; Command+O on macOS).' ) ),
    ( 'key', 'Enter', 'Change the shown plot (an empty text removes a custom plot).' ),
    ( 'key', 'w', ( 'Write the edited particles to a new file (compressed if its'
                    ' name ends with .mcpl.gz). An existing file is only overwritten after'
                    ' asking.' ) ),
    ( 'key', 'v', ( 'Save the state of the viewer (the settings and plots) in a file, which'
      ' mcpltool -w FILE.json FILE (or -t FILE.json FILE) opens again.' ) ),
    ( 'key', 'l, k', ( 'Log or linear y or x axis of the plot: its option logy or logx (in an'
      ' overview of the GUI viewer, of the plot under the mouse).' ) ),
    ( 'key', 'o', ( 'Open the plot in a window (in the terminal viewer; the window shows'
      ' the plot as it is, and stays open).' ) ),
    ( 'key', 'g', ( 'Open the GUI viewer, in the same state (in the terminal viewer; it'
      ' stays open, and the terminal viewer goes on).' ) ),
    ( 'key', 'h, ?, F1', 'Show this help.' ),
    ( 'key', 'q', 'Quit, and print the command to open the viewer again as it is.' ),
    ( 'gap', ),
    ( 'text', '''In the fields: Enter applies the text, Tab completes names, Up and Down show
earlier texts, and Esc cancels. In the GUI viewer, a changed text is also
applied with its Apply button, or by clicking elsewhere in the window. Texts are
checked while they are typed. When Tab shows several completions, Up and Down
choose one, Enter or Tab inserts it, and Esc closes them.''' ),
)
help_text = plain_text(help_blocks)

def closing_text( viewer, option = '-w' ):
    return f'Command to launch viewer with same state:\n\n  {viewer.commands(option)["view"]}\n'

def labelled( label, keypos ):
    if keypos is None:
        return label, '', ''
    return label[:keypos], label[keypos:keypos+1], label[keypos+1:]

#The functions below are the behaviour of the fields, for all front ends
#(with a TermViewerLineEditor, or with the text fields of a GUI toolkit):

def check_text( viewer, field, text, replaces = None ):
    if field in file_prompts:
        return bool(text.strip()), ''
    if replaces is not None and not text.strip():
        return True, ''
    return viewer.check(field,text)

def apply_text( viewer, field, text, replaces = None, allow_overwrite = False ):
    #Returns (done, message, replot). Existing files are only overwritten
    #with allow_overwrite (see overwrite_question).
    if field == 'write':
        ok, msg = viewer.try_write(text.strip(),allow_overwrite)
        return ok, msg if ok else f'Not written: {msg}', False
    if field == 'state':
        ok, msg = viewer.try_save_state(text.strip(),allow_overwrite)
        return ok, msg if ok else f'Not saved: {msg}', False
    if replaces is not None:
        ok, msg = viewer.change_plot(replaces,text)
    else:
        ok, msg = viewer.set(field,text)
    return ok, msg, ok

def complete_text( viewer, field, text, cursor ):
    import os
    if field in file_prompts:
        return text, cursor, [], cursor
    viewer.tab_used = True
    start, cands = viewer.complete(field,text,cursor)
    if not cands:
        return text, cursor, [], start
    names = [ n for n, _ in cands ]
    common = os.path.commonprefix(names)
    #(the common start only if it continues what is typed, which names matched
    #by a later part, see Viewer.complete, need not do):
    if len(cands) == 1 or ( len(common) > cursor - start
                            and common.startswith(text[start:cursor]) ):
        insert = names[0] if len(cands) == 1 else common
        text, cursor = text[:start] + insert + text[cursor:], start + len(insert)
    return text, cursor, ( cands if len(cands) > 1 else [] ), start

class History:
    def __init__( self, viewer, field ):
        self._hist = [] if field in file_prompts else viewer.history(field)
        self._pos = len(self._hist)

    def step( self, delta ):
        if not self._hist:
            return None
        self._pos = max( 0, min( len(self._hist), self._pos + delta ) )
        return self._hist[self._pos] if self._pos < len(self._hist) else ''

#Numbers in the texts of the viewers:

def count_text( n ):
    return f'{n:,}'

def number_text( x ):
    if float(x).is_integer() and abs(x) < 1e15:
        return count_text(int(x))
    return f'{x:.6g}'

#The particles kept in memory by the viewer (see Viewer.cache_info), with the
#button and the menu of the GUI viewer:

def _bytes( n ):
    if n >= 1e9:
        return f'{n/1e9:.2g} GB' if n < 1e10 else f'{n/1e9:.0f} GB'
    return f'{n/1e6:.0f} MB' if n >= 1e6 else f'{n/1e3:.0f} kB'

def _used_text( n, nrange ):
    if n >= nrange:
        return f'all {count_text(nrange)} particles'
    return f'the first {count_text(n)} of {count_text(nrange)} particles'

def cache_text( info ):
    if info['limit'] is None:
        return 'no cache', 'all'
    n, nused = info['nrange'], info['nused']
    #(rounded down, so 100% means all of them):
    percent = '100%' if nused >= n else f'{100 * nused // n}%' if 100 * nused >= n else '<1%'
    state = 'filling' if info['filling'] else 'all' if info['fits'] else 'cut'
    return f'cache: {_bytes(info["cached"])} ({percent})', state

#The cache limits offered (in bytes, None for no cache):
cache_presets = ( 5e6, 20e6, 100e6, 500e6, 2e9, 5e9, 10e9, None )

#The cache limit (in bytes) unless one is chosen:
default_cache_limit = 100e6

def used_particles( n, size, limit ):
    if limit is None or n * size <= limit:
        return n
    return max( 1, int( limit // size ) )

#The title of the menu of the cache (see cache_menu):
cache_menu_title = 'Memory for the particles used by the plots (counted before the edit):'

def cache_menu( info ):
    entries, n = [], info['nrange']
    for limit in cache_presets:
        if limit is None:
            label = 'No memory cache (refreshing plots from file on each change)'
            fits = True
        else:
            used = used_particles(n,info['size'],limit)
            fits = n * info['size'] <= limit
            label = f'Max {_bytes(limit)}: {_used_text(used,n)}'
            if not fits:
                label += f' ({100.0*used/max(1,n):.2g}%)'
        entries.append( ( label, limit, limit == info['limit'], fits ) )
    return entries

def cache_line( info ):
    if info['fits']:
        return f'The plots use all {count_text(info["nrange"])} particles'
    return ( f'The plots use the first {count_text(info["nused"])} of the'
             f' {count_text(info["nrange"])} particles'
             ' (those in the cache), but new files get all' )

def about_blocks():
    from ._common import __version__
    repo = 'https://github.com/mctools/mcpl'
    return (
        ( 'text', f'MCPL (Monte Carlo Particle Lists), version {__version__}.' ),
        ( 'text', 'The documentation is on the website: https://mctools.github.io/mcpl/' ),
        ( 'text', 'To help MCPL developments you can:' ),
        ( 'bullet', f'Post ideas and questions on {repo}/discussions' ),
        ( 'bullet', f'Submit issues or feature requests on {repo}/issues' ),
        ( 'bullet', 'Help add MCPL support to your favourite Monte Carlo code' ),
        ( 'bullet', f'Give it a star on GitHub: {repo}' ) )

#The help about the cache (see cache_menu), as blocks (see _helptext):
cache_blocks = (
    ( 'text', ( 'The viewer keeps the particles it reads in memory (the cache), so it does'
      ' not need to read the file again when the plots or the edit change.' ) ),
    ( 'gap', ),
    ( 'section', 'The memory limit' ),
    ( 'text', ( 'The button at the top right shows the memory used, and its menu sets the'
      f' limit ({_bytes(default_cache_limit)} unless chosen). The memory is counted for the'
      ' particles before the edit.' ) ),
    ( 'key', 'Green', 'All particles fit: the plots use all of them.' ),
    ( 'key', 'Red', ( 'Not all particles fit: the plots use only the first ones, those which'
      ' fit, and the others are not read, so the viewer stays fast. The numbers of'
      ' particles kept by the edit are then estimates (marked \u2248).' ) ),
    ( 'key', 'Purple', 'The particles are being put in the cache.' ),
    ( 'key', 'No cache', 'All particles are read from the file again for each change.' ),
    ( 'gap', ),
    ( 'section', 'New files' ),
    ( 'text', ( 'New MCPL files always get all particles of the skip, limit, and edit,'
      ' whatever the memory limit.' ) ),
)

#The settings of the overviews of the standard groups (see
#GUIViewerLogic.overview_controls), as name -> label:
overview_controls = { 'particle_type' : 'Display only', 'display_by' : 'Display by',
                      'variables' : 'Variables' }

#The button of the settings of correlation plots choosing the variables with the
#strongest correlations, and then all of them again (see
#GUIViewerLogic.overview_controls):
most_correlated, all_variables = 'Most correlated', 'All variables'

def type_choices( found ):
    from ._particles import _particle_text
    types = found['types']
    total = sum( w for _, w in types ) or 1.0
    return [ ( particle_type_text(_particle_text(pdg),w / total), pdg ) for pdg, w in types ]

def particle_type_text( name, fraction ):
    if name is None:
        return 'all'
    return f'{name} ({100*fraction:.0f}%)' if fraction >= 0.01 else f'{name} (<1%)'

def variable_text( expr, constant ):
    return expr if constant is None else f'{expr}: all {constant}'

#Shown instead of the plot while a new plot is made (in the GUI viewer, see
#GUIViewerLogic.on_new_plot):
new_plot_hints = """New plot: choose or type what to plot below, and press Enter

\u2022  Choose a quantity in the list of an axis, or type any expression
\u2022  Tab completes the names of fields, units, and functions
\u2022  Add a Y axis for a 2D histogram, and also a Z axis for a 3D plot
\u2022  mcpltool -p help lists all names, and the ? button of Advanced shows examples"""
