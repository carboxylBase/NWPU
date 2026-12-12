; 8086 crossroads | 7  2023301053  Huang Zhiyuan
.MODEL SMALL
.STACK 100h

PIT0     EQU 48h
PIT_CTL  EQU 4Eh
PIC_CMD  EQU 50h
PIC_DAT  EQU 52h
PPI_A    EQU 60h
PPI_B    EQU 62h
PPI_CTL  EQU 66h
IRQ0_VEC EQU 40h

.DATA
; PB0..PB5: RV YV GV RH YH GH. State 0 occurs only at startup.
lights   DB 3Fh, 0Ch, 0Ah, 21h, 11h
seconds  DB 3,   12,   5,  10,   5
phase    DW 0
left_s   DB ?

.CODE
MAIN PROC FAR
    cli
    mov ax, @data
    mov ds, ax
    xor ax, ax
    mov es, ax
    mov word ptr es:[IRQ0_VEC*4], OFFSET MY_ISR
    mov word ptr es:[IRQ0_VEC*4+2], cs

    mov al, 80h             ; 8255 mode 0, outputs
    out PPI_CTL, al
    xor bx, bx
    call SetPhase

    mov al, 14h             ; 8253 timer 0, mode 2, LSB only
    out PIT_CTL, al
    mov al, 6               ; CLK0 = 6 Hz -> OUT0 = 1 Hz
    out PIT0, al

    mov al, 13h             ; 8259 single, edge trigger, ICW4 follows
    out PIC_CMD, al
    mov al, IRQ0_VEC
    out PIC_DAT, al
    mov al, 01h             ; 8086, normal EOI
    out PIC_DAT, al
    mov al, 0FEh            ; only IR0
    out PIC_DAT, al
    sti
FIX_BUG:                    ; template bus drive, PA has no lamps
    mov dx, PPI_A
    mov al, IRQ0_VEC
    out dx, al
    jmp FIX_BUG
MAIN ENDP

SetPhase PROC NEAR
    mov phase, bx
    mov al, seconds[bx]
    mov left_s, al
    mov al, lights[bx]
    out PPI_B, al
    ret
SetPhase ENDP

MY_ISR PROC FAR
    push ax
    push bx
    dec left_s
    jnz SendEOI
    mov bx, phase
    inc bx
    cmp bx, 5
    jb Apply
    mov bx, 1               ; EWYellow -> NSPass
Apply:
    call SetPhase
SendEOI:
    mov al, 20h
    out PIC_CMD, al
    pop bx
    pop ax
    iret
MY_ISR ENDP
END MAIN
