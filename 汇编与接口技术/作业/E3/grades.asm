.model small
.stack 64
.data
GRADES  db 45h,57h,60h,2Dh,4Bh
N       equ $ - GRADES
HIGHEST db 0
LOWEST  db 0
SUM     dw 0
AVERAGE db 0
.code
main:
    mov ax, @data
    mov ds, ax
    xor si, si
    xor ax, ax
    xor bx, bx
    mov dl, GRADES
    mov dh, dl
    mov cx, N
scan:
    mov bl, GRADES[si]
    add ax, bx
    cmp bl, dl
    jae check_max
    mov dl, bl
check_max:
    cmp bl, dh
    jbe advance
    mov dh, bl
advance:
    inc si
    loop scan
    mov LOWEST, dl
    mov HIGHEST, dh
    mov SUM, ax
    mov bl, N
    div bl
    mov AVERAGE, al
    mov ax, 4C00h
    int 21h
end main
