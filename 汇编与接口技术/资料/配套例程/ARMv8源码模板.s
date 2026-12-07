#本例给出一个arm汇编语言源程序框架
#适用于AArch64汇编器的
#入口函数为main函数, 与C语言习惯相符
#在使用链接器ld进行链接时，注意指定入口（默认是_start标号）：
#   as -o programobj.o programsrc.s
#   ld -e main -o programexe programobj.o
#       或：ld --entry=main -o programexe programobj.o
#main函数声明为全局类型，可由系统平台其他进程调用
#函数内部按照C函数调用规范进行了寄存器保护，默认保护x29(FP), x30(LP)
#如果有使用x19~x28寄存器，也有义务进行保护，注意此时栈区空间>16字节
    .section .rodata
    //在这里放入只读数据
    //如没有只读数据，可以删除本段

	.data
    //在这里插入数据段内容

	.text
	.global main
    .type main, %function       //声明入口指令标号main为全局函数
main:	
    stp x29, x30, [sp, -16]!    //FP, LP寄存器保护
    //在这里插入程序指令
	mov x0, 0                   //设置返回值
	ldp x29, x30, [sp], 16      //FP，LP寄存器还原
	ret                         //函数返回，等效于bl x30
