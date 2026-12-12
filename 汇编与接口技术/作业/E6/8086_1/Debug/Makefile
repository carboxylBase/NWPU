all: Debug.exe

Debug.exe: main.obj
	link16.exe /CODEVIEW main.obj,Debug.exe,nul.map,,,

main.obj: ../main.asm
	ml.exe /c /Zd /Zi ../main.asm
