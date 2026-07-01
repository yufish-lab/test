# Network Device Automation Scripts

通过 Telnet 批量配置华为网络设备的 Python 脚本集合。

## 文件说明

- `telnet-5700.py` - 华为 S5700 交换机 Telnet 登录脚本（交互模式）
- `batch_config.py` - 批量配置深圳总部园区及服务器区网络设备（运维用户、NTP、SNMPv3）

## 环境要求

- Python 3.6+
- 目标设备需预先开启 Telnet 服务

## 使用方式

```bash
python telnet-5700.py
python batch_config.py
```