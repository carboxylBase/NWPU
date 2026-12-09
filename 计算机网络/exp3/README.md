# 实验三 网络协议分析与广播报文发送

本目录包含 UDP 广播程序、实测记录和 Word 报告。广播程序使用 Python 3.10+ 标准库。

## 网页协议分析

在 Wireshark 或 tcpdump 中选中实际承载 DNS 与 HTTPS 的接口。若使用隧道，DNS 与 HTTPS 可能走虚拟接口，ARP 与局域网广播仍通过物理网卡。先启动抓包，再请求网页。可用 `dig www.baidu.com A` 和 `curl --http1.1 -H 'Connection: close' https://www.baidu.com/` 分别触发 DNS 和 HTTPS。以自己的 TCP 四元组定位握手和关闭，用 `dns`、`tls`、`arp` 等 Wireshark 过滤器查看报文。

## 广播报文

1. 在同一局域网的接收电脑运行 `python3 udp_broadcast.py receive`。接收端监听 UDP 37023。
2. 在发送电脑运行 `python3 udp_broadcast.py send --address 192.168.31.255`，把地址换为实际网段的广播地址。可用 `--bind` 指定发送接口的 IPv4 地址。
3. 接收机用 Wireshark 过滤 `udp.dstport == 37023`，对照源和目的 IP、源和目的 MAC、IP 协议号及 UDP 载荷。

实测在 Mac 的 en0 上看到广播帧，也在本机的独立接收进程收到了 30 字节载荷。接收电脑的抓包仍需补测。公开实测记录中隐去了设备 MAC 地址的尾部。
