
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

#The plots of the GUI viewer drawn with matplotlib in its window: the
#shown overview or plot (keeping its zoom), and the keys and events.

__all__ = []

from ._plotbackend_mpl import _draw_axes
from ._viewer_overviews import Correlation, NewPlot, OverviewFigure


def draw_in( fig, subplotspec, figure ):
    before = set(fig.axes)
    correlation_plot = isinstance(figure,OverviewFigure) and figure.correlation_plot
    space = 0.08 if correlation_plot else None
    gs = subplotspec.subgridspec(figure.nrows,figure.ncols,hspace=space or 0.55,
                                 wspace=space or 0.35)
    axlist = [ fig.add_subplot(gs[i,j]) for i in range(figure.nrows)
               for j in range(figure.ncols) ]
    _draw_axes(fig,axlist,figure)
    #(the cells which are not plots, drawn on their axes instead of the text
    #which the plotting backend drew there):
    cells = set()
    for ax, panel in zip(axlist,figure.panels):
        cell = next( ( it for it in panel.items if isinstance(it,( Correlation, NewPlot )) ),
                     None ) if panel is not None else None
        if cell is not None:
            for t in list(ax.texts):
                t.remove()
            ( _draw_new_plot if isinstance(cell,NewPlot) else _draw_correlation )(ax,cell)
            cells.add(ax)
        elif correlation_plot:
            _compact(ax)
    if correlation_plot:
        _correlation_axes(axlist,figure.nrows,figure.ncols,cells)
    new = [ ax for ax in fig.axes if ax not in before ]
    for ax in new:
        ax._mcpl_home = _axes_view(ax)
    return new

def colour_bars( fig ):
    return { m.colorbar.ax for ax in fig.axes for m in ax.collections
             if getattr(m,'colorbar',None) is not None }

def _compact( ax ):
    for m in ax.collections:
        if getattr(m,'colorbar',None) is not None:
            m.colorbar.remove()
    if ax.get_legend() is not None:
        ax.get_legend().remove()

def _draw_correlation( ax, cell ):
    import matplotlib
    if cell.value is not None:
        #(light grey for 0, towards blue or red with the size of the value):
        rgb = matplotlib.colormaps['coolwarm'](0.5 + 0.5 * cell.value)
        ax.set_facecolor(rgb)
        ax.text(0.5,0.5,cell.number,ha='center',va='center',transform=ax.transAxes,
                fontsize='large',fontweight='bold' if abs(cell.value) >= 0.5 else 'normal')
    ax.set_xticks([])
    ax.set_yticks([])
    ax.grid(False)

def _draw_new_plot( ax, cell ):
    ax.text(0.5,0.55,'+',ha='center',va='center',transform=ax.transAxes,fontsize=60,
            color='C0')
    ax.text(0.5,0.25,cell.label,ha='center',va='center',transform=ax.transAxes,
            fontsize='large',color='C0')
    ax.set_xticks([])
    ax.set_yticks([])
    ax.grid(False)
    for spine in ax.spines.values():
        spine.set_linestyle('--')
        spine.set_color('C0')

def _inner_decades( lo, hi, n = 2 ):
    import math
    a, b = math.log10(lo), math.log10(hi)
    margin = 0.1 * ( b - a )
    decades = list(range( math.ceil( a + margin ), math.floor( b - margin ) + 1 ))
    step = max( 1, math.ceil( len(decades) / n ) )
    return [ 10.0**d for d in decades[::step] ]

def _correlation_axes( axlist, nrows, ncols, cells ):
    import matplotlib.ticker
    for i, ax in enumerate(axlist[:nrows*ncols]):
        r, c = divmod(i,ncols)
        if ax in cells:
            continue
        #(without the ticks at the ends, whose labels would meet those of the
        #neighbouring plots):
        for axis, lim in ( ( ax.xaxis, ax.get_xlim() ), ( ax.yaxis, ax.get_ylim() ) ):
            if axis.get_scale() == 'linear':
                axis.set_major_locator(matplotlib.ticker.MaxNLocator(3,prune='both'))
            else:
                axis.set_major_locator(matplotlib.ticker.FixedLocator(_inner_decades(*lim)))
                axis.set_minor_locator(matplotlib.ticker.NullLocator())
        #(the expression of the row, as the labels of the y axes of the left
        #column, also for the histogram at the top left):
        expression = ax.get_xlabel()
        if r < nrows - 1:
            ax.set_xlabel('')
            ax.tick_params(labelbottom=False)
        if r == c:
            ax.set_ylabel('' if c > 0 else expression)
            ax.set_yticks([])
        elif c > 0:
            ax.set_ylabel('')
            ax.tick_params(labelleft=False)

def _axes_view( ax ):
    return ( ax.get_xlim(), ax.get_ylim(), ax.get_xscale(), ax.get_yscale() )

def keep_zoom( old_axes, new_axes ):
    if len(old_axes) != len(new_axes):
        return
    for old, new in zip(old_axes,new_axes):
        home = getattr(old,'_mcpl_home',None)
        cur = _axes_view(old)
        if home is None or cur == home:
            continue
        xlim, ylim, xscale, yscale = cur
        new.set_xscale(xscale)
        new.set_yscale(yscale)
        new.set_xlim(xlim)
        new.set_ylim(ylim)

