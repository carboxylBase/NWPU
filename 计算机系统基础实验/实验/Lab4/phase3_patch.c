/* 原来的 COMMON 对象有 256 字节，对齐要求为 32 字节。 */
unsigned char VXiswdisdD[256] __attribute__((aligned(32))) = {
    /* D0 至 D9 由 solve.py 按学号字符的 ASCII 码传入。 */
    [0x24] = D0, [0x82] = D1, [0x6f] = D2, [0x4b] = D3,
    [0x96] = D4, [0x20] = D5, [0x70] = D6, [0x5c] = D7,
    [0x85] = D8, [0x4e] = D9
};
