# Lab2 二进制炸弹

本目录对应学号 `2023301053` 的原始炸弹。`solution.txt` 只有输入数据，共七行，包含六个必做阶段和隐藏关。

## 当前结果

六个必做阶段和隐藏关均已通过本地 GDB 验证，没有进入 `explode_bomb`；原始 `bomb` 的 SHA-256 保持不变。

正常提交在初始化阶段失败，程序返回 `Initialization error:Error: Unable to connect to server 10.12.13.30`，退出码为 8。**尚未确认线上提交或线上成绩。**

离线验证使用 `verify.gdb` 暂停 `init_driver` 和 `driver_post` 的联网操作，各关输入校验保持原样。验证日志中的 “Your instructor has been notified” 是原程序固定输出，这次离线运行没有回传成绩。

| 文件 | 用途 |
| --- | --- |
| `bomb_2023301053.tar` | 从老师三班总包中取出的本人原始实验包 |
| `solution.txt` | 六关与隐藏关的输入，每行对应一关 |
| `verify.gdb` | 断开成绩回传的本地验证脚本，发现爆炸分支立即停止 |
| `offline-validation.log` | 本地七关验证输出 |
| `online-submit.log` | 正常提交连接失败的输出 |
| `status.json` | 验证范围、原始二进制校验值和线上状态 |

## 使用方法

在 Linux 中解压原始包，将答案和验证脚本放入炸弹目录：

```bash
tar -xf bomb_2023301053.tar
cp solution.txt verify.gdb bomb2023301053/
cd bomb2023301053
```

本地离线验证：

```bash
gdb -q -nx -batch -x verify.gdb bomb
```

校园网或 VPN 能连接课程服务器后，正常提交：

```bash
read -rsp '课程提交密码: ' password
printf '\n'
./bomb -p "$password" -f solution.txt
unset password
```

三班成绩榜为 `http://10.12.13.30:15217/`。原始程序连接的提交端口为 `15218`，账号已编入本人炸弹，不需要另传学号。

## 各关关键条件

| 阶段 | 关键条件 |
| --- | --- |
| phase_1 | 与二进制内的完整字符串逐字匹配 |
| phase_2 | 从 1 开始连续翻倍的六个整数 |
| phase_3 | 按本人二进制的 switch 跳转表配对，选用索引 0 |
| phase_4 | 本人的递归函数满足 `F(5,b)=12b`，第二个参数取 2 |
| phase_5 | 六字符的低四位经查表后拼成 `bruins` |
| phase_6 | 先对输入做 `7-x`，再使选出的链表节点值按降序排列 |
| 隐藏关 | 在第二行六个数字后追加 `Aardvark`；第七行输入 50，使树搜索返回 1 |

本人的 phase_4 是带参数的递归求和，不是课件另一种炸弹版本中的二分搜索。答案应以本人实验包为准。
