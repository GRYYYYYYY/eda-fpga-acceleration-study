read_db $::env(LAYOUTS)/sky130hs/$::env(CASE)/routed.odb
set f [open instances.tsv w]
foreach inst [[ord::get_db_block] getInsts] {
    puts $f "[[$inst getMaster] getName] [$inst getOrient] [$inst getOrigin]"
}
close $f
puts "DBU [[ord::get_db_block] getDbUnitsPerMicron]"
exit
