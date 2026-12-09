# 实验四 ICMP 协议分析与多进程 FTP 客户端

两个程序均使用 Python 3.10+ 标准库。ICMP 原始套接字发送需要管理员权限。

## ICMP Echo

1. 在自己的实验接收机选中联网网卡抓包，Wireshark 可过滤 `icmp.type == 8 || icmp.type == 0`。
2. 在 Mac 发送电脑运行 `sudo python3 icmp_echo.py send 192.168.31.1`，把示例地址换为本次接收电脑的 IPv4 地址。程序发送一次 Echo Request，并等待对应的 Echo Reply。
3. 抓包工具导出为经典 pcap 后，运行 `python3 icmp_echo.py inspect echo.pcap`。程序解析以太网、环回与裸 IPv4 链路上的未分片 Echo 报文，并输出 IPv4 和 ICMP 首部字段。双端对照时，用标识符、序号、数据和校验值定位同一请求。

实际测试向本机所在局域网的网关发出一次 Echo 并收到应答。在 Mac 的 en0 抓到了请求和应答。网关侧的接收抓包需要另找一台可操作的实验电脑完成。

## 多进程 FTP

启动自有测试服务器后，运行 `python3 ftp_client.py 127.0.0.1 --port 21210`。程序默认使用匿名登录。需要测试用户时加 `--user 测试用户名`，程序会提示输入密码。

可在一个终端安装并启动仅绑定到本机的测试服务，再在另一个终端运行客户端。

```bash
python3 -m pip install pyftpdlib
mkdir -p ftp-demo
printf 'NWPU FTP lab\n' > ftp-demo/notes.txt
python3 -m pyftpdlib -i 127.0.0.1 -p 21210 -r 21211-21211 -d ftp-demo
```

运行前可在 Wireshark 选择 lo0，使用 `tcp.port == 21210 || tcp.port == 21211`。主进程管理控制连接，子进程接通 PASV 数据连接并计数目录列表原始字节。实验实测中，服务端数据段和客户端收取的目录列表均为 70 字节。
