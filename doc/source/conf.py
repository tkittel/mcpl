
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


# Configuration file for the Sphinx documentation builder. For the full list
# of configuration values, see:
# https://www.sphinx-doc.org/en/master/usage/configuration.html

import os
import pathlib
import subprocess
import sys

_docsrc = pathlib.Path(__file__).parent.absolute()
_reporoot = _docsrc.parent.parent
_blddir = _docsrc.parent / 'build'
_autogendir = _blddir / 'autogen'
assert ( _reporoot / 'mcpl_python' / 'src' / 'mcpl' / '__init__.py' ).is_file()

#The Python API is documented directly from the sources in the repository:
_pysrc = _reporoot / 'mcpl_python' / 'src'
sys.path.insert(0,str(_pysrc))
#As are the developer tools (for running Doxygen):
sys.path.insert(0,str(_reporoot / 'devel' / 'pypath'))
os.environ['PYTHONUNBUFFERED'] = '1'

# -- Project information -------------------------------------------------------

project = 'MCPL'
copyright = '2015-2026, MCPL developers'
author = 'MCPL developers'
version = ( _reporoot / 'VERSION' ).read_text().strip()
release = version

# -- General configuration -----------------------------------------------------

nitpicky = True
extensions = [
    'sphinx.ext.autodoc',
    'sphinx.ext.intersphinx',
    #'sphinx_toolbox.sidebar_links',
    'sphinx_toolbox.github',
    'sphinx_toolbox.collapse',
    'breathe',
]

templates_path = ['_templates']

#Role for marking freely available publications (styled in custom.css), as in
#:openaccess:`open access`, and substitutions for non-ASCII letters (like
#|auml|, as the sources only have ASCII characters):
rst_prolog = """
.. role:: openaccess
.. include:: <isolat1.txt>
"""
exclude_patterns = []

#For sphinx_toolbox.sidebar_links and sphinx_toolbox.github:
github_username = 'mctools'
github_repository = 'mcpl'

intersphinx_mapping = {
    'python': ('https://docs.python.org/3', None),
    'numpy': ('https://numpy.org/doc/stable/', None),
}

#Python API:
autodoc_member_order = 'bysource'
autodoc_default_options = { 'members': True, 'undoc-members': False }
#(the docstrings of the classes and of their __init__, which describes the
#arguments of the class):
autoclass_content = 'both'

#C++ API: not linking to the file (which is not documented on its own):
breathe_show_include = False

#Names in the C++ API reference without C++ entries of their own: the C types
#(in the C API reference, as C entries), the namespace mcpl, and the internals
#of the C++ API (like the base class of the particles):
nitpick_ignore = [ ('cpp:identifier', n) for n in ( 'mcpl_particle_t',
                                                     'mcpl_file_t',
                                                     'mcpl_outfile_t',
                                                     'mcpl',
                                                     'mcpl::ParticleAccessors<Particle>',
                                                     'mcpl::ParticleAccessors<OutParticle>',
                                                     'iterator' ) ]

def _plaintext_docstring( app, what, name, obj, options, lines ):
    """The docstrings of the Python API are plain text (as shown by help()),
    not reST. Indented blocks after lines ending with a colon are code
    examples, which become literal blocks (unless they are lists, with items
    starting with "* "), and characters with special meaning in reST are
    escaped elsewhere."""
    import re
    def indent( line ):
        return len(line) - len(line.lstrip())
    def is_item( line ):
        return line.lstrip().startswith('* ')
    out, in_literal, literal_indent = [], False, 0
    list_indent = None#indentation of the items of the current list
    for i, line in enumerate(lines):
        if in_literal:
            if line.strip() and indent(line) <= literal_indent:
                in_literal = False
            else:
                out.append(line)
                continue
        nxt = next( ( e for e in lines[i+1:] if e.strip() ), None )
        starts_block = ( line.rstrip().endswith(':')
                         and nxt is not None
                         and indent(nxt) > indent(line)
                         and not is_item(nxt) )
        item = is_item(line)
        if ( list_indent is not None and line.strip()
             and not item and indent(line) <= list_indent ):
            list_indent = None#text after the list
        if item:
            #(lists must be separated from preceding text by an empty line):
            if list_indent is None and out and out[-1].strip():
                out.append('')
            list_indent = indent(line)
            prefix, text = line[:list_indent+2], line[list_indent+2:]
        else:
            prefix, text = '', line
        text = re.sub( r'([*`|\\])', r'\\\1', text )
        text = re.sub( r'(\w)_(?=\W|$)', r'\1\\_', text )
        line = prefix + text
        if starts_block:
            line = line.rstrip()[:-1] + '::'
            in_literal, literal_indent = True, indent(line)
            if i + 1 < len(lines) and lines[i+1].strip():
                line += '\n'
        out.append(line)
    lines[:] = '\n'.join(out).splitlines()

