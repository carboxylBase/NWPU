.model small
.stack 100h
.data
prompt db 'What is your name? $'
buf    db 41, 0, 41 dup (?)
.code
main:
    mov ax, @data
    mov ds, ax
    mov ax, 0003h         ; clear screen
    int 10h
    mov dh, 15
    call at20
    mov dx, offset prompt
    mov ah, 09h
    int 21h
    mov dx, offset buf
    mov ah, 0Ah
    int 21h
    mov dh, 17
    call at20
    xor cx, cx
    mov cl, buf[1]
    mov dx, offset buf+2
    mov bx, 1             ; stdout
    mov ah, 40h
    int 21h
    mov ax, 4C00h
    int 21h

at20 proc near
    mov bh, 0
    mov dl, 20
    mov ah, 02h
    int 10h
    ret
at20 endp
end main
