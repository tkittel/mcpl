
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

#The terminal viewer without the terminal itself (see _termviewercurses):
#the handling of keys, the editing of fields, and the texts it shows.

__all__ = []

from ._viewer_ui import (
    History,
    apply_text,
    check_text,
    complete_text,
    field_names,
    file_prompts,
    labelled,
    menu_fields,
    plot_of,
    scale_keys,
    shortcut_text,
)


def label_segments( label, keypos ):
    a, b, c = labelled(label,keypos)
    return [ ( a, 'normal' ), ( b, 'key' ), ( c + ': ', 'normal' ) ]

def action_button( label, keypos ):
    a, b, c = labelled(label,keypos)
    return [ ( '[' + a, 'normal' ), ( b, 'key' ), ( c + ']', 'normal' ) ]

def popup_lines( editor, maxrows ):
    first, rows = popup_rows(editor,maxrows)
    choices = editor.choices
    nw = max( len(name) for name, _ in choices )
    texts = [ name.ljust(nw) + '  ' + ( descr or '' ) for name, descr in choices[first:first+rows] ]
    count = f'{editor.selected+1}/{len(choices)}' if rows < len(choices) else None
    return first, texts, count

def popup_rows( editor, maxrows ):
    n = len(editor.choices)
    rows = max( 1, min( n, maxrows ) )
    return min( max( 0, editor.selected - rows + 1 ), n - rows ), rows

def editor_for( viewer, action ):
    if action in field_names:
        return TermViewerLineEditor(viewer,action)
    if action == 'write':
        return TermViewerLineEditor(viewer,'write',viewer.suggested_filename())
    if action == 'state':
        return TermViewerLineEditor(viewer,'state',viewer.suggested_state_filename())
    if action == 'change':
        key = viewer.views[viewer.current][0]
        if plot_of(key) is not None:
            return TermViewerLineEditor(viewer,'plot',replaces=key)
    return None

class TermViewerLogic:
    def __init__( self, viewer ):
        self.v = viewer
        self.editor = None
        #(the editor which asks whether to overwrite a file, if any; the
        #question is dropped when the editor is closed or replaced):
        self.overwrite = None
        self.message, self.message_style = '', 'normal'
        self.hover = None
        self.show_help = False

    def status_text( self, hover ):
        return self.message or ( shortcut_text(hover) if hover is not None else '' )

    def set_message( self, text, ok = True ):
        self.message, self.message_style = text, 'normal' if ok else 'error'

    def view_changed( self ):
        pass

    def editor_key( self, k ):
        confirmed = self.overwrite is not None and self.overwrite is self.editor
        self.overwrite = None
        if confirmed:
            if k.lower() != 'y':
                self.set_message('')
                return False
            r = 'apply'
        else:
            r = self.editor.key(k)
            question = ( overwrite_question(self.v,self.editor.field,self.editor.text)
                         if r == 'apply' else None )
            if question is not None:
                self.overwrite = self.editor
                self.set_message(f'{question} (y/n)')
                return False
        if r == 'cancel':
            self.editor = None
        elif r == 'apply':
            done, msg, replot = apply_editor(self.v,self.editor,confirmed)
            self.set_message(msg,done)
            if done:
                self.editor = None
            if replot:
                self.view_changed()
            return replot
        return False

    def scale_key( self, k, key = None ):
        option = scale_keys.get(k.lower())
        if option is None:
            return False
        self.set_message(*reversed(self.v.toggle_scale(option,key)))
        return True

    def do( self, action ):
        v = self.v
        self.set_message('')
        if action in ( 'previous', 'next' ):
            v.select(v.current + ( -1 if action == 'previous' else 1 ))
            self.view_changed()
        elif action in ( 'move_up', 'move_down' ):
            v.move(-1 if action == 'move_up' else 1)
        elif action == 'write' and not v.changes_particles:
            self.set_message(v.nothing_to_write,False)
        elif action == 'help':
            self.show_help = True
        elif action == 'quit':
            return 'quit'
        else:
            self.editor = editor_for(v,action)
            return action if self.editor is None else None
        return None