# -- Persistent URLs -----------------------------------------------------------
#
# The URL of a page is given by its name (the "key" of the page, as in
# https://.../usage_cmdline/), and the URLs of sections by explicit labels
# (".. _<page>-<key>:" before the section, as in .../usage_cmdline/#usage...).
# This way, URLs do not change when titles are edited or the website is
# reorganised. The build fails if a page is added, removed, or renamed without
# updating the list below, or if a section has no such label.

_page_keys = [ 'index', 'get', 'get_source', 'news', 'file_contents', 'api', 'devel',
               'python',
               'usage_cmdline', 'viewers', 'usage_c', 'usage_cpp', 'usage_python',
               'usage_python_advanced', 'usage_python_editing_headers',
               'usage_expressions', 'hooks',
               'hooks_geant4', 'hooks_mcstas', 'hooks_mcxtrace',
               'hooks_mcnp', 'hooks_phits', 'hooks_others', 'format',
               'format_statsum', 'cmdline', 'c_api', 'python_api', 'cpp_api',
               'about',
               'contact', 'license' ]
#Files which are only included in other pages (.rst files, the .inc files are
#not pages anyway):
_included_files = []

def _check_page_keys( app ):
    found = { f.stem for f in _docsrc.glob('*.rst') } - set(_included_files)
    if found != set(_page_keys):
        from sphinx.errors import ConfigError
        raise ConfigError(
            'The pages in doc/source do not match _page_keys in conf.py'
            f' (new: {sorted(found-set(_page_keys))}, missing:'
            f' {sorted(set(_page_keys)-found)}). The names of pages are part'
            ' of their URLs, so they should only change deliberately (then'
            ' update _page_keys).' )

def _check_section_labels( app, docname, source ):
    """All sections (except the title of the page) must have an explicit
    label <docname>-<key> right before them."""
    import re
    lines = source[0].splitlines()
    under = re.compile(r'^([=\-~^"*+#`\'])\1{2,}$')
    headings = []
    for i in range( 1, len(lines) ):
        if ( under.match(lines[i]) and lines[i-1].strip()
             and not under.match(lines[i-1])
             and len(lines[i]) >= len(lines[i-1].rstrip())
             and not lines[i-1].startswith((' ','..')) ):
            #(skip overlined titles: the line before the heading text):
            overlined = i >= 2 and under.match(lines[i-2])
            headings.append( ( i-1, overlined ) )
    bad = []
    for n, (i, overlined) in enumerate(headings):
        if n == 0:
            continue#the title of the page
        j = i - 1
        while j >= 0 and not lines[j].strip():
            j -= 1
        m = re.match(r'^\.\. _([a-z0-9_]+)-([a-z0-9_-]+):$', lines[j]) if j >= 0 else None
        if not m or m.group(1) != docname:
            bad.append( lines[i].strip() )
    if bad:
        from sphinx.errors import ExtensionError
        raise ExtensionError(
            f'Sections in {docname}.rst without a label like ".. _{docname}-key:"'
            ' (which gives them a persistent URL): ' + '; '.join(bad) )

def _labels_as_section_ids( app, doctree ):
    """Make the label of each section its primary id (used in the URLs of the
    menu, the table of contents, and the links to the section), keeping the id
    made from the title as a secondary id. Docutils adds the id of the label
    (referred to by the target node of the label) after the one from the
    title."""
    from docutils import nodes
    label_ids = { t['refid'] for t in doctree.findall(nodes.target)
                  if t.get('refid') }
    for section in doctree.findall(nodes.section):
        labels = [ i for i in section['ids'] if i in label_ids ]
        if labels:
            section['ids'] = labels + [ i for i in section['ids']
                                        if i not in labels ]

