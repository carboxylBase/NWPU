    .text
    # 这里只汇编 do_phase 的填空部分。原文件中的函数仍由原文件提供。
.L_KXJoJrOs:
    .org 0x2d, 0x90
    # 原函数已建立栈帧。预留 20 字节，再传 4 字节参数，使调用前栈对齐。
    subl $20, %esp
    # solve.py 按小端序把学号和结束符拆成三个 32 位立即数。
    movl $ID0, 0(%esp)
    movl $ID1, 4(%esp)
    movl $ID2, 8(%esp)
    leal 0(%esp), %eax
    pushl %eax
    call .L_KXJoJrOs
    addl $24, %esp
    # 后面保留原函数剩余的 nop、pop %ebp 和 ret。
