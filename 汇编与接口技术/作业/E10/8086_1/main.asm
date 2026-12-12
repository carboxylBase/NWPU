; 黄知远  2023301053  E10  2026-12-12
; E10: 8259A IR0 -> INT 40h. Q0 is at the top, Q7 at the bottom.
.MODEL SMALL
.STACK 100h
PIC_CMD EQU 60h
PIC_DAT EQU 62h
LAMP    EQU 68h
IDLE_IO EQU 40h             ; Y0 unused; Y4 already selects the PIC
VECTOR  EQU 40h

.DATA
pattern_code db 01h

.CODE
MAIN PROC FAR
    cli
    mov ax, @data
    mov ds, ax
    xor ax, ax
    mov es, ax
    mov word ptr es:[VECTOR*4], OFFSET MY_ISR
    mov word ptr es:[VECTOR*4+2], cs

    mov al, 1Bh             ; level-triggered, single PIC, ICW4 follows
    out PIC_CMD, al
    mov al, VECTOR
    out PIC_DAT, al
    mov al, 09h             ; buffered slave, normal EOI, 8086 mode
    out PIC_DAT, al
    mov al, 0FEh            ; unmask IR0 only
    out PIC_DAT, al

    mov al, pattern_code
    out LAMP, al
    mov al, VECTOR
    sti
fix_bus:
    out IDLE_IO, al         ; keep 40h on the data bus (lab fig. 6.4)
    jmp fix_bus
MAIN ENDP

MY_ISR PROC FAR
    push ax
    mov al, pattern_code
    ror al, 1               ; top wraps to bottom
    mov pattern_code, al
    out LAMP, al

    mov al, 0Ah             ; OCW3: read IRR until IR0 drops
    out PIC_CMD, al
wait_release:
    in al, PIC_CMD
    test al, 1
    jnz wait_release
    mov al, 20h             ; non-specific EOI
    out PIC_CMD, al
    pop ax
    iret
MY_ISR ENDP
END MAIN