def _without_private_arguments( app, what, name, obj, options, signature,
                                return_annotation ):
    """The signature without arguments starting with an underscore (like
    _recover of MCPLFile, which is for MCPL itself)"""
    import re
    if signature:
        signature = re.sub(r',\s*_[a-z_]+\s*=\s*[^,)]*','',signature)
    return signature, return_annotation

def setup( app ):
    app.connect( 'autodoc-process-docstring', _plaintext_docstring )
    app.connect( 'autodoc-process-signature', _without_private_arguments )
    #(before Sphinx records the ids for the menu and references):
    app.connect( 'doctree-read', _labels_as_section_ids, priority = 100 )
    app.connect( 'builder-inited', _check_page_keys )
    app.connect( 'source-read', _check_section_labels )
    app.connect( 'builder-inited', lambda app : _run_doxygen() )

# -- Generated content ---------------------------------------------------------

def _run_doxygen():
    """XML of the C++ API (mcplcpp.h), for Breathe. Only rerun when the header
    changed."""
    import shutil

    from mcpl_repo_tools.cppapidoc import doxygen_missing_msg, header_file, run_doxygen
    if not shutil.which('doxygen'):
        from sphinx.errors import ConfigError
        raise ConfigError(doxygen_missing_msg)
    xmldir = _autogendir / 'doxygen_xml'
    stamp = xmldir / 'index.xml'
    if ( not stamp.is_file()
         or stamp.stat().st_mtime < header_file().stat().st_mtime ):
        warnings = run_doxygen( xmldir )
        for w in warnings:
            print(f'Doxygen warning: {w}')
    #The body of the C++ API page, in the sections of mcpl_repo_tools.cppapidoc:
    from mcpl_repo_tools.cppapidoc import sphinx_body
    out = _autogendir / 'cpp_api_body.rst'
    content = sphinx_body( xmldir )
    if not out.is_file() or out.read_text() != content:
        out.write_text( content )
    return xmldir

def _cmd_output( name, cmd, cwd = None, extra_env = None, timeout = None ):
    """Write the output of a command to a file in the autogen directory (to be
    included in the pages with literalinclude)."""
    env = { **os.environ, **( extra_env or {} ) }
    env['PYTHONPATH'] = os.pathsep.join([str(_pysrc)]
                                        + [ e for e in [env.get('PYTHONPATH')]
                                            if e ])
    p = subprocess.run( cmd, capture_output = True, env = env, check = False,
                        cwd = cwd, timeout = timeout )
    if p.returncode != 0 or p.stderr:
        raise RuntimeError(f'Command failed: {cmd}\n{p.stderr.decode()}')
    out = _autogendir / name
    txt = p.stdout.decode()
    if not out.is_file() or out.read_text() != txt:
        out.write_text(txt)

_autogendir.mkdir(parents=True,exist_ok=True)
#(Doxygen is run when the build starts, see setup):
breathe_projects = { 'mcplcpp': str(_autogendir / 'doxygen_xml') }
breathe_default_project = 'mcplcpp'
breathe_domain_by_extension = { 'h' : 'cpp' }
#(with the program name of the installed command, not "python -m mcpl"):
for _fn, _args in ( ( 'mcpltool_help.txt', '"-h"' ),
                    ( 'mcpltool_fullhelp.txt', '"--full-help"' ),
                    ( 'mcpltool_help_edit.txt', '"-e","help"' ),
                    ( 'mcpltool_help_hist.txt', '"--hist-help"' ) ):
    _cmd_output( _fn, [ sys.executable, '-c',
                        f'import mcpl;mcpl.app_mcpltool(["mcpltool",{_args}])' ] )

def _latest_news( n = 4 ):
    """The first n items of the news page, for the front page"""
    items, cur = [], None
    for line in ( _docsrc / 'news.rst' ).read_text().splitlines():
        if line.startswith('* '):
            if cur:
                items.append(cur)
            cur = [line]
        elif cur is not None and line.startswith('  '):
            cur.append(line)
        elif cur is not None and not line.strip():
            items.append(cur)
            cur = None
    if cur:
        items.append(cur)
    txt = '\n\n'.join( '\n'.join(e) for e in items[:n] ) + '\n'
    out = _autogendir / 'news_latest.rst'
    if not out.is_file() or out.read_text() != txt:
        out.write_text(txt)

