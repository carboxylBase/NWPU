; 黄知远  2023301053  E6  2026-12-12
; Task 5 - read the low nibble of PA, display 0..F on PB
.model small
.stack 100h

PORT_A    equ 40h
PORT_B    equ 42h
PORT_CTL equ 46h

.data
; Common cathode, PB0..PB6 = a..g. Lower-case b and d.
Pattern_Table db 3Fh,06h,5Bh,4Fh,66h,6Dh,7Dh,07h
              db 7Fh,6Fh,77h,7Ch,39h,5Eh,79h,71h

.code
main proc far
    cli
    mov ax, @data
    mov ds, ax
    mov bx, offset Pattern_Table
    mov al, 90h             ; mode 0, PA input, PB output
    out PORT_CTL, al
sample:
    in al, PORT_A
    and al, 0Fh             ; open = 1, closed = 0
    xlat
    out PORT_B, al
    jmp sample
main endp
end main
