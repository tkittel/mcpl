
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

#Small Tk helpers used by the parts of the GUI viewer.

__all__ = []

import weakref

from ._viewer_ui import colors, shortcut_text


def tk_modules():
    #Imported when used, since Python can come without tkinter.
    import tkinter
    from tkinter import ttk
    return tkinter, ttk

def focus_of( widget ):
    #focus_get() raises KeyError while the focus is in the list of a combobox.
    try:
        return widget.focus_get()
    except KeyError:
        return None

class GUIViewerTkCompletionList:
    def __init__( self, root, macos ):
        self._root, self._macos, self._shown = root, macos, None

    @property
    def shown( self ):
        return self._shown is not None

    @property
    def choices( self ):
        return self._shown[3]

    def open( self, w, start, choices, hint = None, on_insert = None ):
        tk, _ttk = tk_modules()
        self.close()
        top = tk.Toplevel(self._root)
        top.overrideredirect(True)
        if self._macos:
            #(else it takes the focus from the field on macOS, which closes it):
            try:
                top.tk.call('::tk::unsupported::MacWindowStyle','style',top._w,'help',
                            'noActivates')
            except tk.TclError:
                pass
        nw = max( len(n) for n, _ in choices )
        lines = [ n.ljust(nw) + '  ' + ( d or '' ) for n, d in choices ]
        if hint:
            lines, choices = [ hint, *lines ], [ None, *choices ]
        lb = tk.Listbox(top,font='TkFixedFont',height=min(12,len(lines)),
                        width=min(100,max( len(t) for t in lines )),
                        exportselection=False,activestyle='none')
        for t in lines:
            lb.insert('end',t)
        if hint:
            lb.itemconfigure(0,foreground=colors['dim'])
        lb.selection_set(1 if hint else 0)
        lb.pack()
        lb.bind('<ButtonRelease-1>',lambda _e : self.insert(w))
        top.geometry(f'+{w.winfo_rootx()}+{w.winfo_rooty() + w.winfo_height()}')
        self._shown = ( start, top, lb, choices, on_insert )

    def move( self, delta ):
        lb = self._shown[2]
        i = ( ( lb.curselection() or ( 0, ) )[0] + delta ) % lb.size()
        lb.selection_clear(0,'end')
        lb.selection_set(i)
        lb.see(i)

    def insert( self, w ):
        start, _top, lb, choices, on_insert = self._shown
        i = ( lb.curselection() or ( 0, ) )[0]
        self.close()
        w.focus_set()
        if choices[i] is None:#(the hint)
            return
        name = choices[i][0]
        text, cursor = w.get(), w.index('insert')
        w.delete(0,'end')
        w.insert(0,text[:start] + name + text[cursor:])
        w.icursor(start + len(name))
        if on_insert:
            on_insert()

    def close( self ):
        if self._shown is not None:
            self._shown[1].destroy()
            self._shown = None

def wrapped( text, font, width, nlines = 2 ):
    lines, words = [], text.split(' ')
    while words and len(lines) < nlines - 1:
        n = 1
        while n < len(words) and font.measure(' '.join(words[:n+1])) <= width:
            n += 1
        if font.measure(words[0]) > width:
            break#(a word which does not fit is elided on the last line)
        lines.append(' '.join(words[:n]))
        words = words[n:]
    if words:
        lines.append(elided(' '.join(words),font,width))
    return lines

def elided( text, font, width ):
    if font.measure(text) <= width:
        return text
    while text and font.measure(text + '\u2026') > width:
        text = text[:-1]
    return text.rstrip() + '\u2026'

def on_paste( widget, fct ):
    #Bound to the virtual events, since Cmd+V on macOS gives no key release
    #event.
    for event in ( '<<Paste>>', '<<Cut>>' ):
        widget.bind(event,lambda _e : widget.after_idle(fct),'+')

#The keys of entries which do something else than editing the text (so the
#text is not checked again after them):
command_keys = ( 'Return', 'KP_Enter', 'Escape', 'Up', 'Down', 'Tab' )

def windowing_system( widget ):
    return widget.tk.call('tk','windowingsystem')