def _stats_outputs():
    """Output of mcpltool -S for the example file of the repository (only
    regenerated when the example file changed)."""
    import shutil
    example = _reporoot / 'examples' / 'example.mcpl'
    workdir = _autogendir / 'stats'
    stamp = workdir / 'done_v3.txt'
    if stamp.is_file() and stamp.stat().st_mtime > example.stat().st_mtime:
        return
    workdir.mkdir(exist_ok=True)
    shutil.copy( example, workdir / 'example.mcpl' )
    tool = [ sys.executable, '-m', 'mcpl' ]
    _cmd_output( 'stats_example.txt', tool + [ '-S', 'example.mcpl' ],
                 cwd = workdir )
    stamp.write_text('done\n')

_latest_news()
#The "Building from source" page, from the same source as INSTALL.md:
def _get_source_page():
    from mcpl_repo_tools.installdoc import produce_get_source_rst
    _autogendir.mkdir( parents = True, exist_ok = True )
    out = _autogendir / 'get_source_body.rst'
    content = produce_get_source_rst()
    if not out.is_file() or out.read_text() != content:
        out.write_text( content )
_get_source_page()

#The C API reference, from the declarations and comments in mcpl.h:
def _c_api_page():
    from mcpl_repo_tools.capidoc import produce_c_api_rst
    _autogendir.mkdir( parents = True, exist_ok = True )
    out = _autogendir / 'c_api_body.rst'
    content = produce_c_api_rst()
    if not out.is_file() or out.read_text() != content:
        out.write_text( content )
_c_api_page()
#(the macro in front of all functions in mcpl.h):
c_id_attributes = [ 'MCPL_API' ]
#(standard C types, which are not documented here):
nitpick_ignore += [ ( 'c:identifier', t )
                   for t in ( 'int8_t', 'uint8_t', 'int16_t', 'uint16_t',
                              'int32_t', 'uint32_t', 'int64_t', 'uint64_t',
                              'size_t', 'wchar_t' ) ]
_stats_outputs()

def _viewer_outputs():
    """Picture of the viewer of mcpltool -w, in a window with Tk, as shown with
    the command on the usage_cmdline page: mcpltool runs in the window until
    the file is read, and then the window is grabbed and closed as by the
    user. The window is shown on a display of its own, with Xvfb, so nothing
    appears on the screen. The picture is always taken from the current code
    (the website can not be built without Xvfb), except that a picture less
    than an hour old is reused when the example file and the Python code did
    not change since."""
    import shutil
    import tempfile
    import time
    example = _reporoot / 'examples' / 'example.mcpl'
    sources = [ example, *( _reporoot / 'mcpl_python' / 'src' / 'mcpl' ).glob('*.py') ]
    out = _autogendir / 'viewer.png'
    if out.is_file():
        t = out.stat().st_mtime
        if t > time.time() - 3600 and t > max( f.stat().st_mtime for f in sources ):
            return
    xvfb = shutil.which('Xvfb')
    if not xvfb:
        from mcpl_repo_tools._climode_sphinx import xvfb_missing_msg
        from sphinx.errors import ConfigError
        raise ConfigError(xvfb_missing_msg)
    with tempfile.TemporaryDirectory() as tmpdir:
        workdir = pathlib.Path(tmpdir)
        shutil.copy( example, workdir / 'example.mcpl' )
        picture = workdir / 'viewer.png'
        code = f'''
import mcpl
import mcpl._guiviewertk as guiviewertk
from PIL import Image, ImageGrab
#(no warning about fonts without Xft, which depends on the Tk installed):
guiviewertk._check_fonts = lambda root : None
class Grabbed(guiviewertk.GUIViewerTk):
    def __init__( self, viewer, root ):
        super().__init__(viewer,root)
        root.geometry('1400x900+0+0')
        root.after(500,self._grab_when_read)
    def _grab_when_read( self ):
        if self.logic.v.reading:
            self.root.after(200,self._grab_when_read)
            return
        self.root.update()
        x, y = self.root.winfo_rootx(), self.root.winfo_rooty()
        w, h = self.root.winfo_width(), self.root.winfo_height()
        #(with 256 colours, which is enough for the picture, and keeps it small):
        image = ImageGrab.grab(bbox=(x,y,x+w,y+h)).convert('RGB')
        image.quantize(colors=256,method=Image.Quantize.MEDIANCUT,
                       dither=Image.Dither.NONE).save({str(picture)!r},optimize=True)
        self.close_window()
guiviewertk.GUIViewerTk = Grabbed
mcpl.app_mcpltool(['mcpltool','-w','example.mcpl'])
'''
        #(Xvfb chooses a free display, whose number it writes to the pipe):
        rfd, wfd = os.pipe()
        server = subprocess.Popen( [ xvfb, '-displayfd', str(wfd), '-screen', '0',
                                     '1600x1000x24', '-nolisten', 'tcp' ],
                                   pass_fds = ( wfd, ), stdout = subprocess.DEVNULL,
                                   stderr = subprocess.DEVNULL )
        os.close(wfd)
        try:
            with os.fdopen(rfd) as f:
                display = f.readline().strip()
            if not display:
                raise RuntimeError('Xvfb did not start')
            _cmd_output( 'viewer.log', [ sys.executable, '-c', code ], cwd = workdir,
                         extra_env = { 'DISPLAY' : f':{display}' }, timeout = 600 )
        finally:
            server.terminate()
            server.wait()
        if not picture.is_file():
            raise RuntimeError('The viewer did not produce its picture')
        shutil.copy( picture, out )

