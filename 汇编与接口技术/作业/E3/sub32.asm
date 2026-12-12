.model small
.stack 64
.data
DATA1 dd 0B9963CE7h
DATA2 dd 04FA23B8Dh
DATA3 dd 0
.code
main:
    mov ax, @data
    mov ds, ax
    xor si, si
    mov cx, 4
    clc
next_byte:
    mov al, byte ptr DATA1[si]
    sbb al, byte ptr DATA2[si]
    mov byte ptr DATA3[si], al
    inc si              ; keep CF
    loop next_byte
    mov ax, 4C00h
    int 21h
end main