def repaint_after_resize( root, delay = 150 ):
    #With compositing (e.g. under Wayland), parts of widgets which Tk did not
    #redraw during a resize could otherwise keep old pixels.
    pending, size = [ None ], [ None ]
    def repaint():
        pending[0] = None
        todo = [ root ]
        while todo:
            w = todo.pop()
            todo += w.winfo_children()
            if w.winfo_ismapped():
                w.event_generate('<Expose>')
    def on_configure( event ):
        if event.widget is not root or ( event.width, event.height ) == size[0]:
            return
        size[0] = ( event.width, event.height )
        if pending[0] is not None:
            root.after_cancel(pending[0])
        pending[0] = root.after(delay,repaint)
    root.bind('<Configure>',on_configure,'+')

def mnemonics( labels, preferred = None ):
    preferred = preferred or {}
    used, res = { c.lower() for c in preferred.values() }, []
    for label in labels:
        if label in preferred:
            i = label.lower().index(preferred[label].lower())
            res.append(i)
            continue
        free = [ i for i, c in enumerate(label) if c.isalpha() and c.lower() not in used ]
        starts = [ i for i in free if i == 0 or not label[i-1].isalpha() ]
        i = next( iter([ i for i in free if label[i].isupper() ] + starts + free), -1 )
        if i >= 0:
            used.add(label[i].lower())
        res.append(i)
    return res

def shortcut_name( letter, root ):
    return f'{"Cmd" if windowing_system(root) == "aqua" else "Ctrl"}+{letter.upper()}'

def shortcut_event( letter ):
    return f'<<MCPLShortcut{letter.upper()}>>'

def shortcut_keys( letter, root ):
    mods = ( 'Control', 'Alt' ) + ( ( 'Command', 'Option' ) if windowing_system(root) == 'aqua' else () )
    return [ f'<{mod}-Key-{key}>' for mod in mods for key in ( letter.lower(), letter.upper() ) ]

def bind_shortcut( root, letter, fct ):
    #Bound via a virtual event, so the keys and what they do can be tested
    #separately (also where keys can not be generated).
    tk, _ = tk_modules()
    event = shortcut_event(letter)
    for keys in shortcut_keys(letter,root):
        try:
            root.event_add(event,keys)
        except tk.TclError:#(a modifier which this Tk does not have)
            pass
    root.bind(event,lambda _e : ( fct(), 'break' )[1])

class GUIViewerTkTextSearch:
    def __init__( self, window, text, below ):
        #(below: a widget packed at the bottom of the window, which the bar is
        #shown just above):
        _, ttk = tk_modules()
        self._text, self._below, self._matches, self._i = text, below, [], -1
        self._bar = ttk.Frame(window,padding=(6,4))
        ttk.Label(self._bar,text='Find:').pack(side='left',padx=(0,4))
        self._entry = e = ttk.Entry(self._bar,width=30)
        e.pack(side='left')
        self._count = ttk.Label(self._bar,foreground=colors['dim'])
        self._count.pack(side='left',padx=(8,0))
        text.tag_configure('found',background='#fff2a8')
        text.tag_configure('found_now',background='#ffb347')
        bind_shortcut(window,'F',self.show)
        e.bind('<KeyRelease>',lambda ev : None if ev.keysym in command_keys else self._search())
        for key, step in ( ( '<Return>', 1 ), ( '<KP_Enter>', 1 ), ( '<Down>', 1 ),
                           ( '<Shift-Return>', -1 ), ( '<Up>', -1 ) ):
            e.bind(key,lambda _e, s=step : ( self._go(s), 'break' )[1])
        e.bind('<Escape>',lambda _e : ( self.hide(), 'break' )[1])

    def show( self ):
        self._bar.pack(fill='x',side='bottom',after=self._below)
        self._entry.focus_set()
        self._entry.select_range(0,'end')

    def hide( self ):
        self._bar.pack_forget()
        for tag in ( 'found', 'found_now' ):
            self._text.tag_remove(tag,'1.0','end')
        self._text.focus_set()

    def _search( self ):
        t, query = self._text, self._entry.get()
        for tag in ( 'found', 'found_now' ):
            t.tag_remove(tag,'1.0','end')
        self._matches, self._i, start = [], -1, '1.0'
        while query:
            pos = t.search(query,start,'end',nocase=True)
            if not pos:
                break
            start = f'{pos}+{len(query)}c'
            t.tag_add('found',pos,start)
            self._matches.append( ( pos, start ) )
        self._go(1)

    def _go( self, step ):
        n = len(self._matches)
        if not n:
            self._count.configure(text='not found' if self._entry.get() else '')
            return
        self._i = ( self._i + step ) % n
        pos, end = self._matches[self._i]
        self._text.tag_remove('found_now','1.0','end')
        self._text.tag_add('found_now',pos,end)
        self._text.see(pos)
        self._count.configure(text=f'{self._i + 1} of {n}')

