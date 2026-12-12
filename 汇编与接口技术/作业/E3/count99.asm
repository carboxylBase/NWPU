.model small
.stack 64
.data
COUNTER_VALUE db 99h
.code
main:
    mov ax, @data
    mov ds, ax
    mov al, COUNTER_VALUE
again:
    sub al, 1
    das
    mov COUNTER_VALUE, al
    jnz again
    mov ax, 4C00h
    int 21h
end main
