# Relocate the packaged Tcl startup without altering the installation.
set path $::env(MAGICROOT)/tcl/magic.tcl
set f [open $path]; set body [read $f]; close $f
set argv [list -dnull -nowrapper -rcfile /dev/null -T $::env(TECH)]
set argc [llength $argv]
set body [string map [list /usr/lib/x86_64-linux-gnu/magic $::env(MAGICROOT)] $body]
set body [string map [list "set argafter" "set CAD_ROOT \[file dirname \$::env(MAGICROOT)\]\nset argafter"] $body]
eval $body
source $::env(ACTIONS)