_viewer_outputs()

#The examples of expressions (also shown by mcpltool -e help and --hist-help,
#and the viewer), on the usage_expressions page:
def _expression_examples():
    from mcpl._exprhelp import examples
    titles = { 'edit' : 'Edits (``-e``)', 'hist' : 'Histograms (``-H``)' }
    parts = []
    for topic, title in titles.items():
        parts += [ title, '~' * len(title), '' ]
        for group, note, rows in examples[topic]:
            parts += [ f'**{group}**', '' ] + ( [ note, '' ] if note else [] )
            for expr, what in rows:
                parts += [ f'``{expr}``', f'   {what}', '' ]
    content = '\n'.join(parts)
    out = _autogendir / 'expression_examples.rst'
    if not out.is_file() or out.read_text() != content:
        out.write_text(content)
_expression_examples()

#The table of the kinds of plots each option of histogram strings can be used
#for, on the usage_expressions page:
def _hist_option_kinds():
    from mcpl._histstring import _option_kinds, _plot_kinds
    kinds = list(_plot_kinds)
    rows = [ [ 'Option' ] + [ _plot_kinds[k][:1].upper() + _plot_kinds[k][1:] for k in kinds ] ]
    rows += [ [ f'``{name}``' ] + [ 'yes' if k in used else '' for k in kinds ]
              for name, used in _option_kinds.items() ]
    lines = [ '.. list-table::', '   :header-rows: 1', '' ]
    for row in rows:
        lines += [ f'   * - {row[0]}' ] + [ f'     - {c}' for c in row[1:] ]
    content = '\n'.join(lines) + '\n'
    out = _autogendir / 'hist_option_kinds.rst'
    if not out.is_file() or out.read_text() != content:
        out.write_text(content)
_hist_option_kinds()

