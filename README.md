# 磁盘清理大师

Windows 磁盘清理工具，Python + PyQt5 写的图形界面。

当前版本：v3.2

## 能做什么

- 扫描磁盘，列出可清理的缓存、日志、临时文件、安装包残留、系统升级残留
- 一键清理，按风险分成 T1 / T2 / T3，危险项默认不勾选
- 安装包残留：驱动解压目录、浏览器 / Visual Studio / Adobe 更新包、各软件更新器下载的安装包、下载目录里的安装包
- 查找重复文件、大文件（需要手动勾选后删除）
- 深度清理：Windows 更新缓存、组件存储、传递优化等
- 磁盘健康、碎片整理、分区管理
- 内存清理
- 中文 / English 界面

## 安全设计

- 不碰系统目录：`Windows`、`Program Files`、`Program Files (x86)`、`ProgramData\Microsoft`
- 不碰桌面、文档、图片、音乐、视频等个人资料目录
- Steam / CS 保护：`steamapps\common`、`steamapps\workshop`、Steam `userdata` 和 `config` 不会进入任何删除清单，也无法通过删除接口删除
- `Windows\Installer`、`DriverStore`、`WinSxS` 不会被直接删除
- Steam 只清客户端缓存：`appcache`、`logs`、`steamapps\downloading`、`steamapps\shadercache`
- 删除前会做路径安全检查，命中危险目录直接拒绝
- 下载目录里的安装包、各软件更新器里的安装包默认不勾选，避免误删便携软件

## 运行环境

- Windows 10 / 11
- Python 3.8 或更高
- PyQt5 5.15
- 需要管理员权限

## 从源码运行

```bat
pip install -r requirements.txt
cd src
python app.py
```

请用管理员身份打开终端再运行。

## 打包

```bat
pip install pyinstaller==5.13.2
cd src
pyinstaller "磁盘清理大师_v3.2正式.spec"
```

生成文件在 `src/dist/磁盘清理大师 v3.2.exe`。

## 项目结构

```
src/
  app.py                    界面与交互
  engine.py                 扫描、清理、安全检查
  i18n.py                   中英文切换
  tr_dict.py                英文词条
  report.py                 扫描报告
  make_icon.py              生成图标
  icon.ico / icon.png       程序图标
  fonts/                    界面字体
  version_info.txt          exe 版本信息
  磁盘清理大师_v3.2正式.spec  PyInstaller 打包配置
```

## 注意

- 清理操作不可撤销，重要文件请先备份
- 风险项默认不勾选，请看清说明再勾
- 本工具只做磁盘清理，不负责恢复已删除文件

## 开源协议

MIT License，见 [LICENSE](LICENSE)。
