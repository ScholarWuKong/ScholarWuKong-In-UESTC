set pagination off
set confirm off
set $ok = 0
set $okp = 0
set $fail = 0
set $fi = 0
set $fip = 0
break print_ok
commands
silent
set $ok = $ok + 1
continue
end
break print_ok_plus
commands
silent
set $okp = $okp + 1
continue
end
break print_fail
commands
silent
set $fail = $fail + 1
continue
end
break print_fail_info
commands
silent
set $fi = $fi + 1
continue
end
break print_fail_info_plus
commands
silent
set $fip = $fip + 1
continue
end
run
printf "COUNTS ok=%d ok_plus=%d fail=%d fail_info=%d fail_info_plus=%d total=%d\n", $ok, $okp, $fail, $fi, $fip, $ok+$okp+$fail+$fi+$fip
