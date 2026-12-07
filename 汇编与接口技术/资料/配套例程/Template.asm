;========================================================
;This is a template to wirte x86 assembly program
;It includes code to do:
;	1) section deffination
;	2) DS and ES initialization
;	3) main procedure deffination
;	4) system service invoking to quit to DOS safely.
;========================================================
.MODEL SMALL
.STACK 32
.DATA   
	tempvar DB 0
.CODE
MAIN PROC FAR
	;The following three lines will initialize the DS and ES registers
	;	then, enable interrupt handling service
	MOV	AX, @DATA
	MOV	DS, AX  
	MOV ES, AX
	CLI			
	;now, put your application code here
	
	;The following code will quit to DOS safely
	MOV AX, 4C00H
	INT 21H
MAIN ENDP         
END MAIN