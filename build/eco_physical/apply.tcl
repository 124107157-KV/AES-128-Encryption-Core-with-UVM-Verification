set exit_on_error 1

set root $::env(AES_ECO_ROOT)

read_liberty $::env(AES_ECO_LIB)
read_db $::env(AES_ECO_ODB)

set db [ord::get_db]
set block [ord::get_db_block]

proc connections {inst} {
    set result {}

    foreach iterm [$inst getITerms] {
        set pin [[$iterm getMTerm] getName]
        set net [$iterm getNet]

        if {$net eq "NULL" || $net eq ""} {
            set name "UNCONNECTED"
        } else {
            set name [$net getName]
        }

        lappend result [list $pin $name]
    }

    return [lsort $result]
}

remove_fillers

set file [open "$root/replacements.tsv" r]
set count 0

while {[gets $file line] >= 0} {
    if {[string trim $line] eq ""} {
        continue
    }

    lassign [split $line "\t"] name old new

    set inst [$block findInst $name]

    if {$inst eq "NULL" || $inst eq ""} {
        error "Instance not found: $name"
    }

    set actual [[$inst getMaster] getName]

    if {$actual ne $old} {
        error "Master mismatch: $name $actual != $old"
    }

    set master [$db findMaster $new]

    if {$master eq "NULL" || $master eq ""} {
        error "Replacement master not found: $new"
    }

    set before [connections $inst]

    if {![$inst swapMaster $master]} {
        error "Master replacement failed: $name"
    }

    if {[connections $inst] ne $before} {
        error "Connectivity changed: $name"
    }

    incr count

    puts "RESIZED: $name $old -> $new"
}

close $file

if {$count != 24} {
    error "Expected 24 replacements, got $count"
}

# Move receiving buffers close to their drivers.

foreach pair {
    {_13778_ wire1579}
    {_13573_ wire1599}
    {_13279_ wire2497}
} {
    lassign $pair driver_name buffer_name

    set driver [$block findInst $driver_name]
    set buffer [$block findInst $buffer_name]

    if {$driver eq "NULL" || $buffer eq "NULL"} {
        error "Driver or buffer missing: $pair"
    }

    if {[$buffer isFixed]} {
        error "Cannot move fixed instance: $buffer_name"
    }

    set box [$driver getBBox]
    set oldbox [$buffer getBBox]

    set x [$box xMax]
    set y [$box yMin]

    puts "MOVE: $buffer_name"
    puts "OLD: [$oldbox xMin] [$oldbox yMin]"
    puts "NEW TARGET: $x $y"

    $buffer setLocation $x $y
}

# Relegalize all movable cells.

detailed_placement

set placement_result [check_placement -verbose]

if {$placement_result ne "" && $placement_result ne "0"} {
    error "Placement legality check failed"
}

write_db "$root/aes.odb"
write_def "$root/aes.def"

write_verilog "$root/aes.nl.v"

write_verilog -include_pwr_gnd "$root/aes.pnl.v"

puts "PHYSICAL ECO REPLACEMENTS: $count"
puts "PHYSICAL ECO CHECKPOINT READY"

exit
