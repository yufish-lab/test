#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
通过 telnetlib 登录 S5700 交换机 - 交互式版本
登录后可手动输入命令，输入 exit 退出
拓扑：S5700(GE0/0/1) -- Cloud1 -- 主机虚拟网卡(192.168.20.1)
交换机管理 IP: 192.168.20.2
"""
import telnetlib
import time
import sys
import re


HOST = '192.168.20.2'
PASSWORD = 'huawei'
TIMEOUT = 10


def login(tn):
    """登录交换机"""
    print(f"[INFO] 正在连接 {HOST} ...")

    time.sleep(1.5)
    banner = tn.read_very_eager()

    if b'Password:' not in banner:
        tn.read_until(b'Password:', timeout=TIMEOUT)

    tn.write(PASSWORD.encode('ascii') + b"\n")
    time.sleep(1.5)

    result = tn.read_very_eager().decode('ascii', errors='ignore')

    if 'Error' in result or 'invalid' in result.lower():
        print(f"[ERROR] 登录失败:\n{result}")
        return False

    # 提取提示符
    m = re.search(r'<[\w-]+>', result)
    if m:
        print(f"[INFO] 登录成功！提示符: {m.group(0)}")
    else:
        print("[INFO] 登录成功！")

    return True


def interactive(tn):
    """交互式命令输入"""
    print("\n===== 交互式模式 =====")
    print("输入命令执行，输入 quit 或 exit 退出\n")

    while True:
        try:
            cmd = input(">>> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n[INFO] 退出")
            break

        if not cmd:
            continue

        if cmd.lower() in ('quit', 'exit', 'q'):
            tn.write(b"quit\n")
            time.sleep(0.5)
            print("[INFO] 连接已关闭")
            break

        tn.write(cmd.encode('ascii') + b"\n")
        time.sleep(1)

        output = tn.read_very_eager().decode('ascii', errors='ignore')
        print(output)


def main():
    try:
        tn = telnetlib.Telnet(HOST, port=23, timeout=TIMEOUT)
    except Exception as e:
        print(f"[ERROR] 连接失败: {e}")
        sys.exit(1)

    try:
        if login(tn):
            interactive(tn)
    finally:
        try:
            tn.close()
        except Exception:
            pass


if __name__ == '__main__':
    main()
