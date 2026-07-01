#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
任务：使用 telnetlib 批量配置多台网络设备
设备列表：路由器 SZ1、SZ2；交换机 S1、S2、S4

配置内容：
  1. 配置运维用户 yunwei_001（安全级别1，密码 Huawei@123）
  2. 配置 NTP 客户端（服务器 61.1.1.2）
  3. 配置 SNMPv3（用户 user01，组 group01，SHA+AES128）

Telnet 登录信息（手动提前配好）：
  用户名: python
  密码:   Huawei12#$
"""
import telnetlib
import time
import sys
import re


# ============ 设备列表（请根据实际管理IP填写） ============
DEVICES = [
    # {'name': 'SZ1', 'ip': 'x.x.x.x'},
    # {'name': 'SZ2', 'ip': 'x.x.x.x'},
    # {'name': 'S1',  'ip': 'x.x.x.x'},
    # {'name': 'S2',  'ip': 'x.x.x.x'},
    # {'name': 'S4',  'ip': 'x.x.x.x'},
]

# Telnet 登录凭据
TELNET_USER = 'python'
TELNET_PASS = 'Huawei12#$'

# NTP 服务器
NTP_SERVER = '61.1.1.2'

# SNMPv3 参数
SNMPV3_USER = 'user01'
SNMPV3_GROUP = 'group01'
SNMPV3_AUTH_PASS = 'Huawei@123'
SNMPV3_PRIV_PASS = 'Huawei@123'

TIMEOUT = 10
CMD_WAIT = 0.8


# =========================================================
#  基础函数
# =========================================================
def to_bytes(s):
    return s.encode('ascii') if isinstance(s, str) else s


def login(tn, host):
    """Telnet 登录（用户名 + 密码）"""
    print(f"  [连接] {host} ...")

    time.sleep(1.5)
    banner = tn.read_very_eager()

    # 处理 Username:
    if b'Username:' in banner:
        pass
    else:
        tn.read_until(b'Username:', timeout=TIMEOUT)

    tn.write(to_bytes(TELNET_USER) + b"\n")
    time.sleep(0.5)

    # 处理 Password:
    tn.read_until(b'Password:', timeout=TIMEOUT)
    tn.write(to_bytes(TELNET_PASS) + b"\n")
    time.sleep(1.5)

    result = tn.read_very_eager().decode('ascii', errors='ignore')

    if 'Error' in result or 'invalid' in result.lower() or 'fail' in result.lower():
        print(f"  [失败] 登录错误:\n{result}")
        return False

    # 匹配提示符 <设备名> 或 [设备名]
    m = re.search(r'[<\[][\w-]+[>\]]', result)
    if m:
        print(f"  [成功] 登录，提示符: {m.group(0)}")
    else:
        print(f"  [成功] 登录")

    return True


def send_cmd(tn, cmd, wait=None):
    """发送一条命令并打印回显"""
    if wait is None:
        wait = CMD_WAIT
    tn.write(to_bytes(cmd) + b"\n")
    time.sleep(wait)
    output = tn.read_very_eager().decode('ascii', errors='ignore')
    # 去掉命令本身的回显（第一行）
    lines = output.splitlines()
    if lines and lines[0].strip() == cmd.strip():
        lines = lines[1:]
    cleaned = '\n'.join(lines).strip()
    if cleaned:
        print(f"    {cleaned}")
    return cleaned


def enter_system_view(tn):
    """进入系统视图"""
    send_cmd(tn, 'system-view')


def quit_view(tn):
    """退出到用户视图"""
    send_cmd(tn, 'return')
    send_cmd(tn, 'quit')


# =========================================================
#  配置任务
# =========================================================
def config_yunwei_user(tn):
    """任务2：配置运维用户 yunwei_001（安全级别1）"""
    print("\n  --- 配置运维用户 yunwei_001 ---")
    enter_system_view(tn)

    # AAA 视图下创建本地用户
    cmds = [
        'aaa',
        f'local-user yunwei_001 password cipher Huawei@123',
        f'local-user yunwei_001 privilege level 1',
        f'local-user yunwei_001 service-type telnet',
        'quit',
    ]
    for c in cmds:
        send_cmd(tn, c)

    # VTY 下允许新用户（可选，AAA 模式下一般不需要额外配）
    cmds2 = [
        'user-interface vty 0 4',
        'authentication-mode aaa',
        'quit',
    ]
    for c in cmds2:
        send_cmd(tn, c)

    send_cmd(tn, 'return')


def config_ntp(tn):
    """任务3：配置 NTP 客户端，服务器 61.1.1.2"""
    print("\n  --- 配置 NTP 客户端 ---")
    enter_system_view(tn)

    cmds = [
        'ntp-service enable',
        f'ntp-service unicast-server {NTP_SERVER}',
    ]
    for c in cmds:
        send_cmd(tn, c)

    send_cmd(tn, 'return')
    send_cmd(tn, 'display ntp-service status', wait=2)


def config_snmpv3(tn):
    """任务4：配置 SNMPv3"""
    print("\n  --- 配置 SNMPv3 ---")
    enter_system_view(tn)

    cmds = [
        'snmp-agent',
        f'snmp-agent group v3 {SNMPV3_GROUP} privacy',
        f'snmp-agent usm-user v3 {SNMPV3_USER} {SNMPV3_GROUP} authentication-mode sha {SNMPV3_AUTH_PASS}',
        f'snmp-agent usm-user v3 {SNMPV3_USER} {SNMPV3_GROUP} privacy-mode aes128 {SNMPV3_PRIV_PASS}',
    ]
    for c in cmds:
        send_cmd(tn, c)

    send_cmd(tn, 'return')
    send_cmd(tn, 'display snmp-agent usm-user', wait=1.5)


# =========================================================
#  主流程
# =========================================================
def configure_device(dev):
    """单台设备配置流程"""
    name = dev['name']
    ip = dev['ip']

    print(f"\n{'='*50}")
    print(f"  设备: {name} ({ip})")
    print(f"{'='*50}")

    try:
        tn = telnetlib.Telnet(ip, port=23, timeout=TIMEOUT)
    except Exception as e:
        print(f"  [错误] 连接失败: {e}")
        return False

    try:
        if not login(tn, ip):
            return False

        # 任务2：运维用户
        try:
            config_yunwei_user(tn)
        except Exception as e:
            print(f"    [异常] 配置运维用户失败: {e}")

        # 任务3：NTP
        try:
            config_ntp(tn)
        except Exception as e:
            print(f"    [异常] 配置 NTP 失败: {e}")

        # 任务4：SNMPv3
        try:
            config_snmpv3(tn)
        except Exception as e:
            print(f"    [异常] 配置 SNMPv3 失败: {e}")

        # 保存配置
        print("\n  --- 保存配置 ---")
        send_cmd(tn, 'return')
        tn.write(b"save\n")
        time.sleep(1)
        save_out = tn.read_very_eager().decode('ascii', errors='ignore')
        print(f"    {save_out.strip()}")
        if 'Y/N' in save_out or 'y/n' in save_out:
            tn.write(b"Y\n")
            time.sleep(2)
            save_out2 = tn.read_very_eager().decode('ascii', errors='ignore')
            print(f"    {save_out2.strip()}")

        # 退出
        quit_view(tn)
        print(f"\n  [完成] {name} 配置结束")
        return True

    except Exception as e:
        print(f"  [错误] {e}")
        return False
    finally:
        try:
            tn.close()
        except Exception:
            pass


def main():
    if not DEVICES:
        print("[错误] 请先在脚本顶部 DEVICES 列表中填写设备名称和管理IP")
        print("       示例：")
        print("         DEVICES = [")
        print("             {'name': 'SZ1', 'ip': '10.2.12.1'},")
        print("             {'name': 'SZ2', 'ip': '61.1.1.30'},")
        print("         ]")
        sys.exit(1)

    success = 0
    fail = 0

    for dev in DEVICES:
        ok = configure_device(dev)
        if ok:
            success += 1
        else:
            fail += 1

    print(f"\n{'='*50}")
    print(f"  全部完成：成功 {success} 台，失败 {fail} 台")
    print(f"{'='*50}")


if __name__ == '__main__':
    main()
