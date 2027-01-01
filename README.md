# 磁盘清理大师

Windows 磁盘清理工具，Python + PyQt5 图形界面，单文件免安装。

## 功能

- 扫描并清理缓存、日志、临时文件、安装包残留、系统升级残留
- 按风险分 T1 / T2 / T3，危险项默认不勾选
- 查找重复文件、大文件，手动确认后删除
- 深度清理、磁盘健康、碎片整理、内存管理（按区域清理、自动清理、全局快捷键）
- 中文 / English 界面

## 安全

- 不碰系统目录和个人资料目录
- `Windows\Installer`、`DriverStore`、`WinSxS` 不直接删除
- 删除前校验路径，命中危险目录直接拒绝

## 运行

Windows 10 / 11，Python 3.8+，PyQt5 5.15，管理员权限。

```bat
pip install -r requirements.txt
cd src
python app.py
```

## 打包

```bat
pip install pyinstaller==5.13.2
cd src
pyinstaller "磁盘清理大师_v3.4正式.spec"
```

## 赞助

如果这个项目对你有帮助，欢迎通过 [爱发电](https://ifdian.net/a/Magic_Chris) 支持作者：https://ifdian.net/a/Magic_Chris

## 协议

GNU GPL v3，见 [LICENSE](LICENSE)。历史版本见 Releases。