#The examples on the usage_cmdline page: each command is run (in a scratch
#directory with a copy of the example file), and the command and its output
#are shown, so the page is always up to date with the actual tool:
_cmdline_examples = [
    #(name, command, and whether it is hidden; in the order they are run):
    ( 'inspect', 'mcpltool example.mcpl', False ),
    ( 'edit_show', ( 'mcpltool -n -e "pdgcode == gamma and ekin > 1MeV"'
                     ' example.mcpl' ), False ),
    ( 'extract_e', ( 'mcpltool -x -e "pdgcode == neutron"'
                     ' example.mcpl neutrons.mcpl.gz' ), False ),
    ( 'extract_ls',
      'mcpltool -x -l1 -s123 example.mcpl one.mcpl.gz', False ),
    ( 'setup1',
      'mcpltool -x --no-comment -l300 example.mcpl file1.mcpl.gz', True ),
    ( 'setup2', ( 'mcpltool -x --no-comment -s300 -l300'
                  ' example.mcpl file2.mcpl.gz' ), True ),
    ( 'setup3',
      'mcpltool -x --no-comment -s600 example.mcpl file3.mcpl.gz', True ),
    ( 'merge', ( 'mcpltool -m newfile.mcpl.gz'
                 ' file1.mcpl.gz file2.mcpl.gz file3.mcpl.gz' ), False ),
    ( 'dryrun', ( 'mcpltool -x -d -e "ekin < 1MeV"'
                  ' example.mcpl slow.mcpl.gz' ), False ),
    ( 'edit', ( 'mcpltool -x -e "pdgcode == neutron and ekin < 1MeV;'
                ' z = 0cm; wavelength = 1.8Aa; hypot(x,y) < 10cm"'
                ' example.mcpl slow.mcpl.gz' ), False ),
    ( 'code', ( 'mcpltool -x --code=c -e "pdgcode == neutron and ekin < 1MeV;'
                ' z = 0cm" example.mcpl' ), False ),
    ( 'forcemerge', ( 'mcpltool --forcemerge newfile2.mcpl.gz'
                      ' example.mcpl slow.mcpl.gz' ), False ),
    ( 'hist', ( 'mcpltool -H "ekin/MeV;logx=1"'
                ' -o cmdline_hist.png example.mcpl' ), True ),
    ( 'hist_term', ( 'mcpltool -t -H "ekin/MeV;logx=1"'
                     ' example.mcpl' ), False ),
    ( 'hist_print', ( 'mcpltool -t -H "ekin/eV;lethargy=1;bins=8;print=1"'
                      ' -e "pdgcode == neutron" example.mcpl' ), False ),
    ( 'text', 'mcpltool --text example.mcpl out.txt', False ),
]

#The mcpltool command, run like the installed command (with that program name):
_mcpltool_cmd = [ sys.executable, '-c', 'import sys;sys.argv[0]="mcpltool";'
                  + 'from mcpl._cli import main;main()' ]

def _cmdline_examples_outputs():
    """Run the commands of _cmdline_examples, and write each (non-hidden)
    command and its output to cmdline_<name>.txt in the autogen directory.
    Only rerun when the example file, this file, or the mcpl Python sources
    changed."""
    import re
    import shlex
    import shutil
    def shown( cmd ):
        #The command, broken into lines (before options) of at most 78 chars:
        #(quoted arguments are kept together with the option before them):
        units = []
        for w in re.findall( r'"[^"]*"|\S+', cmd ):
            if w.startswith('"') and units:
                units[-1] += ' ' + w
            else:
                units.append( w )
        lines = [ '$' ]
        for u in units:
            if len(lines[-1]) + 1 + len(u) > 76 and u.startswith('-'):
                lines[-1] += ' \\'
                lines.append( '   ' )
            lines[-1] += ' ' + u
        return '\n'.join( lines ) + '\n'
    example = _reporoot / 'examples' / 'example.mcpl'
    workdir = _autogendir / 'cmdline'
    stamp = workdir / 'done.txt'
    sources = [ example, pathlib.Path(__file__) ] + list(_pysrc.rglob('*.py'))
    if ( stamp.is_file() and stamp.stat().st_mtime
         > max( f.stat().st_mtime for f in sources ) ):
        return
    shutil.rmtree( workdir, ignore_errors = True )
    workdir.mkdir( parents = True )
    shutil.copy( example, workdir / 'example.mcpl' )
    tool = _mcpltool_cmd
    for name, cmd, hidden in _cmdline_examples:
        args = shlex.split(cmd)
        assert args[0] == 'mcpltool'
        _cmd_output( f'cmdline_{name}.out', tool + args[1:], cwd = workdir )
        out = _autogendir / f'cmdline_{name}.out'
        if not hidden:
            txt = shown( cmd ) + out.read_text()
            dest = _autogendir / f'cmdline_{name}.txt'
            if not dest.is_file() or dest.read_text() != txt:
                dest.write_text( txt )
        out.unlink()
    ( workdir / 'cmdline_hist.png' ).replace( _autogendir / 'cmdline_hist.png' )
    lines = ( workdir / 'out.txt' ).read_text().splitlines()
    ( _autogendir / 'cmdline_text_head.txt' ).write_text(
        '\n'.join( lines[:10] ) + '\n' )
    stamp.write_text('done\n')

_cmdline_examples_outputs()

