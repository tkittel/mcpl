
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

#The -S and -H modes of mcpltool, apart from _cli so that the other modes
#do not load the code of statistics, histograms, and plots.

__all__ = []

import contextlib
import os

from ._common import MCPLError, _basename
from ._reader import MCPLFile


def _plot_backend( outfn, terminal, color = None, allow_overwrite = False ):
    from ._plotregistry import _save_backend, _show_backend
    if outfn:
        if not allow_overwrite and os.path.lexists(outfn):
            raise MCPLError(f'The output file "{_basename(outfn)}" already exists')
        bk = _save_backend(outfn)
        bk.check_format(outfn)
        return bk
    return _show_backend(terminal,color=color,
                         hint=' Use -t to show the histogram in the terminal.')

def mcpltool_stats(filename,skip,limit,edit):
    from ._stats import _collect_stats, _no_stats_text, dump_stats
    with MCPLFile(filename,skip=skip,limit=limit,edit=edit) as f:
        stats = _collect_stats(f,'all',False)
        if stats is None:
            raise MCPLError(_no_stats_text(f))
    dump_stats(stats)

def mcpltool_hist(filelist,o,skip,limit,edit,outfn,terminal,color=None,
                  allow_overwrite=False):
    from ._histfill import _fill
    with contextlib.ExitStack() as files:
        sources = [ files.enter_context(MCPLFile(fn,skip=skip,limit=limit,edit=edit)) for fn in filelist ]
        #Unless the number of bins is given, it is chosen automatically, with at
        #most the resolution of the plot (if the backend has one, like the text
        #backends, whose plots are then fitted to the bins):
        bk = maxbins = None
        if not o['print']:
            bk = _plot_backend(outfn,terminal,color,allow_overwrite)
            res = bk.resolution() if o['bins'] is None else None
            if res is not None:
                maxbins = tuple(res) if len(o['exprs']) == 2 else res[0]
        #(errors of the histogram string are found before, by _cli):
        h = _fill(sources,o,_maxbins=maxbins)
        if o['print']:
            print(h.to_text())
            return
        from ._histfigures import figure
        #(drawn with the bins exactly, with a whole number of columns each):
        if maxbins is not None:
            bk._fit_resolution(h._display_bins)
        if outfn:
            print('Created ' + ', '.join(bk.save([figure(h)],outfn)))
        else:
            bk.show([figure(h)])
