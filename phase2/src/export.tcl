read_db $::env(LAYOUTS)/sky130hs/$::env(CASE)/routed.odb
load $::env(PLUGIN) Extract
puts "DBU [[ord::get_db_block] getDbUnitsPerMicron]"
export_layers [[ord::get_db] getId] $::env(OUT)/routing.txt
