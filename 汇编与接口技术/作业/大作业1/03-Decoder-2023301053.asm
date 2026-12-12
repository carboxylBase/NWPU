; 8086 / MS-DOS. The dictionary is a permutation of a..z.
.model small
.stack 100h

.data
STR_dictionary db 'qwertyuiopasdfghjklzxcvbnm$'
STR_encoded    db 'o ight vt eqf qeiotct uggr ukqrtl of zit yofqs tbqdl.','$'
STR_decoded    db ($ - STR_encoded) dup (?)
inverse        db 26 dup (?)
key_msg        db 'Alphabet : $'
in_msg         db 13,10,'Encoded  : $'
out_msg        db 13,10,'Decoded  : $'
newline        db 13,10,'$'

.code
main proc far
    mov ax, @data
    mov ds, ax
    mov es, ax
    cld

    mov bx, offset inverse
    mov si, offset STR_dictionary
    call build_inverse
    mov si, offset STR_encoded
    mov di, offset STR_decoded
    call decode

    mov dx, offset key_msg
    call display
    mov dx, offset STR_dictionary
    call display
    mov dx, offset in_msg
    call display
    mov dx, offset STR_encoded
    call display
    mov dx, offset out_msg
    call display
    mov dx, offset STR_decoded
    call display
    mov dx, offset newline
    call display
    mov ax, 4c00h
    int 21h
main endp

; DS:SI = dictionary, DS:BX = inverse table
build_inverse proc near
    mov cx, 26
    mov dl, 'a'
    xor ah, ah
build_next:
    lodsb
    sub al, 'a'
    mov di, ax
    mov [bx+di], dl
    inc dl
    loop build_next
    ret
build_inverse endp

; DS:BX = inverse table, DS:SI = ciphertext, ES:DI = output
decode proc near
read_next:
    lodsb
    cmp al, '$'
    je finish
    cmp al, 'a'
    jb copy_byte
    cmp al, 'z'
    ja copy_byte
    sub al, 'a'
    xlat
copy_byte:
    stosb
    jmp read_next
finish:
    stosb                       ; copy '$' as well
    ret
decode endp

display proc near
    mov ah, 09h
    int 21h
    ret
display endp
end main
