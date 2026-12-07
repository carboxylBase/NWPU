set pagination off
set confirm off
set $phase_count = 0
set $secret_seen = 0
break init_driver
commands
silent
return (int)0
continue
end
break driver_post
commands
silent
return (int)0
continue
end
break explode_bomb
commands
silent
printf "OFFLINE_VALIDATION_FAILED\n"
quit 99
end
break phase_defused
commands
silent
set $phase_count = $phase_count + 1
printf "PHASE_PASSED %d\n", $phase_count
continue
end
break secret_phase
commands
silent
set $secret_seen = 1
printf "SECRET_PHASE_REACHED\n"
continue
end
run -p offline -f solution.txt
if $phase_count != 7
quit 1
end
if $secret_seen != 1
quit 2
end
if $_exitcode != 0
quit 3
end
printf "OFFLINE_VALIDATION_PASS phases=%d secret=%d\n", $phase_count, $secret_seen
