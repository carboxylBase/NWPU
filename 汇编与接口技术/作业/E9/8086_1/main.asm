; 黄知远  2023301053  E9  2026-12-12
; E9: OUT1 rising edge advances one LED (D11 -> D4).
.MODEL SMALL
.STACK 100h
.CODE
INPUT_PORT EQU 40h
PIT1       EQU 4Ah
CTRL       EQU 4Eh
LAMP       EQU 50h

MAIN PROC FAR
    cli
    mov al, 56h             ; timer 1, low byte, mode 3, binary
    out CTRL, al
    mov al, 100             ; 100 Hz / 100 = 1 Hz
    out PIT1, al
    mov bl, 01h
show:
    mov al, bl
    out LAMP, al
wait_low:
    in al, INPUT_PORT
    test al, 1
    jnz wait_low
wait_high:
    in al, INPUT_PORT
    test al, 1
    jz wait_high
    rol bl, 1
    jmp show
MAIN ENDP
END MAIN
