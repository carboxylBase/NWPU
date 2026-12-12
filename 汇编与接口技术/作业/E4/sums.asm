.model small
.stack 100h
SUMMING macro COUNT, VALUES
    local AGAIN
    mov cx, COUNT
    mov si, offset VALUES
    sub ax, ax
AGAIN:
    add al, [si]
    adc ah, 0
    inc si
    loop AGAIN
endm

.data
DATA1 db 89,75,98,91,65
SUM1 dw 0
DATA2 db 86,69,99,14,93,99,54,39
SUM2 dw 0
DATA3 db 10 dup (99)
SUM3 dw 0
.code
main:
    mov ax, @data
    mov ds, ax
    SUMMING 5, DATA1
    mov SUM1, ax
    call print_ax
    SUMMING 8, DATA2
    mov SUM2, ax
    call print_ax
    SUMMING 10, DATA3
    mov SUM3, ax
    call print_ax
    mov ax, 4C00h
    int 21h

print_ax proc near
    xor cx, cx
    mov bx, 10
split:
    xor dx, dx
    div bx
    push dx
    inc cx
    or ax, ax
    jnz split
emit:
    pop dx
    add dl, '0'
    mov ah, 02h
    int 21h
    loop emit
    mov dl, 13
    int 21h
    mov dl, 10
    int 21h
    ret
print_ax endp
end main