def auto_complete( popup, w, completions, on_insert ):
    import re
    text, cursor = w.get(), w.index('insert')
    m = re.search(r'[A-Za-z_][A-Za-z0-9_.]*$',text[:cursor])
    if m is None or ( len(m.group(0)) < 2 and not m.group(0).endswith('.') ):
        return
    start, candidates = completions(text,cursor)
    candidates = [ c for c in candidates if c[0] != text[start:cursor] ]
    if candidates:
        popup.open(w,start,candidates,None,on_insert)

def wrap_to_width( label ):
    #The width must come from what the label is in: taking it from the text
    #would make the two follow each other without end.
    label.configure(width=1)
    label.bind('<Configure>',lambda e : label.configure(wraplength=max( 100, e.width - 4 )),'+')

def copy_menu( label, copy ):
    tk, _ = tk_modules()
    def show( event ):
        text = str(label.cget('text'))
        if text:
            menu = tk.Menu(label,tearoff=0)
            menu.add_command(label='Copy',command=lambda : copy(text))
            menu.tk_popup(event.x_root,event.y_root)
    for button in ( '<Button-3>', '<Button-2>', '<Control-Button-1>' ):
        label.bind(button,show)

def bind_enter( widget, fct ):
    for key in ( '<Return>', '<KP_Enter>' ):
        widget.bind(key,lambda _e : fct())

class GUIViewerTkGreyText:
    def __init__( self ):
        self._showing = set()#(the entries showing a grey text)

    def showing( self, w ):
        return w in self._showing

    def text( self, w ):
        return '' if w in self._showing else w.get()

    def set( self, w, text ):
        w.delete(0,'end')
        self._showing.discard(w)
        w.configure(foreground=colors['normal'])
        w.insert(0,text)

    def show( self, w, grey ):
        w.delete(0,'end')
        w.insert(0,grey)
        w.configure(foreground=colors['dim'])
        self._showing.add(w)

    def remove( self, w ):
        if w in self._showing:
            self.set(w,'')

    def forget( self, w ):
        self._showing.discard(w)

def arrow_image( widget ):
    #Drawn, since arrow characters are thin, and some are colour symbols on
    #macOS.
    import tkinter.font
    tk, ttk = tk_modules()
    font = tkinter.font.nametofont('TkDefaultFont')
    h = max( 9, round( 0.8 * font.metrics('ascent') ) ) | 1
    w = round( 1.2 * h )
    color = ttk.Style(widget).lookup('TButton','foreground') or 'black'
    #(as #rrggbb, as images do not take the names of system colours, like
    #SystemWindowText on Windows):
    color = '#' + ''.join( f'{c // 256:02x}' for c in widget.winfo_rgb(color) )
    img = tk.PhotoImage(width=w,height=h)
    mid, head, shaft = h // 2, ( h + 1 ) // 2, max( 2, h // 4 )
    for x in range(w):
        #(the head, a triangle as wide as half the height, then the shaft):
        half = mid * x // head if x < head else shaft // 2
        img.put(color,to=(x,mid-half,x+1,mid+half+1))
    return img

def tip( widget, name ):
    GUIViewerTkTooltip(widget,lambda : shortcut_text(name))