def apply_editor( viewer, editor, allow_overwrite = False ):
    return apply_text(viewer,editor.field,editor.text,editor.replaces,allow_overwrite)

def overwrite_question( viewer, field, text ):
    if field not in file_prompts:
        return None
    existing = viewer.file_to_overwrite(field,text.strip())
    return None if existing is None else f'Overwrite {existing}?'

class TermViewerLineEditor:
    def __init__( self, viewer, field, text = None, replaces = None ):
        #(replaces: the key of the view of the plot changed by the text of a
        #plot field, which removes it when empty):
        self.viewer, self.field, self.replaces = viewer, field, replaces
        self.text = ( plot_of(replaces) if replaces is not None else
                      viewer.field_text(field) if text is None else text )
        self.cursor = len(self.text)
        self._hist = History(viewer,field)
        self.choices = []#(completions shown, when Tab gives several)
        self.selected = 0#(index of the chosen one)
        self.choice_start = 0#(position in the text of the name they complete)
        #Fields with few values are a menu of them (choices, which Enter applies):
        self.menu = field in menu_fields
        if self.menu:
            self.choices = viewer.complete(field,'')[1]
            names = [ name for name, _ in self.choices ]
            self.selected = names.index(self.text) if self.text in names else 0
        self._recheck()

    def _recheck( self ):
        self.ok, self.message = check_text(self.viewer,self.field,self.text,self.replaces)

    @property
    def hint( self ):
        if self.field in file_prompts:
            return None
        return self.viewer.hint(self.field,self.text,self.cursor)

    def key( self, key ):
        t, c = self.text, self.cursor
        if self.menu:
            if key in ( 'Up', 'Down' ):
                self.selected = ( self.selected + ( -1 if key == 'Up' else 1 ) ) % len(self.choices)
            elif key == 'Enter':
                self.text = self.choices[self.selected][0]
                self._recheck()
                return 'apply'
            elif key == 'Esc':
                return 'cancel'
            return None
        if self.choices:
            if key in ( 'Up', 'Down' ):
                n = len(self.choices)
                self.selected = ( self.selected + ( -1 if key == 'Up' else 1 ) ) % n
                return None
            if key in ( 'Enter', 'Tab' ):
                name = self.choices[self.selected][0]
                self.text = t[:self.choice_start] + name + t[c:]
                self.cursor = self.choice_start + len(name)
                self.choices = []
                self._recheck()
                return None
            if key == 'Esc':
                self.choices = []
                return None
        if key == 'Enter':
            return 'apply'
        if key == 'Esc':
            return 'cancel'
        self.choices = []
        if key == 'Left':
            self.cursor = max( 0, c - 1 )
        elif key == 'Right':
            self.cursor = min( len(t), c + 1 )
        elif key == 'Home':
            self.cursor = 0
        elif key == 'End':
            self.cursor = len(t)
        elif key == 'Backspace':
            if c > 0:
                self.text, self.cursor = t[:c-1] + t[c:], c - 1
        elif key == 'Delete':
            self.text = t[:c] + t[c+1:]
        elif key in ( 'Up', 'Down' ):
            text = self._hist.step( -1 if key == 'Up' else 1 )
            if text is not None:
                self.text, self.cursor = text, len(text)
        elif key == 'Tab':
            self.text, self.cursor, choices, start = complete_text(self.viewer,self.field,
                                                                   self.text,self.cursor)
            if choices:
                self.choices, self.selected, self.choice_start = choices, 0, start
        elif isinstance(key,str) and len(key) == 1 and ' ' <= key <= '~':
            self.text, self.cursor = t[:c] + key + t[c:], c + 1
        else:
            return None
        self._recheck()
        return None
