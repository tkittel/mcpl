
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

#Logic of the GUI viewer, independent of the GUI toolkit, and the interface
#which its front ends implement, so the logic can be tested without a display.

__all__ = []

from . import _viewer_ui as ui
from ._common import MCPLError
from ._viewer_stdviews import custom_key, custom_title


def _axes_problem( axes ):
    if any( ':' in a for a in axes ):
        return ( 'Each axis has one expression: use the fields of the Y and Z axes for 2D'
                 ' histograms and 3D plots (or "Advanced" for the plot expression)' )
    if axes[2] and not axes[1]:
        return 'Choose the Y axis too for a 3D plot (or empty the Z axis)'
    return None


class GUIViewerCard:
    #The keys of cards which are not views start with "info:".
    __slots__ = (
        'badges',
        'group',
        'image',
        'inactive',
        'key',
        'name',
        'removable',
        'remove_text',
        'status' )

    def __init__( self, key, name, *, group = None, badges = (), status = None,
                  image = False, removable = False, remove_text = None, inactive = False ):
        self.key, self.name, self.group, self.badges = key, name, group, list(badges)
        self.status, self.image, self.inactive = status, image, inactive
        self.removable, self.remove_text = removable, remove_text

    def _values( self ):
        return tuple( getattr(self,n) if n != 'badges' else tuple(self.badges)
                      for n in self.__slots__ )

    def __eq__( self, other ):
        return isinstance(other,GUIViewerCard) and self._values() == other._values()

    def __hash__( self ):
        return hash(self._values())

    def __repr__( self ):
        return f'Card({self.key!r}, {self.name!r})'

class GUIViewerFrontend:
    def show_views( self, cards ):
        raise NotImplementedError

    def show_status( self, first, second ):
        raise NotImplementedError

    def show_field( self, field, text ):
        #Without calling on_field_edited.
        raise NotImplementedError

    def show_plot_field( self, text, axes ):
        #text None: the shown view is not a plot, so the fields are disabled.
        raise NotImplementedError

    def show_line( self, text, style ):
        #style is 'normal', 'dim', 'ok', or 'error'.
        raise NotImplementedError

    def show_controls( self, controls ):
        raise NotImplementedError

    def show_overview_controls( self, controls ):
        pass

    def show_title( self, filename ):
        pass

    def show_enabled( self, action, enabled ):
        pass

    def show_check( self, field, ok ):
        raise NotImplementedError

    def show_colour_bar_menu( self, entries ):
        pass

    def show_plot_menu( self, entries ):
        raise NotImplementedError

    def show_pending( self, field, pending ):
        pass

    def draw_plot( self ):
        raise NotImplementedError

    def focus_field( self, field ):
        #field is 'shown_plot' (the field of the shown plot) or 'x_axis'.
        raise NotImplementedError

    def ask_file( self, action ):
        raise NotImplementedError

    def ask_yes_no( self, question ):
        raise NotImplementedError

    def show_help( self ):
        raise NotImplementedError

    def open_composer( self ):
        raise NotImplementedError

    def close_window( self ):
        raise NotImplementedError

