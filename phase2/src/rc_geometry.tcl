set root $::env(OR_SRC)/src
read_lef $root/drt/test/Nangate45/Nangate45_tech.lef
read_lef $root/drt/test/Nangate45/Nangate45_stdcell.lef
read_def $::env(DESIGN)
load $::env(PLUGIN) Extract
export_layers [[ord::get_db] getId] $::env(OUTPUT)
puts "DBU [[ord::get_db_block] getDbUnitsPerMicron]"