def draw_in_box( fig, figure, left, right, bottom, top, fontsize = None ):
    import matplotlib
    from matplotlib.gridspec import GridSpec
    gs = GridSpec(1,1,figure=fig,left=left,right=right,bottom=bottom,top=top)
    rc = {} if fontsize is None else { 'font.size' : fontsize }
    with matplotlib.rc_context(rc):
        return draw_in(fig,gs[0,0],figure)

#The names of keys of matplotlib in the viewer (see _viewer_ui.key_action),
#for the keys pressed over the plots in its window:
_key_names = { 'up' : 'Up', 'down' : 'Down', 'delete' : 'Delete', 'enter' : 'Enter',
               'f1' : 'F1' }

def key_name( key ):
    k = _key_names.get(key,key)
    for arrow, name in ( ( '+up', 'MoveUp' ), ( '+down', 'MoveDown' ) ):
        if k.endswith(arrow):
            return name
    if k.startswith('shift+') and len(k) == 7:
        return k[-1].upper()
    return k

def after_event( canvas, fct, *args ):
    #Deferred with a timer, as e.g. a click changing the plots could otherwise
    #remove 3D plots which still get the event:
    from matplotlib.backend_bases import TimerBase
    canvas._mcpl_timer = None#(the timer, kept until it is done)
    timer = canvas.new_timer(interval = 1)
    if type(timer) is TimerBase:
        fct(*args)
        return
    timer.single_shot = True
    timer.add_callback(fct,*args)
    timer.start()
    canvas._mcpl_timer = timer

def _remove_axes( ax ):
    #3D axes do not disconnect the event handlers they connect to the canvas,
    #which would then fail on the next mouse events:
    if ax.name == '3d' and ax.figure is not None:
        reg = ax.figure.canvas.callbacks
        for refs in list(reg.callbacks.values()):
            for cid, ref in list(refs.items()):
                if getattr(ref(),'__self__',None) is ax:
                    reg.disconnect(cid)
    ax.remove()

class GUIViewerFigurePane:
    def __init__( self, fig, box, title_space = 0.05, title_y = None,
                  scale_fonts = False ):
        self.fig, self._box = fig, box
        self._title_space, self._title_y = title_space, title_y
        self.axes = []#(all axes of the plot, also those of colour bars)
        self._title = None
        self._key = self._figure = None#(the view and figure drawn)
        self._scale = None#(of the fonts, when drawn)
        self._scale_fonts = scale_fonts
        self._panels = []#(axes, view key) of the plots of the overview

    def _font_scale( self ):
        #In inches, as the font sizes, not in pixels (smaller on high resolution
        #screens). Rounded, so plots are only redrawn for larger size changes.
        if not self._scale_fonts:
            return 1.0
        left, right, bottom, top = self._box
        w = self.fig.get_figwidth() * ( right - left )
        h = self.fig.get_figheight() * ( top - bottom )
        return round( max( 0.6, min( 1.0, w / 9, h / 4.5 ) ), 1 )

    def show( self, viewer, key = None ):
        key = viewer.current_key if key is None else key
        figure = viewer.figure(key = key)
        if figure is None:
            #(the drawn figure of the view is kept while the view has none,
            #e.g. while the file is read again, and another view is shown
            #without a figure until it has one):
            if key == self._key:
                return False
            self.clear()
            self._key = key
            return True
        scale = self._font_scale()
        if key == self._key and figure is self._figure and scale == self._scale:
            return False
        old_axes, old_key = self.axes, self._key
        self.clear()
        self._scale = scale
        left, right, bottom, top = self._box
        if figure.title:
            top -= self._title_space
        import matplotlib
        size = matplotlib.rcParams['font.size']
        self.axes = draw_in_box(self.fig,figure,left,right,bottom,top,fontsize = size * scale)
        if key == old_key:
            keep_zoom(old_axes,self.axes)
        if figure.title:
            y = self._title_y if self._title_y is not None else self._box[3]
            #(long titles are wrapped, within narrow windows):
            self._title = self.fig.text(0.5*(left+right),y,figure.title,ha='center',
                                        va='top',size=10 * scale,wrap=True)
        #(the first axes are those of the plots, in order, see draw_in):
        self._panels = ( [ ( ax, k ) for ax, k in zip(self.axes,viewer.overview_keys(key))
                           if k is not None ] if key.startswith('overview:') else [] )
        self._key, self._figure = key, figure
        return True

    def show_message( self, text, left = False ):
        if left:
            self._title = self.fig.text(0.06,0.5,text,ha='left',va='center',color='0.35',
                                        linespacing=1.6)
        else:
            self._title = self.fig.text(0.5,0.5,text,ha='center',va='center',color='0.5')

    def clear( self ):
        for ax in self.axes:
            _remove_axes(ax)
        if self._title is not None:
            self._title.remove()
        self.axes, self._title, self._panels = [], None, []
        self._key = self._figure = None

    def on_colour_bar( self, event ):
        return ( not self._panels and event.inaxes is not None
                 and event.inaxes in colour_bars(self.fig) )

    def view_at( self, event ):
        for ax, key in self._panels:
            if event.inaxes is ax:
                return key
        return None