class GUIViewerTkTooltip:
    delay = 500#(ms)

    def __init__( self, widget, text ):
        self._widget, self._text = widget, text
        self._pending = self._window = None
        widget.bind('<Enter>',self._schedule,'+')
        for event in ( '<Leave>', '<ButtonPress>', '<KeyPress>' ):
            widget.bind(event,self._hide,'+')

    def _schedule( self, event ):
        self._hide()
        self._pending = self._widget.after(self.delay,lambda : self._show(event.x_root,event.y_root))

    def _show( self, x, y ):
        tk, ttk = tk_modules()
        self._pending = None
        text = self._text()
        if not text or not self._widget.winfo_exists():
            return
        self._window = w = tk.Toplevel(self._widget)
        w.wm_overrideredirect(True)
        ttk.Label(w,text=text,background=colors['tooltip'],relief='solid',borderwidth=1,
                  padding=(6,3),wraplength=420).pack()
        #(below and right of the mouse, but on the screen):
        w.update_idletasks()
        x = min( x + 12, w.winfo_screenwidth() - w.winfo_reqwidth() - 4 )
        if y + 20 + w.winfo_reqheight() > w.winfo_screenheight():
            y -= 10 + w.winfo_reqheight()
        else:
            y += 20
        w.wm_geometry(f'+{x}+{y}')

    def _hide( self, _event = None ):
        if self._pending is not None:
            self._widget.after_cancel(self._pending)
            self._pending = None
        if self._window is not None:
            self._window.destroy()
            self._window = None

#The layouts which follow the widths of their frames (GUIViewerTkNarrowLayout and GUIViewerTkFlow,
#which change them when Tk tells of new sizes, see settle):
_layouts = weakref.WeakSet()

def settle( root ):
    #(the layouts in the window of root, and not e.g. of a closed one):
    layouts = [ layout for layout in list(_layouts) if layout.widget.tk is root.tk ]
    for _ in range(10):
        root.update_idletasks()
        #(all fitted, also after one which changed):
        changed = [ layout._fit() for layout in layouts ]
        if not any(changed):
            return

class GUIViewerTkNarrowLayout:
    #Needed since Tk hides widgets which get no room (e.g. on small screens).
    def __init__( self, part, narrow, available = None ):
        self._part, self._narrow = part, narrow
        self.widget = part
        self._available = available or part.winfo_width
        self._wide_width, self.is_narrow = None, False
        part.bind('<Configure>',lambda _e : self._fit(),'+')
        _layouts.add(self)

    def _fit( self ):
        if not self._part.winfo_exists():
            return False
        if self._wide_width is None:
            self._wide_width = self._part.winfo_reqwidth()
        narrow = self._available() < self._wide_width
        if narrow == self.is_narrow:
            return False
        self.is_narrow = narrow
        self._narrow(narrow)
        return True

class GUIViewerTkFlow:
    def __init__( self, frame, style = None, pad = 10 ):
        self.frame, self._style, self._pad = frame, style, pad
        self.widget = frame
        self._items, self._rows, self._width = [], [], None
        frame.bind('<Configure>',lambda _e : self.layout(),'+')
        _layouts.add(self)

    def set( self, items ):
        self._items = list(items)
        self._relayout()
        #(again when the sizes of new items are known, which Tk computes when
        #idle, e.g. of frames):
        self.frame.after_idle(self._relayout)

    def _relayout( self ):
        if self.frame.winfo_exists():
            self._width = None
            self.layout()

    def _fit( self ):
        return self.frame.winfo_exists() and self.layout()

    def layout( self ):
        _, ttk = tk_modules()
        width = self.frame.winfo_width()
        if width == self._width:
            return False
        self._width = width
        if width <= 1:#(not shown yet: in one row)
            width = 10**9
        for row in self._rows:
            row.destroy()#(which unpacks the items in it)
        self._rows, x = [], width
        for w in self._items:
            need = w.winfo_reqwidth() + self._pad
            if x + need > width and ( x > 0 or not self._rows ):
                row = ttk.Frame(self.frame,**( { 'style' : self._style } if self._style else {} ))
                row.pack(fill='x',anchor='w')
                self._rows.append(row)
                x = 0
            w.pack(in_=self._rows[-1],side='left',padx=(0,self._pad))
            w.lift()#(above the row, which is made after it)
            x += need
        return True