def _extra_outputs():
    """Build mcpl_core and mcpl_extra (with the converters for MCNP and PHITS)
    with CMake, and write the outputs of the converter commands shown on the
    pages of the converters to the autogen directory. Only rerun when their
    sources, the example file, or this file changed."""
    import shutil
    example = _reporoot / 'examples' / 'example.mcpl'
    sources = [ example, pathlib.Path(__file__) ]
    for d in ( 'mcpl_core', 'mcpl_extra' ):
        sources += [ f for f in ( _reporoot / d ).rglob('*') if f.is_file() ]
    workdir = _autogendir / 'extra'
    stamp = workdir / 'done.txt'
    if ( stamp.is_file() and stamp.stat().st_mtime
         > max( f.stat().st_mtime for f in sources ) ):
        return
    shutil.rmtree( workdir, ignore_errors = True )
    inst = workdir / 'install'
    for pkg in ( 'mcpl_core', 'mcpl_extra' ):
        bld = workdir / 'build' / pkg
        for cmd in ( [ 'cmake', '-S', _reporoot / pkg, '-B', bld,
                       '-DCMAKE_BUILD_TYPE=Release',
                       f'-DCMAKE_INSTALL_PREFIX={inst}',
                       f'-DCMAKE_PREFIX_PATH={inst}' ],
                     [ 'cmake', '--build', bld, '--parallel' ],
                     [ 'cmake', '--install', bld ] ):
            p = subprocess.run( [ str(e) for e in cmd ], capture_output = True,
                                check = False )
            if p.returncode != 0:
                raise RuntimeError(f'Command failed: {cmd}\n'
                                   f'{p.stdout.decode()}{p.stderr.decode()}')
    libdir = subprocess.run( [ str( inst / 'bin' / 'mcpl-config' ),
                               '--show', 'libdir' ], capture_output = True,
                             check = True ).stdout.decode().strip()
    env = {}
    for var in ( 'LD_LIBRARY_PATH', 'DYLD_LIBRARY_PATH' ):
        env[var] = os.pathsep.join( [ libdir ] + [ e for e in
                                                   [os.environ.get(var)] if e ] )
    rundir = workdir / 'run'
    rundir.mkdir()
    shutil.copy( example, rundir / 'example.mcpl' )
    for name, cmd in ( ( 'ssw2mcpl_help', 'ssw2mcpl --help' ),
                       ( 'mcpl2ssw_help', 'mcpl2ssw --help' ),
                       ( 'phits2mcpl_help', 'phits2mcpl --help' ),
                       ( 'mcpl2phits_help', 'mcpl2phits --help' ),
                       ( 'mcpl2phits', 'mcpl2phits example.mcpl phits.dmp' ),
                       ( 'phits2mcpl', 'phits2mcpl phits.dmp newfile.mcpl.gz' ),
                       ( 'phits_inspect', 'mcpltool newfile.mcpl.gz' ) ):
        args = cmd.split()
        args = ( _mcpltool_cmd if args[0] == 'mcpltool'
                 else [ str( inst / 'bin' / args[0] ) ] ) + args[1:]
        _cmd_output( f'extra/{name}.txt', args, cwd = rundir, extra_env = env )
        out = _autogendir / 'extra' / f'{name}.txt'
        out.write_text( f'$ {cmd}\n' + out.read_text() )
    stamp.write_text('done\n')

_extra_outputs()

# -- Options for HTML output ---------------------------------------------------

html_theme = 'sphinx_rtd_theme'
html_static_path = ['_static']
#(the MCPL paper, at the same URL as on the earlier website, mcpl.pdf):
html_extra_path = ['_extra']
html_css_files = ['custom.css']
#(collapsible entries on the API reference pages):
html_js_files = ['apitoggle.js']
#The MCPL logo (from https://github.com/mctools/mcpl-logo), in the variant for
#dark backgrounds, since it is on the dark background of the sidebar:
html_logo = '_static/mcpl-logo-dark.svg'
html_favicon = '_static/favicon.svg'
html_theme_options = {
    'logo_only': True,#(the logo has the name)
    'collapse_navigation' : False,
    'sticky_navigation': False,#(the menu does not scroll along with the page)
    'navigation_with_keys': True,#navigate with left/right arrow keys
    'navigation_depth': 4,
}
