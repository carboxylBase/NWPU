; 黄知远  2023301053  E5  2026-12-12
; Task 4 - eight lamps, PA7 (D9) to PA0 (D1) and back
.model small
.stack 100h

PORT_A    equ 40h
PORT_CTRL equ 46h

.data
pattern_code db 80h
flag_shift   db 0

.code
main proc far
    cli
    mov ax, @data
    mov ds, ax
    mov al, 80h             ; mode 0, all outputs
    out PORT_CTRL, al
show:
    mov al, pattern_code
    out PORT_A, al
    call delay

    cmp al, 01h
    je turn
    cmp al, 80h
    jne move_lamp
turn:
    xor flag_shift, 1       ; change direction only at an end
move_lamp:
    cmp flag_shift, 0
    je to_high
    shr pattern_code, 1
    jmp show
to_high:
    shl pattern_code, 1
    jmp show
main endp

delay proc near
    mov cx, 28000
hold_lamp:
    loop hold_lamp
    ret
delay endp
end main
