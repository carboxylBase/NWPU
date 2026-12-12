; 黄知远  2023301053  E8  2026-12-12
; E8: 8253 modes, Task078253Modes (100 Hz on CLK0 and CLK2).
.MODEL SMALL
.STACK 100h
.CODE
PIT0 EQU 48h
PIT1 EQU 4Ah
PIT2 EQU 4Ch
CTRL EQU 4Eh

MAIN PROC FAR
    cli
IFDEF HALF
    mov al, 16h             ; mode 3: D1 on/off for 1 s each
    out CTRL, al
    mov al, 200
ELSE
    mov al, 14h             ; template: mode 2, 1 Hz, active-low pulse
    out CTRL, al
    mov al, 100
ENDIF
    out PIT0, al

    mov al, 54h             ; mode 2, CLK1 = OUT0, D2 = NOT OUT1
    out CTRL, al
    mov al, 4
    out PIT1, al

    mov al, 0B2h            ; mode 1, GATE2 rising edge starts one shot
    out CTRL, al
    mov ax, 300             ; D3 = NOT OUT2, 300 / 100 Hz = 3 s
    out PIT2, al
    mov al, ah
    out PIT2, al
idle:
    hlt
    jmp idle
MAIN ENDP
END MAIN
