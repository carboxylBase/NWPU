; 黄知远  2023301053  E7  2026-12-12
; Task 6 - six multiplexed digits, most significant first
.model small
.stack 100h

PORT_B    equ 42h
PORT_C    equ 44h
PORT_CTL equ 46h

.data
; PB0..PB5 = A..F, PB6 and PB7 drive the two middle bars.
Pattern_Table db 3Fh,06h,0DBh,0CFh,0E6h,0EDh,0FDh,07h
              db 0FFh,0EFh,0F7h,0FCh,039h,0DEh,0F9h,0F1h
DATA1 db 1,2,3,4,5,6        ; unpacked BCD

.code
main proc far
    cli
    cld
    mov ax, @data
    mov ds, ax
    mov bx, offset Pattern_Table
    mov al, 80h             ; mode 0, all outputs
    out PORT_CTL, al
scan:
    mov si, offset DATA1
    mov dl, 0FEh            ; PC0 low selects the leftmost digit
    mov dh, 6
next_digit:
    xor al, al
    out PORT_B, al           ; blank before changing digits
    mov al, dl
    out PORT_C, al
    lodsb
    xlat
    out PORT_B, al
    call delay
    rol dl, 1
    dec dh
    jnz next_digit
    jmp scan
main endp

delay proc near
    mov cx, 120
hold_digit:
    loop hold_digit
    ret
delay endp
end main