class GUIViewerLogic:
    def __init__( self, viewer, frontend, fig ):
        from ._guiviewer_figure import GUIViewerFigurePane
        self.frontend = frontend
        self.fig = fig
        self._attach(viewer)
        #(with smaller fonts in small windows, e.g. on laptops):
        self.pane = GUIViewerFigurePane(fig,( 0.08, 0.98, 0.11, 0.93 ),title_space=0.05,
                               title_y=0.98,scale_fonts=True)
        self._histories = {}#field -> ui.History, while it is edited
        self._guiviewer_thumbnails = {}#view key -> (figure, PNG data, time)
        self._new_plot = False#(whether a new plot is made, while it has no axes, see on_new_plot)
        self._empty = None#(the view and message shown instead of its plot, see refresh)
        #(when the plot was drawn, how long it took, and whether a newer figure
        #is not drawn yet, see on_timer):
        self._drawn_at, self._draw_time, self._plot_pending = 0.0, 0.0, False
        self.closed = False
        self._from = None#(the overview the shown plot was chosen in, see overview_of)
        self._copying = False#(whether changes of the shown plot make a copy, see on_copy)

    def help_topics( self ):
        from ._exprhelp import _help_blocks
        titles = ui.help_titles
        return [ ( 'The viewer', 'The viewer', ui.help_blocks ),
                 ( 'Edit expressions', titles['edit'], _help_blocks('edit') ),
                 ( 'Plot expressions', titles['hist'], _help_blocks('hist') ),
                 ( 'About data caching', 'Data caching', ui.cache_blocks ),
                 ( 'About MCPL', 'About MCPL', ui.about_blocks() ) ]

    #Called by the toolkit:

    def start( self ):
        self.v.start()
        for field, *_ in ui.fields:
            self.frontend.show_field(field,self.v.field_text(field))
        self.refresh()

    def on_timer( self ):
        #While the file is read, the plot is redrawn at most every 0.5 s (or 3
        #times as long as drawing it took), so the window stays responsive.
        import time
        if self.closed:
            return
        changed = self.v.poll()
        if not ( changed or self._plot_pending ):
            return
        #(updates of only the progress do not draw the plot again):
        new = self.v.plot_changed or self._plot_pending
        reading = self.v.reading
        wait = max( 0.5, 3 * self._draw_time )
        late = time.monotonic() - self._drawn_at >= wait
        self.refresh(plot = new and ( late or not reading ))
        self._plot_pending = new and reading and not late

    def on_close( self ):
        if not self.closed:
            self.closed = True
            self.v.stop()

    def on_select_key( self, key ):
        if key.startswith('info:group:'):
            self.on_show_group(key[11:])
            return
        self._new_plot = self._copying = False
        if ui.plot_of(key) is None:
            self._from = key
        self.v.select_key(key)
        self.refresh()

    def overview_of( self, key ):
        if key is None or ui.plot_of(key) is None:
            return key
        overviews = [ k for k, _ in self.v.overviews() ]
        if self._from in overviews and key in self.v.overview_keys(self._from):
            return self._from
        return next( ( k for k in overviews if key in self.v.overview_keys(k) ), None )

    def selected_card( self ):
        if self._new_plot:
            return f'overview:{custom_key}'
        return self.overview_of(self.v.current_key)

    def on_step( self, delta ):
        key = self.v.current_key
        if self._new_plot or key is None:
            return
        if ui.plot_of(key) is None:
            keys = [ k for k, _ in self.v.overviews() ]
        else:
            keys = [ k for k in self.v.overview_keys(self.overview_of(key))
                     if k is not None and ui.plot_of(k) is not None ]
        if key not in keys:
            return
        new = keys[ max( 0, min( len(keys) - 1, keys.index(key) + delta ) ) ]
        if new != key:
            self._copying = False
            self.v.select_key(new)
            self.refresh()

    def on_back( self ):
        if self._new_plot:
            self._new_plot = False
            self.refresh()
            return
        key = self.overview_of(self.v.current_key)
        if key is not None and key != self.v.current_key:
            self.on_select_key(key)

    @property
    def can_go_back( self ):
        return not self._new_plot and ui.plot_of(self.v.current_key) is not None

    def on_click( self, event ):
        key = self.pane.view_at(event)
        #(the right button is also button 2, as matplotlib swaps 2 and 3 on
        #macOS, for the older Tk there, but newer Tk numbers them as on other
        #systems; the middle button, 2 elsewhere, has no other use here):
        if event.button in ( 2, 3 ) or event.key in ( 'control', 'ctrl' ):
            if key is not None and self.plot_menu(key):
                self.frontend.show_plot_menu(self.plot_menu(key))
            elif key is None and self.can_go_back:
                self.on_back()
            return
        if key == 'info:new':#(the place of a new plot in the custom overview)
            self.on_new_plot()
        elif key is not None:
            #(the plot is shown, from the overview, see overview_of):
            self._from, self._copying = self.v.current_key, False
            self.v.select_key(key)
            self.refresh()
        elif self.pane.on_colour_bar(event) and self.colour_bar_menu():
            self.frontend.show_colour_bar_menu(self.colour_bar_menu())

    #The particles kept in memory (see Viewer.cache_info and the texts in
    #_viewer_ui):

    def on_cache_limit( self, limit ):
        self.v.set_cache_limit(limit)
        self.frontend.show_line(ui.cache_line(self.v.cache_info()),'normal')
        self.refresh(plot = False)

    def colour_bar_menu( self ):
        controls = self.plot_controls()
        if controls is None or controls[0] != '2d':
            return []
        _, _, choices, shown, _ = next( c for c in controls[1] if c[0] == 'logz' )
        labels = { 'auto' : 'Automatic colour scale', 'log' : 'Logarithmic colour scale',
                   'linear' : 'Linear colour scale' }
        return [ ( labels.get(c,c), c == shown, c ) for c in choices ]

    def on_show_group( self, key, shown = True, select = True ):
        try:
            changed = self.v.show_group(key,shown)
        except MCPLError as e:
            self.frontend.show_line(str(e),'error')
            return
        if changed:
            title = { k : t for k, t, _ in self.v.group_list() }[key]
            self.frontend.show_line(f'{"Activated" if shown else "Deactivated"}: the group {title}','normal')
            if shown and select:
                self._from = f'overview:{key}'
                self.v.select_key(self._from)
        self.refresh()

    def card_menu( self, card ):
        if card.inactive:
            key = card.key[len('info:group:'):]
            return [ ( 'Activate', lambda : self.on_show_group(key,select = False) ) ]
        if card.removable:
            return [ ( card.remove_text, lambda : self.on_remove(card.key) ) ]
        return []

    def plot_menu( self, key ):
        if key is None or ui.plot_of(key) is None:
            return []
        res = [ ( 'Copy and edit', lambda : self.on_copy(key) ) ]
        if key.startswith('custom:'):
            res += [ ( 'Move earlier', lambda : self.on_move_plot(key,-1) ),
                     ( 'Move later', lambda : self.on_move_plot(key,1) ),
                     ( 'Remove plot', lambda : self.on_remove(key) ) ]
        return res

    def on_copy( self, key ):
        self._from, self._new_plot = self.v.current_key, False
        self.v.select_key(key)
        self._copying = True
        self.refresh()
        self.frontend.show_line('Copy: a change of the axes, settings, or plot expression adds'
                                ' the changed plot to the custom plots','dim')

    def on_move_plot( self, key, delta ):
        keys = [ k for k, _ in self.v.views if k.startswith('custom:') ]
        if key in keys and self.v.move_to(ui.plot_of(key),keys.index(key) + delta):
            self.refresh(plot = False)

    def _replaced( self ):
        return None if self._copying else self._shown_key()

    #The settings of the shown plot and of overviews:

    def plot_controls( self ):
        from ._histstring import _hist_parts, _parse_hist
        plot = self._shown_plot()
        if plot is None:
            return None
        try:
            o = _parse_hist(plot)
        except MCPLError:#(e.g. while it is composed, see compose)
            return None
        kind = { 2 : '2d', 3 : '3d' }.get(len(o['exprs']),'bar' if o['bar'] else '1d')
        given = dict(_hist_parts(plot)[1])
        res = []
        for name, label, choices in ui.plot_controls[kind]:
            choices = self._choices(choices)
            v = given.get(name,False)
            #(the option given without a value, or with 1, is True, and 0 is
            #as if not given, except for the log options, whose default is
            #auto):
            if v is False or v == 'auto' and choices is ui._scale:
                value = None
            elif v in ( None, '1' ):
                value = True
            else:
                value = None if v == '0' and choices is not ui._scale else v
            if choices is None:
                shown = '' if value in ( None, True ) else value
            else:
                shown = next( ( t for t, cv in choices if cv == value ), value )
            res.append( ( name, label, [ t for t, _ in choices ] if choices else None, shown,
                          self._used(plot,name) ) )
        return kind, res

    def _used( self, plot, name ):
        if name == 'maxpoints':
            from ._histstring import _default_maxpoints
            return str(_default_maxpoints)
        items = self._plot_items(f'plot:{plot}')#(the same for custom plots)
        for item in ( items if name == 'bins' else () ):
            if hasattr(item,'xedges'):
                return f'{len(item.xedges)-1},{len(item.yedges)-1}'
            if hasattr(item,'edges'):
                return str(len(item.edges)-1)
        return ''

    def _option( self, plot, name, shown ):
        from ._histstring import _hist_set_option
        choices = self._choices(next( ( c for n, _, c in sum( ui.plot_controls.values(), () )
                                        if n == name ), None ))
        text = shown.strip()
        if choices is not None:
            value = dict(choices).get(text,text or None)
        else:
            #(an empty number of bars is the default number):
            value = text or ( True if name == 'bar' else None )
        return _hist_set_option(plot,name,value)

    def _choices( self, choices ):
        from ._particles import _particle_filter
        if choices != 'types':
            return choices
        return [ ( t, _particle_filter(pdg) ) for t, pdg in self.type_choices() ]

    def type_choices( self ):
        return [ ( ui.particle_type_text(None,1.0), None ) ] + ui.type_choices(self.v.found)

    def overview_controls( self ):
        key = self._shown_group()
        if key is None or not self.v.group_settings(key):#(e.g. of custom plots)
            return None
        found = self.v.found
        res = []
        for name, value, choices in self.v.group_settings(key):
            if name == 'particle_type':
                types = { pdg : t for t, pdg in self.type_choices() }
                texts = [ types.get(c,str(c)) for c in choices ]
                shown = types.get(value,str(value))
            elif name == 'display_by':
                by = { v or 'pdgcode' : t for t, v in ui.display_by_choices }
                texts, shown = [ by[c] for c in choices ], by[value]
            else:
                texts = [ ui.variable_text(c,found['constants'].get(c)) for c in choices ]
                shown = [ t for t, c in zip(texts,choices) if c in value ]
            res.append( ( name, ui.overview_controls[name], texts, shown ) )
            if name == 'variables':
                most = value == self.v.most_correlated(key)
                text = ui.all_variables if most else ui.most_correlated
                res.append( ( 'most', None, [ text ], text ) )
        return res

    def on_overview_control( self, name, shown ):
        key = self._shown_group()
        if key is None:
            return
        if name == 'most':
            value = self.v.most_correlated(key) if shown == ui.most_correlated else None
            if value is None and shown == ui.most_correlated:
                self.frontend.show_line('The correlations are not known until the file is read','error')
            elif value is not None and len(value) < 2:
                self.frontend.show_line('Fewer than two of the variables have more than one value','error')
            else:
                try:
                    self.v.set_group_setting(key,'variables',value)
                    self.frontend.show_line(f'Variables: {", ".join(self.v.group_setting(key,"variables"))}',
                                   'normal')
                except MCPLError as e:#(e.g. when only one of them varies)
                    self.frontend.show_line(str(e),'error')
            self.refresh()
            return
        controls = { n : ( texts, now ) for n, _, texts, now in self.overview_controls() }
        texts, now = controls[name]
        choices = { n : c for n, _, c in self.v.group_settings(key) }[name]
        if name in ( 'particle_type', 'display_by' ):
            value = choices[texts.index(shown)]
        else:
            on = set(now) ^ { shown }
            value = [ c for t, c in zip(texts,choices) if t in on ]
        try:
            self.v.set_group_setting(key,name,value)
        except MCPLError as e:
            self.frontend.show_line(str(e),'error')
        self.refresh()

    def _shown_group( self ):
        return ui.group_of(self._selected_key())

    def on_control( self, name, shown ):
        plot = self._shown_plot()
        if plot is None:
            return
        done, msg, replot = ui.apply_text(self.v,'plot',self._option(plot,name,shown),
                                          replaces = self._replaced())
        self._copying = self._copying and not done
        self.frontend.show_line(msg,'normal' if done else 'error')
        self.refresh(plot = replot)

    def on_control_edited( self, name, text ):
        plot = self._shown_plot()
        if plot is None:
            return
        _, hint, field = ui.written_options[name]
        text = text.strip()
        if not text:
            self.frontend.show_line(hint,'dim')
            return
        try:
            ok, msg = ui.check_text(self.v,'plot',self._option(plot,name,text),
                                    replaces = self._replaced())
        except MCPLError as e:
            ok, msg = False, str(e)
        if not ok:
            #(the problem of the expression itself, if any, as in its field):
            ok_field, msg_field = self.v.check(field,text)
            msg = msg if ok_field else msg_field
        self.frontend.show_line(*( ui.check_line(ok,msg,self.v.hint(field,text))
                                   or ( 'Enter: apply   Esc: cancel', 'dim' ) ))

    def compose( self, x, y = '', z = '' ):
        from ._histstring import _hist_join, _hist_parts
        ( ex, ox ), ( ey, _ ), ( ez, _ ) = ( _hist_parts(ui.quantity_plot(t)) for t in ( x, y, z ) )
        #(the options of a quantity are kept only for 1D histograms):
        return ' : '.join( e for e in ( ex, ey, ez ) if e ) if ey else _hist_join(ex,ox)

    def on_add_plot( self, plot ):
        ok, msg = self.v.set('plot',plot)
        self.frontend.show_line(msg,'normal' if ok else 'error')
        self.refresh()
        return ok

    #The axes of the shown plot, and new plots:

    @property
    def shown_key( self ):
        return 'info:new' if self._new_plot else self.v.current_key

    def part_title( self ):
        if self._new_plot:
            return 'New plot', ''
        key = self.v.current_key
        if key is None:
            return 'Plot', ''
        info = self.v.plot_info(key)
        if info['plot'] is None:
            return 'Overview', info['group'] or ''
        return 'Copy of plot' if self._copying else 'Plot', info['name']

    def axis_texts( self ):
        from ._histstring import _hist_exprs
        plot = self._shown_plot()
        if plot is None:
            return '', '', ''
        exprs = _hist_exprs(plot)
        return tuple( exprs + [ '' ] * ( 3 - len(exprs) ) )

    def on_new_plot( self ):
        self._new_plot = True
        self.refresh()
        self.frontend.focus_field('x_axis')
        self.frontend.show_line('Choose or type what to plot on the X axis (and on the Y and Z axes for'
                       ' 2D histograms and 3D plots)','dim')

    def on_axes( self, x, y = '', z = '' ):
        from ._histstring import _hist_join, _hist_parts
        x, y, z = ( a.strip() for a in ( x, y, z ) )
        if not x:
            self.frontend.show_line('Choose or type what to plot on the X axis','error')
            return False
        problem = _axes_problem(( x, y, z ))
        if problem:
            self.frontend.show_line(problem,'error')
            return False
        self.frontend.show_pending('axes',False)
        if self._new_plot:
            self._new_plot = False
            return self.on_add_plot(self.compose(x,y,z))
        plot = self._shown_plot()
        if plot is None:
            return False
        exprs = ' : '.join( _hist_parts(ui.quantity_plot(e))[0] for e in ( x, y, z ) if e )
        new = _hist_join(exprs,_hist_parts(plot)[1])
        if not self.v.check('plot',new)[0] and self.v.check('plot',exprs)[0]:
            new = exprs#(options which can not be used for the new axes, e.g. bins in 3D)
        done, msg, replot = ui.apply_text(self.v,'plot',new,replaces = self._replaced())
        self._copying = self._copying and not done
        self.frontend.show_line(msg,'normal' if done else 'error')
        self.refresh(plot = replot)
        return done

    def on_axes_edited( self, x, y = '', z = '' ):
        x, y, z = ( a.strip() for a in ( x, y, z ) )
        self.frontend.show_pending('axes',bool(x) and ( self._new_plot
                                               or ( x, y, z ) != self.axis_texts() ))
        if not x:
            self.frontend.show_check('axes',None)
            self.frontend.show_line('Choose or type what to plot on the X axis (and on the Y and Z axes'
                           ' for 2D histograms and 3D plots), and press Enter','dim')
            return
        problem = _axes_problem(( x, y, z ))
        if problem:
            self.frontend.show_check('axes',False)
            self.frontend.show_line(problem,'error')
            return
        ok, msg = self.v.check('plot',self.compose(x,y,z))
        self.frontend.show_check('axes',ok)
        self.frontend.show_line(msg if not ok else 'Enter: show this   Esc: cancel',
                       'error' if not ok else 'dim')

    def plot_code( self, exact = False ):
        plot = self._shown_plot()
        plots = [ plot ] if plot else [ p for p in map(ui.plot_of,self.v.overview_keys(self.v.current_key))
                                         if p ]
        return self.v.code(plots,exact = exact)

    def cards( self ):
        res = []
        for key, _ in self.v.views:
            if ui.plot_of(key) is not None:
                continue
            info = self.v.plot_info(key)
            custom = ui.group_of(key) == custom_key
            res.append(GUIViewerCard(key,info['group'],group=info['group'],badges=info['badges'],
                            image=True,removable=not custom,remove_text='Deactivate this group'))
        #(the inactive standard groups, each before the cards of the groups
        #after it, and of the custom one):
        later = { custom_title }
        for key, title, active in reversed(self.v.group_list()):
            if not active:
                i = next( ( i for i, c in enumerate(res) if c.group in later ), len(res) )
                res.insert(i,GUIViewerCard(f'info:group:{key}',title,group=title,status='click to activate',
                                  inactive=True))
            later.add(title)
        return res

    def thumbnail( self, key, width, height ):
        import time

        from ._guiviewer_thumbnails import thumbnail_png
        if key.startswith('info:'):
            return None#(not a view, see cards)
        figure = self.v.figure(key = key)
        old = self._guiviewer_thumbnails.get(key)
        if figure is None:
            #(the image of the plot before is kept while the file is read):
            return old[1] if old and self.v.reading else None
        if old is not None and ( old[0] is figure
                                 or ( time.monotonic() - old[2] < 2 and self.v.reading ) ):
            return old[1]
        png = thumbnail_png(figure,width,height)
        self._guiviewer_thumbnails[key] = ( figure, png, time.monotonic() )
        return png

    def on_field_edited( self, field, text ):
        if field == 'shown_plot':
            ok, msg = ui.check_text(self.v,'plot',text,replaces = self._replaced())
            hint = self.v.hint('plot',text) if text.strip() else None
        else:
            ok, msg = ui.check_text(self.v,field,text)
            hint = self.v.hint(field,text)
        self.frontend.show_check(field,ok)
        self.frontend.show_pending(field,self._is_pending(field,text))
        line = ui.check_line(ok,msg,hint)
        if line is None and field == 'shown_plot' and not text.strip():
            line = ( ui.remove_plot_hint, 'dim' )
        self.frontend.show_line(*( line or ( ui.field_hint('plot' if field == 'shown_plot'
                                                           else field,self.v), 'dim' ) ))

    def _is_pending( self, field, text ):
        if field == 'shown_plot':
            return text.strip() != ( '' if self._new_plot
                                     else self._shown_plot() or '' )
        return text.strip() != ( self.v.field_text(field) or '' ).strip()

    def on_field_unfocused( self, field, text ):
        #An empty text of the shown plot is not applied (it would remove the plot).
        if not self._is_pending(field,text) or ( field == 'shown_plot' and not text.strip() ):
            return
        name = 'plot' if field == 'shown_plot' else field
        if not ui.check_text(self.v,name,text,
                             replaces = self._replaced() if field == 'shown_plot' else None)[0]:
            return#(it keeps its mark and its error, see on_field_edited)
        self.on_field_apply(field,text)

    def on_field_apply( self, field, text ):
        if field == 'shown_plot' and self._new_plot:
            self._new_plot = False
            if not self.on_add_plot(text):
                self._new_plot = True#(still to be made)
                self.refresh(plot = False)
                return False
            self.frontend.show_check(field,None)
            self.frontend.show_pending(field,False)
            return True
        if field == 'shown_plot':
            done, msg, replot = ui.apply_text(self.v,'plot',text,replaces = self._replaced())
            self._copying = self._copying and not done
        else:
            done, msg, replot = ui.apply_text(self.v,field,text)
        return self._applied(field,done,msg,replot)

    def on_edit_lines( self, lines ):
        done, msg = self.v.set_edit_lines(lines)
        return self._applied('edit',done,msg,done)

    def _applied( self, field, done, msg, replot ):
        if done:
            self._histories.pop(field,None)
            self.frontend.show_check(field,None)
            self.frontend.show_pending(field,False)
            if field != 'shown_plot':
                #(the added plot is shown, so the field is emptied):
                self.frontend.show_field(field,'' if field == 'plot' else self.v.field_text(field))
        self.frontend.show_line(msg,'normal' if done else 'error')
        self.refresh(plot = replot)
        return done

    def on_field_cancel( self, field ):
        self._histories.pop(field,None)
        self.frontend.show_check(field,None)
        self.frontend.show_pending(field,False)
        self.frontend.show_line('','normal')
        if field == 'shown_plot':
            self.refresh(plot = False)
        else:
            self.frontend.show_field(field,'' if field == 'plot' else self.v.field_text(field))

    def on_history( self, field, delta ):
        name = 'plot' if field == 'shown_plot' else field
        h = self._histories.setdefault(field,ui.History(self.v,name))
        return h.step(delta)

    def on_complete( self, field, text, cursor ):
        return ui.complete_text(self.v,_completed_field(field),text,cursor)

    def completions( self, field, text, cursor ):
        return self.v.complete(_completed_field(field),text,cursor)

    def on_key( self, key ):
        if key.lower() in ui.scale_keys:
            self.on_scale_key(key)
            return
        if key == 'Delete':
            self.on_remove()
            return
        if key.lower() == 'b':
            self.on_back()
            return
        if key.lower() == 'c':#(the groups are chosen with their cards here)
            self.frontend.open_composer()
            return
        action = ui.key_action(key)
        if action is None:
            return
        if action in ( 'previous', 'next' ):
            self.on_step(-1 if action == 'previous' else 1)
        elif action in ( 'move_up', 'move_down' ):
            pass#(the custom plots are moved with the menu of their plots, see plot_menu)
        elif action == 'change':
            if self._shown_plot() is not None:
                self.frontend.focus_field('shown_plot')
        elif action == 'plot':
            self.on_new_plot()
        elif action == 'write' and not self.v.changes_particles:
            self.frontend.show_line(self.v.nothing_to_write,'error')
        elif action in ui.file_prompts:
            self.frontend.ask_file(action)
        elif action == 'help':
            self.frontend.show_help()
        elif action == 'quit':
            self.frontend.close_window()
        else:
            self.frontend.focus_field(action)

    def hover_text( self, name ):
        if name in ( 'write', 'write_code' ) and not self.v.changes_particles:
            return self.v.nothing_to_write
        return ui.shortcut_text(name)

    def _attach( self, viewer ):
        self.v = viewer
        viewer.multi_overview = True
        viewer.new_plot_cell = True

    def on_open_file( self, filename, particles = True ):
        try:
            new, msg = self.v.for_file(filename,particles)
        except MCPLError as e:
            self.frontend.show_line(f'Not opened: {e}','error')
            return False
        self.v.stop()
        self._attach(new)
        self._guiviewer_thumbnails = {}
        self._plot_pending = False
        self.pane.clear()
        self.frontend.show_title(new.filename)
        self.start()
        self.frontend.show_line(msg,'error' if msg else 'normal')
        return True

    def on_remove( self, key = None ):
        key = key or self.shown_key
        if key == 'info:new':
            self._new_plot = False#(given up, see on_new_plot)
            self.refresh()
            return
        if ui.group_of(key) is not None:
            #(the overview of a group hides the group):
            if ui.group_of(key) == custom_key:
                self.frontend.show_line('The custom plots are removed one by one','error')
                return
            self.on_show_group(ui.group_of(key),False)
            return
        if ui.plot_of(key) is None:
            self.frontend.show_line('Choose a plot to remove it','error')
            return
        name = self.v.plot_info(key)['name']
        ok, msg = self.v.change_plot(key,'')
        self.frontend.show_line(f'Removed the plot "{name}"' if ok else msg,'normal' if ok else 'error')
        self.refresh()

    def on_scale_key( self, key, view = None ):
        ok, msg = self.v.toggle_scale(ui.scale_keys[key.lower()],view)
        self.frontend.show_line(msg,'normal' if ok else 'error')
        self.refresh()

    def on_action( self, action ):
        self.on_key(next( a[2][0] for a in ui.actions if a[0] == action ))

    def on_file( self, action, filename, confirmed = None ):
        #confirmed: the existing file which the user already agreed to overwrite
        #(e.g. in the file dialog).
        if filename and self.may_overwrite(action,filename,confirmed):
            done, msg, _ = ui.apply_text(self.v,action,filename,allow_overwrite = True)
            self.frontend.show_line(msg,'normal' if done else 'error')
            self.refresh(plot = False)

    def may_overwrite( self, action, filename, confirmed = None ):
        existing = self.v.file_to_overwrite(action,filename.strip())
        if existing is None or existing == confirmed:
            return True
        return self.frontend.ask_yes_no(f'Overwrite {existing}?')

    def suggested_filename( self, action ):
        return ( self.v.suggested_filename() if action == 'write'
                 else self.v.suggested_state_filename() )

    #The common part:

    def _shown_plot( self ):
        if self._new_plot:
            return None
        return ui.plot_of(self._shown_key())

    def _shown_key( self ):
        key = self._selected_key()
        return key if ui.plot_of(key) is not None else None

    def _selected_key( self ):
        return None if self._new_plot else self.v.current_key

    def _plot_items( self, key ):
        fig = self.v.figure(key = key)
        return fig.panels[0].items if fig is not None and len(fig.panels) == 1 else []

    def refresh( self, plot = True ):
        v = self.v
        self.frontend.show_views(self.cards())
        self.frontend.show_status(*v.status_lines())
        shown = self._shown_plot()
        self.frontend.show_plot_field('' if self._new_plot else shown,
                                      ( '', '', '' ) if self._new_plot else self.axis_texts())
        self.frontend.show_controls(self.plot_controls())
        self.frontend.show_overview_controls(self.overview_controls())
        self.frontend.show_enabled('write',self.v.changes_particles)
        if plot and self._new_plot:
            self.pane.clear()
            self.pane.show_message(ui.new_plot_hints,left = True)
            self.frontend.draw_plot()
        elif plot and v.figure() is None and not v.reading:
            #(nothing to show, e.g. when no particles are kept: said in the
            #plot, instead of keeping the plot drawn before):
            message = ( v.error or 'nothing to show' ).capitalize()
            if self._empty != ( v.current_key, message ):
                self._empty = ( v.current_key, message )
                self.pane.clear()
                self.pane.show_message(message)
                self.frontend.draw_plot()
        elif plot:
            import time
            self._empty = None
            t = time.monotonic()
            if self.pane.show(v):
                self.frontend.draw_plot()
                self._drawn_at = time.monotonic()
                self._draw_time = self._drawn_at - t

def _completed_field( field ):
    if field in ui.written_options:
        field = ui.written_options[field][2]
    return 'plot' if field in ( 'shown_plot', 'axis' ) else field

def run_with_ctrl_c( run, close ):
    #A SIGINT handler, since a KeyboardInterrupt in a GUI callback is only
    #reported by some toolkits (e.g. Tk). It runs when Python code runs (at the
    #latest with the timer of the viewer).
    import signal
    import threading
    main = threading.current_thread() is threading.main_thread()
    old = signal.signal(signal.SIGINT,lambda *args : close()) if main else None
    try:
        run()
    except KeyboardInterrupt:
        close()
    finally:
        if main:
            signal.signal(signal.SIGINT,old)
