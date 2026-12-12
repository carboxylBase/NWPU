.model small
.stack 64
.data
DATA1     dw 0E35Bh
CONT_HIGH dw 0
.code
main:
    mov ax, @data
    mov ds, ax
    mov ax, DATA1
    not ax
    xor bx, bx
    mov cx, 16
bit_loop:
    shr ax, 1
    adc bx, 0
    loop bit_loop
    mov CONT_HIGH, bx
    mov ax, 4C00h
    int 21h
end main
