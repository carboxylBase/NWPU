int bitOr(int x, int y) {
    return ~(~x & ~y);
}

int evenBits(void) {
    int m = 0x55 | (0x55 << 8);
    return m | (m << 16);
}

int isTmin(int x) {
    return !(x + x + !x);
}

int allEvenBits(int x) {
    int m = 0x55 | (0x55 << 8);
    m = m | (m << 16);
    return !((x & m) ^ m);
}

int anyEvenBit(int x) {
    int m = 0x55 | (0x55 << 8);
    m = m | (m << 16);
    return !!(x & m);
}

int leastBitPos(int x) {
    return x & (~x + 1);
}

unsigned float_neg(unsigned uf) {
    if ((uf & 0x7fffffff) > 0x7f800000) return uf;
    return uf ^ 0x80000000;
}

int isAsciiDigit(int x) {
    int lo = x + ~0x2f;
    int hi = ~x + 0x3a;
    return !((lo | hi) >> 31);
}

int isLess(int x, int y) {
    int s = (x ^ y) >> 31;
    int d = x + ~y + 1;
    return (((s & x) | (~s & d)) >> 31) & 1;
}

int multFiveEighths(int x) {
    int y = (x << 2) + x;
    return (y + ((y >> 31) & 7)) >> 3;
}

int replaceByte(int x, int n, int c) {
    int s = n << 3;
    return (x & ~(255 << s)) | (c << s);
}

int satMul2(int x) {
    int y = x << 1;
    int m = (x ^ y) >> 31;
    int t = (x >> 31) ^ ~(1 << 31);
    return y ^ (m & (y ^ t));
}

int rotateLeft(int x, int n) {
    int m = ~(~0 << n);
    int y = (x >> (31 ^ n)) >> 1;
    return (x << n) | (y & m);
}

int bitParity(int x) {
    x = x ^ (x >> 16);
    x = x ^ (x >> 8);
    x = x ^ (x >> 4);
    x = x ^ (x >> 2);
    x = x ^ (x >> 1);
    return x & 1;
}

unsigned float_half(unsigned uf) {
    unsigned s = uf & 0x80000000;
    unsigned e = uf & 0x7f800000;
    unsigned r = (uf & 3) == 3;
    if (e == 0x7f800000) return uf;
    if (e <= 0x00800000) return s | (((uf & 0x7fffffff) >> 1) + r);
    return uf - 0x00800000;
}

int ilog2(int x) {
    int r = !!(x >> 16) << 4;
    int n;
    x = x >> r;
    n = !!(x >> 8) << 3;
    r = r + n;
    x = x >> n;
    n = !!(x >> 4) << 2;
    r = r + n;
    x = x >> n;
    n = !!(x >> 2) << 1;
    r = r + n;
    x = x >> n;
    return r + (x >> 1);
}

int sm2tc(int x) {
    int m = x >> 31;
    int v = x & ~(1 << 31);
    return (v ^ m) + (m & 1);
}
