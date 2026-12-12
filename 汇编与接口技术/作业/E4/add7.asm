.model small
.stack 100h
.data
; GBK prompts: first number, second number, sum
p1 db 0CAh,0E4h,0C8h,0EBh,0B5h,0DAh,0D2h,0BBh
   db 0B8h,0F6h,0CAh,0FDh,0D7h,0D6h,0A3h,0BAh,'$'
p2 db 0CAh,0E4h,0C8h,0EBh,0B5h,0DAh,0B6h,0FEh
   db 0B8h,0F6h,0CAh,0FDh,0D7h,0D6h,0A3h,0BAh,'$'
p3 db 0D7h,0DCh,0BAh,0CDh,0CEh,0AAh,0A3h,0BAh,'$'
crlf db 13,10,'$'
buf db 9,0,9 dup (?)
a db 7 dup (?)
b db 7 dup (?)
total db 8 dup (?),'$'
.code
main:
    mov ax, @data
    mov ds, ax
    mov di, offset a
    mov dx, offset p1
    call read7
    mov di, offset b
    mov dx, offset p2
    call read7
    mov si, 6
    mov cx, 7
    clc
digit:
    mov al, a[si]
    adc al, b[si]
    aaa             ; AL=digit, CF=carry
    mov total[si+1], al
    dec si          ; preserve CF
    loop digit
    mov al, 0
    adc al, 0
    mov total, al
    xor si, si
    mov cx, 8
to_ascii:
    add total[si], '0'
    inc si
    loop to_ascii
    mov dx, offset p3
    call puts
    mov si, offset total
skip_zero:
    cmp si, offset total+7
    je show
    cmp byte ptr [si], '0'
    jne show
    inc si
    jmp skip_zero
show:
    mov dx, si
    call puts
    mov dx, offset crlf
    call puts
    mov ax, 4C00h
    int 21h

read7 proc near
retry:
    push dx
    call puts
    mov buf[1], 0
    mov dx, offset buf
    mov ah, 0Ah
    int 21h
    mov dx, offset crlf
    call puts
    pop dx
    cmp buf[1], 7
    jne retry
    mov bx, di
    xor si, si
convert:
    mov al, buf[si+2]
    sub al, '0'
    cmp al, 9
    ja retry
    mov [bx+si], al
    inc si
    cmp si, 7
    jb convert
    ret
read7 endp

puts proc near
    mov ah, 09h
    int 21h
    ret
puts endp
end main
