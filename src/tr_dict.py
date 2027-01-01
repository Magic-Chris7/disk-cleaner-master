# -*- coding: utf-8 -*-
"""中英词典：键是源码里的中文原文，值是英文。

含 %s / %d 的条目按模板匹配，占位符个数与顺序要和英文一致。
"""

TR = {
    # ---------------- 标题栏 / 导航 ----------------
    "磁盘清理大师": "Disk Cleanup Master",
    "概览": "Overview",
    "可清理项": "Cleanup",
    "重复文件": "Duplicates",
    "大文件": "Large files",
    "碎片整理": "Defrag",
    "分区管理": "Partitions",
    "磁盘健康": "Health",
    "深度清理": "Deep clean",
    "智能分析": "Insights",
    "收起": "Collapse",
    "展开": "Expand",
    "关闭": "Close",
    "最小化到任务栏": "Minimize",
    "按住这里可以拖动窗口": "Drag here to move the window",
    "切换界面语言：中文 / English": "Switch language: 中文 / English",
    "作者：%s": "by %s",
    "作者：%s · v%s": "by %s · v%s",
    "作者：%s　版本：v%s": "by %s   v%s",

    # ---------------- 顶栏 / 通用按钮 ----------------
    "开始扫描": "Scan",
    "重新扫描": "Rescan",
    "扫描中…": "Scanning…",
    "一键清理": "Clean now",
    "清理中…": "Cleaning…",
    "清理内存": "Free memory",
    "释放中…": "Releasing…",
    "导出报告": "Export report",
    "取消": "Cancel",
    "确定": "OK",
    "知道了": "Got it",
    "刷新": "Refresh",
    "打开": "Open",
    "全选": "Select all",
    "全不选": "Clear all",
    "删除": "Delete",
    "删除选中": "Delete selected",
    "删除勾选": "Delete checked",
    "删除选中副本": "Delete selected copies",
    "查看明细": "Details",
    "开始": "Start",
    "确认执行": "Run",
    "立即释放": "Free now",

    # ---------------- 扫描范围 ----------------
    "扫描范围  %s  ▾": "Scope  %s  ▾",
    "扫描范围  全部盘  ▾": "Scope  All drives  ▾",
    "扫描范围：%s · 点「开始扫描」": "Scope: %s · hit Scan",
    "本地磁盘 (%s:)": "Local disk (%s:)",
    "本地磁盘": "Local disk",
    "全选（扫描全部固定盘）": "All (every fixed drive)",
    "至少要保留一个磁盘": "Keep at least one drive",
    "没有可用磁盘": "No usable drive",
    "全部固定盘（%s）": "All fixed drives (%s)",
    "选择要扫描的磁盘（U 盘不会被扫描）": "Pick drives to scan (USB drives are skipped)",
    "U 盘 / 移动硬盘 / 光驱不会被扫描": "USB / external / optical drives are skipped",
    "当前选中的盘符（始终只会是内置固定盘）。": "Currently selected drives (built-in fixed disks only).",
    "%d 个盘": "%d drives",
    "C 盘": "C:",
    " 盘": "",
    "%s 盘": "%s:",
    "%s 盘（系统盘）": "%s: (system)",
    "（系统盘）": "(system)",
    "磁盘 %d": "Disk %d",

    # ---------------- 四张指标卡 ----------------
    "可安全释放": "Safe to free",
    "已扫描文件": "Files scanned",
    "磁盘健康度": "Disk health",
    "未扫描": "Not scanned",
    "未检测": "Not checked",
    "满分 100": "max 100",
    "缓存与临时文件": "Cache & temp files",
    "所选磁盘": "Selected drives",
    "到「重复文件」页单独查找": "Search from the Duplicates tab",
    "最紧的盘剩 %.0f%%": "tightest drive %.0f%% free",
    "%d 项缓存，T3 另 %s": "%d cache items · T3 another %s",
    "%d 组 / %s 个副本": "%d groups / %s copies",
    "%s 可用 / 共 %s": "%s free / %s total",
    "可释放 %s": "Free %s",
    "可安全释放 %s": "Safe to free %s",

    # ---------------- 概览 ----------------
    "清理等级构成": "Cleanup by tier",
    "T1 系统缓存": "T1 System cache",
    "临时文件 / 日志 / 转储，删了自动重建": "Temp / logs / dumps — rebuilt automatically",
    "T2 应用缓存": "T2 App cache",
    "浏览器 / 软件 / 开发工具缓存": "Browser / app / dev-tool cache",
    "T3 系统级": "T3 System",
    "旧系统 / 索引 / 事件日志，默认不动": "Old OS / index / event logs — untouched by default",
    "占空间最多的项": "Biggest space users",
    "扫描后按占用列出前 10 项": "Top 10 by size after scanning",
    "扫描后给出结论": "Conclusion appears after scanning",
    "尚未扫描": "Not scanned yet",
    "还没扫描。\n选好磁盘后点「开始扫描」。": "Not scanned yet.\nPick your drives, then hit Scan.",
    "没有发现可清理的缓存": "No cleanable cache found",
    "物理内存": "Physical memory",
    "物理内存：%s 可用 / 共 %s": "RAM: %s free / %s total",
    "无法读取物理内存信息。": "Unable to read memory info.",
    "内存": "RAM",
    "共 %d 项": "%d items",
    "可清理 %s，磁盘状态良好。": "%s cleanable — disk looks healthy.",
    "清理缓存可释放 <b style='color:%s'>%s</b>；如再处理重复文件，合计可回收约 <b style='color:%s'>%s</b>。":
        "Cleaning cache frees <b style='color:%s'>%s</b>; with duplicates, about <b style='color:%s'>%s</b> in total.",
    "可释放 <b style='color:%s'>%s</b>。": "Free <b style='color:%s'>%s</b>.",
    "%s 个文件 / %s · %.1f 秒": "%s files / %s · %.1f s",

    # ---------------- 可清理项 ----------------
    "等待扫描": "Waiting for scan",
    "自动发现项": "Auto-found",
    "已勾选 %d 项 · %s · 点「一键清理」只删这些":
        "%d checked · %s · Clean now deletes only these",
    "共 %d 项可清理 · 勾选后按「一键清理」":
        "%d items found · check some, then Clean now",
    "已勾选 %d 个 · %s（共 %d 个）": "%d checked · %s (of %d)",
    "名称": "Name",
    "大小": "Size",
    "等级": "Tier",
    "说明": "Notes",
    "路径": "Path",
    "修改时间": "Modified",
    "明细 · %s": "Details · %s",
    "拆成单个文件，逐个勾选（双击行也可以）":
        "Split into single files and tick them one by one (or double-click a row)",
    "不支持逐项删除": "Cannot split",
    "「%s」由系统接口处理（回收站/服务/预取等），无法拆成单个文件。<br><br>"
    "在列表里勾选它，再点「一键清理」。":
        "“%s” is handled by a system API (recycle bin / service / prefetch), "
        "so it cannot be split into files.<br><br>Check it in the list, then hit Clean now.",
    "请先在列表里点中一行，再点「查看明细」。": "Select a row first, then hit Details.",
    "程序出于安全不会删除它": "the app refuses to delete it",
    "清理文件 %s 个%s": "cleaned %s files%s",
    "，%s 个被占用已跳过": ", %s in use skipped",
    "，%s 个正在使用被跳过": ", %s in use skipped",
    "，%s 个位于系统目录已拒绝": ", %s in system folders refused",
    "已清理 %s · %s": "Cleaned %s · %s",

    # ---------------- 重复文件 ----------------
    "重复文件单独扫描，和磁盘扫描互不影响":
        "Duplicates are scanned separately and never touch the disk scan",
    "开始查找": "Find",
    "重新查找": "Find again",
    "查找中…": "Searching…",
    "文件 / 分组": "File / group",
    "位置": "Location",
    "可回收": "Reclaimable",
    "还没查找：选好盘，点「开始查找」（和磁盘扫描互不影响）":
        "Not searched yet: pick drives, then hit Find (independent of the disk scan)",
    "没有发现重复文件（≥ 1 MB 且内容完全一致才算）":
        "No duplicates found (≥ 1 MB and byte-identical)",
    "%d 组 · %s 个副本 · 可回收 %s（每组至少留一份）":
        "%d groups · %s copies · %s reclaimable (one copy per group is kept)",
    "%d 组 · %s 个副本 · 可回收 %s · 其中 %d 组分布在多个位置（删前请确认）":
        "%d groups · %s copies · %s reclaimable · %d groups span several locations (check before deleting)",
    "%d 个相同文件": "%d identical files",
    "   ⚠ 分布在 %d 个不同位置": "   ⚠ spread over %d locations",
    "%d 处": "%d places",
    "%d 个目录": "%d folders",
    "同一目录": "Same folder",
    "← 保留": "← keep",
    "   ← 保留": "   ← keep",
    "可回收 %s": "%s reclaimable",
    "位置：%s": "Location: %s",
    "这些副本来自不同目录（例如不同整合包各自的 mods）。\n内容一样，但各自可能都在被使用，删之前先确认。":
        "These copies live in different folders (e.g. each modpack has its own mods).\n"
        "They are identical, but each may be in use — check before deleting.",
    "扫描范围已改为 %s，点「开始查找」": "Scope changed to %s — hit Find",
    "正在遍历 %s…": "Walking %s…",
    "%d 组 · %s 个副本 · 可回收 %s": "%d groups · %s copies · %s reclaimable",
    "正在删除 %d 个文件…": "Deleting %d files…",

    # ---------------- 大文件 ----------------
    "勾选后点「删除选中」": "Check files, then Delete selected",
    "≥ %s · 共 %d 个 · 勾选后点「删除选中」":
        "≥ %s · %d files · check some, then Delete selected",
    "共 %s 个文件 · 已勾选 %d 个 / %s%s": "%s files · %d checked / %s%s",
    "删除这些文件": "Delete these files",

    # ---------------- 碎片整理 ----------------
    "机械盘整理碎片，固态盘只发 TRIM；整理期间别断电":
        "HDDs get defragmented, SSDs only get TRIM — never cut power mid-way",
    "分析碎片": "Analyze",
    "开始优化": "Optimize",
    "盘": "Drive",
    "介质": "Media",
    "文件系统": "Filesystem",
    "总容量": "Capacity",
    "可用": "Free",
    "碎片率": "Fragmented",
    "建议": "Suggestion",
    "发 TRIM（/L）": "TRIM (/L)",
    "碎片整理（/O）": "Defrag (/O)",
    "开始分析 %s…": "Analyzing %s…",
    "分析 %s 盘…": "Analyzing drive %s…",
    "分析完成": "Analysis done",
    "分析结束": "Analysis finished",
    "确认优化": "Confirm optimize",
    "将对 <b>%s 盘</b>执行%s。<br><br><span style='color:#8A97A8'>%s</span>":
        "Run %s on <b>drive %s</b>.<br><br><span style='color:#8A97A8'>%s</span>",
    "固态盘不做碎片整理，只告诉主控哪些块可以回收。":
        "SSDs are never defragmented — TRIM just tells the controller which blocks are free.",
    "将对 <b>%s 盘</b>执行 TRIM 优化。": "TRIM optimization on <b>drive %s</b>.",
    "将对 <b>%s 盘</b>执行碎片整理。": "Defragmenting <b>drive %s</b>.",
    "机械盘会移动文件位置，过程可能持续几分钟，期间别断电。":
        "A hard disk will physically move files; this can take minutes — don't cut power.",
    "完成（退出码 %s）": "Done (exit code %s)",
    "结束（退出码 %s）": "Finished (exit code %s)",
    "先在列表里点一行（或按住 Ctrl 多选）。": "Click a row first (Ctrl-click to multi-select).",
    "已取消": "Cancelled",
    "> defrag %s: /%s": "> defrag %s: /%s",

    # ---------------- 分区管理 ----------------
    "只读展示分区结构；能改的只有盘符和卷标":
        "Read-only view of the partition layout; only drive letters and labels can change",
    "改卷标": "Rename",
    "改盘符": "Letter",
    "修改卷标": "Change label",
    "修改盘符": "Change drive letter",
    "磁盘": "Disk",
    "分区": "Partition",
    "盘符": "Letter",
    "卷标": "Label",
    "容量": "Size",
    "已用": "Used",
    "类型": "Type",
    "正在读取分区表…": "Reading partition table…",
    "%d 块硬盘 · %d 个分区 · %d 个有盘符 · %d 个隐藏分区":
        "%d disks · %d partitions · %d with letters · %d hidden",
    "先在列表里点一个分区（要有盘符）。": "Select a partition with a drive letter first.",
    "这个分区没有盘符，改不了卷标。": "This partition has no drive letter — nothing to rename.",
    "这个分区没有盘符。": "This partition has no drive letter.",
    "不支持": "Not supported",
    "给 %s 盘（%s）取个新名字：": "New label for drive %s (%s):",
    "%s 盘改成哪个字母？（可用：%s）": "Which letter for drive %s? (free: %s)",
    "%s 盘已经有别的分区在用了。": "Drive letter %s is already taken.",
    "系统拒绝了这次修改，可能需要管理员权限。":
        "Windows refused the change — administrator rights may be required.",
    "系统拒绝了这次修改（系统盘和正在使用的分区不能改）。":
        "Windows refused (the system or in-use partition cannot be changed).",
    "修改失败": "Change failed",
    "没有可用盘符": "No free letter",
    "26 个盘符已经用完了。": "All 26 drive letters are taken.",
    "盘符被占用": "Letter in use",
    "读取失败": "Failed to read",

    # ---------------- 磁盘健康 ----------------
    "读硬盘自带的 SMART：温度 / 通电时间 / 磨损 / 错误计数":
        "Reads SMART data: temperature / power-on hours / wear / error counts",
    "正在读取 SMART…": "Reading SMART…",
    "%d 块硬盘 · 综合健康 %d 分": "%d disks · overall health %d",
    "没读到硬盘信息（部分虚拟机或老系统不支持）":
        "No disk information (unsupported on some VMs or old systems)",
    "没有数据": "No data",
    "未知硬盘": "Unknown disk",
    "温度": "Temp",
    "通电时间": "Power-on",
    "磨损": "Wear",
    "读取错误": "Read errors",
    "写入错误": "Write errors",
    "通电次数": "Power cycles",
    "健康": "Healthy",
    "注意": "Warning",
    "危险": "Danger",
    "严重": "Critical",
    "良好": "Good",
    "提示": "Info",
    "%s %d 分": "%s %d",
    "温度 %d°C 偏高，注意散热": "%d°C is high — check cooling",
    "温度 %d°C 略高": "%d°C is a bit warm",
    "寿命已用掉 %d%%，建议尽快备份": "%d%% of its life is used — back up soon",
    "出现过 %s 次读写错误": "%s read/write errors recorded",
    "系统报告这块盘状态异常": "Windows reports this disk as unhealthy",
    "%d 小时": "%d h",
    "%.1f 千小时": "%.1fk h",

    # ---------------- 深度清理 ----------------
    "比一键清理更狠，删掉的不能撤销；默认一项都不勾":
        "Stronger than Clean now — deletions cannot be undone; nothing is pre-checked",
    "分析组件存储": "Analyze component store",
    "执行深度清理": "Run deep clean",
    "项目": "Item",
    "体积": "Size",
    "说明与风险": "Notes & risk",
    "需分析": "Analyze first",
    "已勾选 %d 项，点「执行深度清理」": "%d checked — hit Run deep clean",
    "先勾选要执行的项。": "Check the items you want first.",
    "确认深度清理": "Confirm deep clean",
    "将执行以下操作，<b>大部分无法撤销</b>：%s<br><br>"
    "<span style='color:#E0605E'>确认后开始，过程中不要关机。</span>":
        "These actions will run and <b>most cannot be undone</b>:%s<br><br>"
        "<span style='color:#E0605E'>Don't power off while it runs.</span>",
    "开始深度清理…": "Starting deep clean…",
    "深度清理结束，释放 %s": "Deep clean finished — %s freed",
    "可回收约 %s": "About %s reclaimable",
    "组件存储（WinSxS）": "Component store (WinSxS)",
    "Dism 清理被新版本取代的旧组件，通常能腾出 1–5 GB；清理后无法卸载已装的更新":
        "Dism removes components superseded by newer ones (usually 1–5 GB); "
        "installed updates can no longer be uninstalled",
    "旧系统 Windows.old": "Previous Windows (Windows.old)",
    "升级前的完整系统备份，删除后无法回退到上一个 Windows 版本":
        "Full backup of the previous OS — deleting it removes the rollback option",
    "Windows 更新缓存": "Windows Update cache",
    "已下载的更新包，清掉后需要时会重新下载（SoftwareDistribution\\Download）":
        "Downloaded update packages; Windows re-downloads them when needed",
    "休眠文件 hiberfil.sys": "Hibernation file (hiberfil.sys)",
    "关掉休眠与快速启动，立刻释放约内存 40% 的空间；随时可以再打开":
        "Disables hibernation and fast startup, freeing ~40% of RAM size; can be re-enabled",

    # ---------------- 智能分析 ----------------
    "基于扫描结果自动生成的建议，按重要性排序":
        "Suggestions generated from the scan, most important first",
    "没有发现需要处理的问题。": "Nothing needs attention.",

    # ---------------- 对话框 / 状态 ----------------
    "正在扫描 %s…": "Scanning %s…",
    "正在按清理后的状态重新扫描 %s…": "Rescanning %s after cleanup…",
    "扫描完成 · %.1f 秒 · %s 个文件 · %s": "Scan finished · %.1f s · %s files · %s",
    "扫描失败": "Scan failed",
    "扫描出错": "Scan error",
    "正在停止…": "Stopping…",
    "就绪": "Ready",
    "已扫描": "Scanned",
    "无磁盘": "No disk",
    "全部盘": "All drives",
    "未找到磁盘": "No disks found",
    "没有检测到可扫描的内置固定磁盘。": "No built-in fixed disk was detected.",
    "没有检测到可扫描的内置磁盘": "No scannable built-in disk found",
    "没有选中": "Nothing selected",
    "没有选中项": "Nothing selected",
    "先选一项": "Select an item first",
    "还没有扫描": "Not scanned yet",
    "请先点「开始扫描」。": "Hit Scan first.",
    "请先完成一次扫描。": "Finish a scan first.",
    "先扫描": "Scan first",
    "扫描范围已改为 %s，点「开始扫描」重新统计":
        "Scope changed to %s — hit Scan to recount",
    "已导出": "Exported",
    "报告已保存到：\n%s": "Report saved to:\n%s",
    "导出失败": "Export failed",
    "内存已清理": "Memory freed",
    "内存清理失败": "Freeing memory failed",
    "系统工作集已交还": "System working sets released",
    "系统待机缓存已清空": "Standby list cleared",
    "系统待机缓存未清空（需管理员）": "Standby list not cleared (needs admin)",
    "文件缓存已刷新": "File cache flushed",
    "系统文件缓存已裁剪": "System file cache trimmed",
    "卷缓存已刷新": "Volume caches flushed",
    "注册表缓存已刷新": "Registry cache flushed",
    "内存列表已合并": "Memory lists combined",
    "修改页缓存已刷回磁盘": "Modified pages flushed",
    "读取失败": "Read failed",
    "已完成": "Done",
    "完成": "Done",
    "清理完成": "Cleanup finished",
    "清理失败": "Cleanup failed",
    "确认清理": "Confirm cleanup",
    "确认删除": "Confirm delete",
    "确认删除大文件": "Delete large files",
    "删除完成": "Deleted",
    "删除中…": "Deleting…",
    "开始清理": "Start cleaning",
    "出错：%s": "Error: %s",
    "仅支持 Windows": "Windows only",

    # ---------------- 重复文件删除确认 ----------------
    "将删除 <b>%d 个</b>重复副本，释放约 <b>%s</b>。<br><br>":
        "About to delete <b>%d</b> duplicate copies, freeing <b>%s</b>.<br><br>",
    "每组至少保留一份，被删除的只是内容完全相同的副本。<br>":
        "One copy per group is always kept; only byte-identical copies are removed.<br>",
    "删除重复文件": "Delete duplicates",
    "已删除 %s 个文件，释放 %s。": "Deleted %s files, freed %s.",
    "所有的副本都保留了一份，其余可以放心删除。": "One copy of each file is kept.",

    # ---------------- 分组名 / 单位 ----------------
    "浏览器": "Browsers",
    "应用数据": "App data",
    "安装包残留": "Installer leftovers",
    "游戏与显卡": "Games & GPUs",
    "开发工具": "Dev tools",
    "影音与图片": "Media files",
    "临时文件": "Temp files",
    "回收站": "Recycle bin",
    "其他": "Other",
    "%d 项": "%d items",
    "T3 %d 项 %s": "T3 %d items %s",
    "已编译脚本缓存": "Compiled script cache",
    "显卡着色缓存": "GPU shader cache",
    "PWA 离线缓存": "PWA offline cache",
    "着色器编译结果": "Compiled shaders",
    "游戏着色器缓存": "Game shader cache",

    # ---------------- 智能分析文案 ----------------
    "%s 盘剩余空间严重不足（%.0f%% 已用）": "Drive %s is critically full (%.0f%% used)",
    "仅剩 %s 可用，系统更新和临时文件可能失败。建议先清理再使用。":
        "Only %s free — updates and temp files may fail. Clean up first.",
    "清理 T1 + T2，并考虑转移大文件": "Clean T1 + T2, and move large files elsewhere",
    "%s 盘空间偏紧（%.0f%% 已用）": "Drive %s is getting tight (%.0f%% used)",
    "剩余 %s。低于 15%% 时 Windows 会明显变慢。":
        "%s left. Below 15%% Windows slows down noticeably.",
    "建议清理缓存": "Cleaning the cache is recommended",
    "%s 盘使用率 %.0f%%": "Drive %s is %.0f%% used",
    "剩余 %s，属于正常范围。": "%s left — within the normal range.",
    "缓存与临时文件累积 %s": "Cache and temp files add up to %s",
    "占全部磁盘的 %.1f%%，说明很久没清理过了。":
        "%.1f%% of all disks — it has been a long time since the last cleanup.",
    "建议执行一次完整清理": "Run a full cleanup",
    "共 %d 项缓存，占磁盘 %.1f%%。清理后系统和软件会自动重建。":
        "%d cache items, %.1f%% of the disk. Windows and apps rebuild them automatically.",
    "推荐清理": "Recommended",
    "重复文件 %d 组，浪费 %s": "%d duplicate groups, wasting %s",
    "共 %s 个文件内容完全一致。每组保留一份即可，其余删除不影响任何程序。":
        "%s files are byte-identical. Keep one per group — deleting the rest breaks nothing.",
    "在「重复文件」页挑出要保留的副本": "Pick the copy to keep on the Duplicates tab",
    "%s 异常偏大（%s）": "%s is unusually large (%s)",
    "单一缓存达到这个体积，通常意味着某个软件在持续写入不清理。":
        "A single cache this big usually means some app keeps writing to it.",
    "确认该软件是否仍在正常使用": "Check whether that app is still in use",
    "临时文件达 %s": "Temp files reach %s",
    "正常使用下临时目录不应长期超过 5 GB，可能有软件在崩溃后遗留文件。":
        "The temp folder should not stay above 5 GB — some app probably left files behind.",
    "清理后观察是否快速反弹": "Watch whether it grows back quickly",
    "开发工具缓存 %s": "Dev-tool cache %s",
    "清理后下次构建需要重新下载依赖，网络差的环境建议保留。":
        "The next build re-downloads dependencies — keep it on slow networks.",
    "不着急的话可以先留着": "Safe to keep for now",
    "最大的单个文件 %s": "Largest single file %s",
    "确认用途后可手动处理": "Handle manually once you know what it is",
    "另有 %s 个零散临时文件，共 %s": "Plus %s scattered temp files, %s",
    ".tmp / .bak / .dmp / .log 等。其中临时类已列进「可清理项」，.bak / .old 可能是备份，不自动删除。":
        ".tmp / .bak / .dmp / .log and so on. Temp files are already on the Cleanup tab; "
        ".bak / .old may be backups and are never removed automatically.",
    "休眠文件占用 %s": "Hibernation file takes %s",
    "hiberfil.sys 约等于物理内存的四成。关掉休眠能立刻腾出这块，代价是没有「休眠」和「快速启动」。":
        "hiberfil.sys is about 40% of RAM. Disabling hibernation frees it, "
        "but you lose hibernate and fast startup.",
    "在「可清理项」勾选它即可关闭（恢复：powercfg /h on）":
        "Check it on the Cleanup tab to disable (restore with powercfg /h on)",
    "发现 %s（%s）": "Found %s (%s)",
    "设置 → 系统 → 存储 → 临时文件中可清理": "Settings → System → Storage → Temporary files",
    "磁盘状态良好": "Disk looks healthy",
    "磁盘健康度 %d 分": "Disk health %d",
    "空间充足，缓存量正常。": "Plenty of space, cache level is normal.",
    "存在一些可优化项，清理后会更顺畅。": "A few things can be optimized — cleaning will help.",
    "空间偏紧或缓存较多，建议清理。": "Space is tight or cache is heavy — cleaning recommended.",
    "磁盘空间告急，请尽快清理。": "Disk space is critical — clean up now.",

    # ---------------- 引擎：清理项名称 ----------------
    "用户临时文件": "User temp files",
    "用户临时文件(镜像)": "User temp (mirror)",
    "系统临时文件": "System temp files",
    "系统临时文件(备用)": "System temp (alt)",
    "LocalService 临时": "LocalService temp",
    "NetworkService 临时": "NetworkService temp",
    "更新数据库日志": "Update DB logs",
    "传递优化缓存": "Delivery Optimization cache",
    "缩略图缓存": "Thumbnail cache",
    "图标缓存": "Icon cache",
    "网页缓存": "Web cache",
    "临时 Internet 文件": "Temporary Internet files",
    "应用崩溃转储": "App crash dumps",
    "用户错误报告": "User error reports",
    "系统错误报告": "System error reports",
    "错误报告日志": "Error report logs",
    "组件安装日志": "Component install logs",
    "DISM 日志": "DISM logs",
    "Windows 日志目录": "Windows log folder",
    "安装日志(Panther)": "Setup logs (Panther)",
    "更新协调器日志": "Update orchestrator logs",
    "小型内存转储": "Small memory dumps",
    "内存转储文件": "Memory dump files",
    "内核实时报告": "Kernel live reports",
    "传递优化目录": "Delivery Optimization folder",
    "安装器补丁缓存": "Installer patch cache",
    "回收站 %s:": "Recycle bin %s:",
    "%s 代码缓存": "%s code cache",
    "%s GPU 缓存": "%s GPU cache",
    "%s 着色器缓存": "%s shader cache",
    "%s GPU 着色缓存": "%s GPU shader cache",
    "%s Dawn 缓存": "%s Dawn cache",
    "%s Service Worker": "%s Service Worker",
    "Firefox 缓存": "Firefox cache",
    "Firefox 启动缓存": "Firefox startup cache",
    "Firefox 着色器缓存": "Firefox shader cache",
    "Epic 日志": "Epic logs",
    "Epic Web 缓存": "Epic web cache",
    "JetBrains 缓存": "JetBrains cache",
    "Unity 缓存": "Unity cache",
    "Unity 缓存(LocalLow)": "Unity cache (LocalLow)",
    "Adobe 媒体缓存": "Adobe media cache",
    "npm 缓存": "npm cache",
    "npm 缓存(_cacache)": "npm cache (_cacache)",
    "Yarn 缓存": "Yarn cache",
    "pnpm 缓存": "pnpm cache",
    "pip 缓存": "pip cache",
    "NuGet 缓存": "NuGet cache",
    "Gradle 缓存": "Gradle cache",
    "Maven 仓库": "Maven repository",
    "Cargo 缓存": "Cargo cache",
    "Go 构建缓存": "Go build cache",
    "NVIDIA 着色器缓存": "NVIDIA shader cache",
    "NVIDIA GL 缓存": "NVIDIA GL cache",
    "NVIDIA 计算缓存": "NVIDIA compute cache",
    "AMD 着色器缓存": "AMD shader cache",
    "AMD 着色器缓存(GLCache)": "AMD shader cache (GLCache)",
    "Intel 着色器缓存": "Intel shader cache",
    "豆包 缓存": "Doubao cache",
    "豆包 代码缓存": "Doubao code cache",
    "豆包 GPU 缓存": "Doubao GPU cache",
    "豆包 Gecko 缓存": "Doubao Gecko cache",
    "豆包 更新安装包": "Doubao update installers",
    "夸克 缓存": "Quark cache",
    "夸克 代码缓存": "Quark code cache",
    "夸克 GPU 缓存": "Quark GPU cache",
    "夸克 着色器缓存": "Quark shader cache",
    "夸克 扩展组件缓存": "Quark extension component cache",
    "夸克 资源缓存": "Quark resource cache",
    "夸克 智能体缓存": "Quark agent cache",
    "夸克 编译缓存": "Quark compile cache",
    "BambuStudio WebView2 缓存": "BambuStudio WebView2 cache",
    "WebView2 缓存": "WebView2 cache",
    "NVIDIA Overlay CEF 缓存": "NVIDIA Overlay CEF cache",
    "NVIDIA App CEF 缓存": "NVIDIA App CEF cache",
    "NVIDIA 驱动安装包缓存": "NVIDIA driver installer cache",
    "NVIDIA 驱动安装器缓存": "NVIDIA driver setup cache",
    "应用更新安装包残留": "App updater installer leftovers",
    "Discord 代码缓存": "Discord code cache",
    "%s 扩展组件缓存": "%s extension component cache",
    "Office 文档缓存": "Office document cache",
    "OneDrive 日志": "OneDrive logs",
    "字体缓存": "Font cache",
    "系统缓存(用户)": "System cache (user)",
    "字体缓存(服务)": "Font cache (service)",
    "系统缓存目录": "System cache folder",
    "HTTP 错误日志": "HTTP error logs",
    "防火墙日志": "Firewall logs",
    "LocalService 字体缓存": "LocalService font cache",
    "NVIDIA 驱动下载残留": "NVIDIA driver downloads",
    "预取文件": "Prefetch files",
    "Defender 扫描历史": "Defender scan history",
    "DirectX 着色器缓存": "DirectX shader cache",
    "UWP 应用缓存": "UWP app cache",
    "NVIDIA 安装日志": "NVIDIA install logs",
    "WPS 备份残留": "WPS backup leftovers",
    "WPS 日志": "WPS logs",
    "安装包缓存(Package Cache)": "Installer cache (Package Cache)",
    "旧版 Windows": "Previous Windows",
    "升级暂存(~BT)": "Upgrade staging (~BT)",
    "升级暂存(~WS)": "Upgrade staging (~WS)",
    "升级下载": "Upgrade downloads",
    "搜索索引": "Search index",
    "事件日志": "Event logs",
    "升级恢复暂存": "Upgrade recovery staging",
    "休眠文件 hiberfil.sys": "Hibernation file",
    "整盘散落 · %d 个文件": "Scattered files · %d",
    "额外缓存 · %s": "Extra cache · %s",
    "散落的临时文件": "Scattered temp files",
    "散落的日志文件": "Scattered log files",

    # ---------------- 引擎：清理项说明 ----------------
    "软件安装、解压、渲染时释放的临时文件": "Temp files left by installers, unzip and rendering",
    "同一个目录的另一种路径写法": "Another path to the same folder",
    "系统级临时目录": "System-wide temp folder",
    "部分安装程序使用": "Used by some installers",
    "已下载的更新包，清理后系统会重新下载": "Downloaded update packages; Windows re-downloads them",
    "更新任务的调度日志": "Update task scheduler logs",
    "更新分发的 P2P 数据（与上面的缓存是两处）": "P2P data for update delivery",
    "资源管理器缩略图数据库": "Explorer thumbnail database",
    "系统图标 / 缩略图缓存": "System icon / thumbnail cache",
    "IE / 系统组件网页缓存": "IE / system component web cache",
    "系统级 Web 缓存": "System-wide web cache",
    "程序崩溃时生成的 .dmp 文件": ".dmp files written when programs crash",
    "蓝屏完整转储，通常等于内存大小": "Full crash dump — usually as large as RAM",
    "蓝屏时生成的小型转储": "Small dumps written on a blue screen",
    "驱动异常报告，经常几个 GB": "Driver error reports — often several GB",
    "系统安装 / 升级过程日志，经常几百 MB": "Setup / upgrade logs — often hundreds of MB",
    "组件安装日志，常达数百 MB": "Component install logs — often hundreds of MB",
    "更新组件的日志": "Update component logs",
    "更新数据库日志": "Update database logs",
    "Windows 更新任务的调度日志": "Windows Update scheduler logs",
    "驱动安装调试日志": "Driver install debug logs",
    "升级过程中的恢复暂存目录": "Recovery staging from the upgrade",
    "安装包缓存，删除后修复安装会变慢": "Installer cache; repair installs get slower",
    "清空后无法还原，请确认没有要找回的文件": "Cannot be undone — make sure nothing is needed",
    "整盘的 .log，删除后程序照常运行": "Whole-disk .log files; programs keep working",
    "各软件残留的 .tmp / .part / .dmp，整盘搜出来的":
        ".tmp / .part / .dmp left by apps, found across the disk",
    ".bak / .old 可能是备份，不自动删除。": ".bak / .old may be backups — never removed automatically.",
    "聊天与会议软件缓存（不含聊天记录）": "Chat / meeting app cache (not your messages)",
    "开发工具缓存 %s": "Dev tool cache %s",
    "安装包与驱动残留 %s": "Installer and driver leftovers %s",
    "共 %d 项：驱动解压目录、更新安装包与安装包缓存。"
    "标记为修复用的安装包默认不勾选，删了会导致修复安装重新下载。":
        "%d items: driver extraction folders, update installers and installer caches. "
        "Repair caches stay unchecked by default — deleting them makes repair re-download.",
    "在「可清理项 → 安装包残留」按需勾选":
        "Check what you need under Cleanup → Installer leftovers",
    "游戏与视频的着色器缓存": "Game / video shader cache",
    "字体服务缓存": "Font service cache",
    "服务账户的字体渲染缓存": "Font cache of the service account",
    "字体渲染缓存": "Font rendering cache",
    "系统错误报告与归档": "System error reports and archives",
    "错误报告与归档": "Error reports and archives",
    "Windows 更新缓存": "Windows Update cache",
    "升级安装残留": "Upgrade leftovers",
    "升级临时下载": "Upgrade downloads",
    "安装补丁包 (.msp)": "Installer patches (.msp)",
    "安装包缓存": "Installer cache",
    "驱动安装包的下载缓存，装完就没用了": "Driver package downloads — useless after install",
    "补丁安装包，删除后修复安装需重新下载": "Patches; repairs will re-download them",
    "旧补丁缓存，删除后修复安装会变慢": "Old patch cache; repairs get slower",
    "下载目录里的安装包副本": "Installer copies in Downloads",
    "软件安装包与解压残留": "Installer and unzip leftovers",
    "NVIDIA 驱动解压残留": "NVIDIA driver extraction leftovers",
    "AMD 驱动解压残留": "AMD driver extraction leftovers",
    "Intel 驱动解压残留": "Intel driver extraction leftovers",
    "HP 预置安装包": "HP preinstalled installers",
    "Edge 更新安装包缓存": "Edge update installer cache",
    "Chrome 更新安装包缓存": "Chrome update installer cache",
    "Adobe 更新安装包缓存": "Adobe update installer cache",
    "ClickOnce 安装包缓存": "ClickOnce installer cache",
    "Visual Studio 安装包缓存": "Visual Studio installer cache",
    "Visual Studio 安装包缓存(用户)": "Visual Studio installer cache (user)",
    "下载目录中的安装包": "Installers in Downloads",
    "下载目录 · %d 个文件": "Downloads · %d files",
    "应用更新缓存 · %d 个文件": "App updater cache · %d files",
    "内置浏览引擎的网页缓存": "Web cache of the built-in browser engine",
    "下载好的更新安装包，删后需要时重新下载":
        "Downloaded update installers; re-downloaded when needed",
    "浏览器扩展安装包缓存，清掉后按需重新下载":
        "Browser extension package cache; re-downloaded when needed",
    "在线资源缓存": "Online resource cache",
    "智能体运行缓存": "Agent runtime cache",
    "脚本编译缓存": "Script compile cache",
    "内嵌网页运行缓存": "Embedded webview cache",
    "各类应用内嵌网页运行缓存": "Embedded webview cache used by apps",
    "覆盖层网页缓存": "Overlay web cache",
    "应用内网页缓存": "In-app web cache",
    "NVIDIA App 下载的驱动安装包（OTA），装完后可安全删除":
        "Driver installers (OTA) downloaded by NVIDIA App; safe to delete after install",
    "旧版驱动安装包解压出的组件，装完后可安全删除":
        "Components extracted by the NVIDIA driver setup; safe to delete after install",
    "各软件更新器下载的安装包（installer.exe / pending），删后需要时会重新下载":
        "Installers downloaded by app updaters (installer.exe / pending); re-downloaded when needed",
    "显卡驱动安装包解压出的文件，驱动装好后可安全删除":
        "Files extracted by the NVIDIA driver installer; safe to delete after install",
    "AMD 显卡/芯片组驱动安装包的解压残留，可安全删除":
        "Leftovers extracted by AMD driver packages; safe to delete",
    "Intel 驱动安装包的解压残留，可安全删除":
        "Leftovers extracted by Intel driver packages; safe to delete",
    "惠普预装的驱动与软件安装包，删除后重装需从官网下载":
        "HP preinstalled driver and software installers; re-download from HP to reinstall",
    "浏览器更新组件下载的安装包，清掉后可重新下载":
        "Installers downloaded by the browser updater; re-downloaded when needed",
    "Adobe Reader / Acrobat 更新包下载缓存，装完后可删":
        "Downloaded Adobe Reader / Acrobat update packages; safe after install",
    "部分软件的在线安装包副本，可安全删除":
        "Cached copies of online installers; safe to delete",
    "VS 安装 / 更新包缓存，删除后修复或修改安装需重新下载":
        "VS install/update package cache; repairing or modifying VS re-downloads them",
    "用户级 VS 安装包缓存，删除后修复安装需重新下载":
        "User-level VS installer cache; repair re-downloads it",
    "Downloads 里下载过的 .exe / .msi / .iso 等安装包副本；默认不勾选，请逐个确认":
        "Installer copies (.exe / .msi / .iso, etc.) in Downloads; unchecked by default — review each one",
    "浏览器缓存与离线数据": "Browser cache and offline data",
    "浏览器与网页应用的缓存": "Browser and web-app cache",
    "内核实时报告": "Kernel live reports",
    "关闭休眠后释放；会失去休眠与快速启动": "Frees space; loses hibernation and fast startup",
    "休眠文件约等于物理内存的四成": "Hibernation file is about 40% of RAM",
    "系统事件日志，删除后排查问题无记录": "System event logs — no history for troubleshooting",
    "搜索索引，删除后搜索会变慢": "Search index — search gets slower",
    "杀毒扫描记录，不影响防护": "Antivirus scan history — protection unaffected",
    "商店与客户端缓存": "Store and client cache",
    "商店应用本地缓存，个别应用会重置偏好": "Local Store cache; some apps reset preferences",

    # ---------------- 补充：扫描 / 列表 / 状态 ----------------
    "文件": "files",
    "文件数": "Files",
    "正在读取文件列表…": "Reading file list…",
    "只删勾选项，占用的自动跳过": "Only checked items are deleted; in-use files are skipped",
    "没有可删除的文件（可能已清空或需要管理员权限）":
        "Nothing to delete (already empty, or admin rights required)",
    "（仅列出前 %d 个）": "(first %d shown)",
    "缓存文件": "Cache files",
    "扫描哪些磁盘（共 %d 个内置固定盘，默认只扫系统盘）":
        "Drives to scan (%d internal drives; system drive only by default)",
    "点这里选择要扫描的磁盘（当前：%s）\n只列出本机内置固定盘，U 盘 / 移动硬盘 / 光驱不会被扫描":
        "Click to pick drives to scan (now: %s)\nOnly internal drives are listed; USB / external / optical drives are skipped",
    "分区 %d": "Partition %d",
    "%s · 剩 %s (%d%%)": "%s · %s free (%d%%)",
    "收成屏幕右下角的小窗 / 再展开成完整界面":
        "Collapse to a corner window / expand back to full view",
    "交还各进程的工作集并清空系统待机缓存，不关闭任何程序":
        "Return each process's working set and purge the standby cache; no app is closed",
    "交还进程工作集并裁剪系统缓存，不关闭任何程序":
        "Return process working sets and trim system caches; no app is closed",
    "可释放": "Reclaimable",
    "健康度": "Health",
    "完整状态见展开后的界面": "Expand the window for full status",
    "扫描完成": "Scan finished",
    "选择要查找重复文件的磁盘\n只列本机内置固定盘":
        "Drives to search for duplicates\nInternal drives only",
    "SSD 自动 TRIM": "SSD auto-TRIM",
    "未分析": "Not analyzed",
    "建议优化": "Optimize",
    "可以优化": "Could optimize",
    "状态良好": "Healthy",
    "整理碎片（/O）": "Defragment (/O)",
    "状态": "Status",
    "共 %d 块机械盘 · %d 块固态盘 · 先点「分析碎片」查看碎片率":
        "%d HDDs · %d SSDs · click \"Analyze\" to see fragmentation",
    "%d 块盘建议优化（碎片率 ≥ 5%%）· %d 块固态盘无需手动整理":
        "%d drives could use optimizing (fragmentation ≥ 5%%) · %d SSDs need no manual work",
    "机械盘整理碎片可加快读取；固态盘只需发 TRIM 信号":
        "Defragmenting HDDs speeds up reads; SSDs only need a TRIM signal",
    "机械盘整理碎片可加快读取；固态盘只需发 TRIM 信号，Windows 一般会自动处理":
        "Defragmenting HDDs speeds up reads; SSDs only need a TRIM signal, which Windows handles automatically",
    "先在列表里勾选要优化的盘。": "Check the drives you want to optimize first.",
    "%s 盘完成（退出码 %s）": "Drive %s finished (exit code %s)",
    "%s 盘结束（退出码 %s）": "Drive %s ended (exit code %s)",
    "推荐": "Recommended",
    "谨慎": "Careful",
    "不推荐": "Not recommended",
    "提权失败": "Elevation failed",
    "请右键程序 → 以管理员身份运行。": "Right-click the app → Run as administrator.",
    "当前是普通权限，系统缓存扫不到": "Running without admin — system caches are not scanned",
    "Windows 更新缓存、系统临时目录、部分日志需要管理员权限，现在显示为 0。":
        "Windows Update cache, system temp and some logs need admin rights; they show as 0 now.",
    "点右上角「普通权限」提权后重新扫描":
        "Click \"Standard user\" at top-right to elevate, then rescan",
    "系统缓存": "System cache",
    "查找失败，可以重试": "Search failed — you can retry",
    "查找出错": "Search error",
    "%s\n最后修改：%s": "%s\nLast modified: %s",
    "位于系统目录（Windows / Program Files / ProgramData）或是系统关键文件，程序出于安全不会删除它":
        "Inside a system folder (Windows / Program Files / ProgramData) or a critical system file; not deleted for safety",
    "\n\n⚠ 系统目录 / 关键文件，不会被删除":
        "\n\n⚠ System folder / critical file — will not be deleted",
    "· … 以及另外 %d 个<br>": "· … and %d more<br>",
    "· … 以及另外 %d 项<br>": "· … and %d more<br>",
    "已释放 %s · 删除 %s 个文件": "Freed %s · deleted %s files",
    "请先在「可清理项」里勾选要清理的内容。": "Check the items to clean in \"Cleanup\" first.",
    "清理完成 · 释放 %s · %s 个文件": "Cleanup done · freed %s · %s files",
    "内存清理过程出错，系统未受影响。": "Memory cleanup failed; the system is unaffected.",
    "内存清理完成 · 释放 %s · 占用 %d%% → %d%%":
        "Memory freed · released %s · usage %d%% → %d%%",
    "已释放 %d 个进程的内存": "Released memory of %d processes",
    "还没查找": "Not searched yet",
    "先在本页选好盘，点「开始查找」找出重复文件。":
        "Pick drives on this page, then click \"Search\" to find duplicates.",
    "每组的第一份被标记为「保留」，其余可勾选删除。":
        "The first copy in each group is marked \"keep\"; the rest can be checked for deletion.",
    "磁盘清理报告": "Disk cleanup report",
    "%d 个相同文件": "%d identical files",
    "   ⚠ 分布在 %d 个不同位置": "   ⚠ spread across %d locations",
    "%s   ← 保留": "%s   ← KEEP",
    "%s %d 分": "%s %d",
    "%d 组 · %s 个副本 · 可回收 %s · 其中 %d 组分布在多个位置（删前请确认）":
        "%d groups · %s copies · %s reclaimable · %d groups span multiple locations (verify before deleting)",

    # ---------------- 补充：确认框 / 完成提示（长文案） ----------------
    "将删除 <b>%d</b> 个文件，共 <b>%s</b>。<br><br>只删勾选的，占用的自动跳过。"
    "<br><span style='color:%s'>这些都是缓存/临时文件，程序需要时会自动重建。</span>":
        "Will delete <b>%d</b> files, <b>%s</b> in total.<br><br>"
        "Only checked files are deleted; in-use ones are skipped."
        "<br><span style='color:%s'>These are caches / temp files and will be rebuilt when needed.</span>",
    "将删除你勾选的 <b>%d</b> 个文件，共 <b>%s</b>：<br><br>%s"
    "<br><span style='color:%s'>只删这些勾选项；占用中的文件自动跳过。"
    "系统目录（Windows / Program Files）里的文件会被护栏拒绝。</span>":
        "Will delete the <b>%d</b> checked files, <b>%s</b> in total:<br><br>%s"
        "<br><span style='color:%s'>Only these checked items are deleted; in-use files are skipped. "
        "Files inside system folders (Windows / Program Files) are refused by the guard.</span>",
    "将清理你勾选的 <b>%d 项</b>，预计释放 <b>%s</b>：<br><br>":
        "Will clean the <b>%d</b> checked items, freeing about <b>%s</b>:<br><br>",
    "<br><span style='color:%s'>只清理上面这些勾选项，重复文件和大文件不会被动到。</span>"
    "<br>占用的自动跳过，不影响流程。":
        "<br><span style='color:%s'>Only the items above are cleaned; duplicates and large files are untouched.</span>"
        "<br>In-use files are skipped automatically.",
    "<b style='color:%s;font-size:16px'>已释放 %s</b><br><br>清理文件 %s 个%s":
        "<b style='color:%s;font-size:16px'>Freed %s</b><br><br>Cleaned %s files%s",
    "将逐进程交还工作集，并做系统级工作集回收、裁剪文件缓存、"
    "刷新卷缓存与修改页、清空待机列表、刷新注册表缓存并合并内存列表，"
    "把能还的缓存一次还干净。<br><br>"
    "当前占用 <b>%d%%</b>，可用 <b>%s</b> / 共 %s。<br><br>"
    "<span style='color:%s'>不会关闭任何程序、不会丢失数据；"
    "代价是清理后首次打开某些程序会稍慢一点，系统会自己重新缓存。</span>":
        "Returns each process's working set and performs system-wide working-set purge, "
        "trims the file cache, flushes volume caches and modified pages, clears the standby list, "
        "flushes the registry cache and combines memory lists.<br><br>"
        "Current usage <b>%d%%</b>, <b>%s</b> free of %s."
        "<br><br><span style='color:%s'>No app is closed and no data is lost; "
        "the first launch of some apps may be slightly slower while Windows re-caches.</span>",
    "<b style='color:%s;font-size:16px'>释放 %s</b><br><br>内存占用 %d%% → <b>%d%%</b>，"
    "可用 %s<br><br><span style='color:%s'>%s</span>":
        "<b style='color:%s;font-size:16px'>Released %s</b><br><br>Memory usage %d%% → <b>%d%%</b>, "
        "%s free<br><br><span style='color:%s'>%s</span>",
    "将删除 <b>%d 个</b>重复副本，释放约 <b>%s</b>。<br><br>"
    "每组至少保留一份，被删除的只是内容完全相同的副本。"
    "<br><span style='color:%s'>程序目录内的文件已默认不勾选，如需删除请逐项确认。</span>":
        "Will delete <b>%d</b> duplicate copies, freeing about <b>%s</b>.<br><br>"
        "At least one copy per group is kept; only identical copies are deleted."
        "<br><span style='color:%s'>Files inside program folders are unchecked by default; "
        "confirm each one you want removed.</span>",
    "已释放 <b style='color:%s'>%s</b>，删除 %s 个文件%s。<br><br>"
    "剩下的文件继续显示在列表里，可以再勾选删除。":
        "Freed <b style='color:%s'>%s</b>, deleted %s files%s.<br><br>"
        "Remaining files stay in the list and can be checked again.",
    "将依次优化 <b>%s</b> 共 %d 块盘。<br><br><span style='color:#8A97A8'>"
    "机械盘会移动文件位置，过程可能持续几分钟；固态盘只发 TRIM 信号。期间别断电。</span>":
        "Will optimize <b>%s</b> (%d drives) in turn.<br><br><span style='color:#8A97A8'>"
        "On HDDs files get relocated and it may take minutes; SSDs only receive a TRIM signal. "
        "Do not cut power during the process.</span>",
    "<b style='color:%s;font-size:15px'>已释放 %s</b><br><br>删除 %s 个文件%s%s。":
        "<b style='color:%s;font-size:15px'>Freed %s</b><br><br>Deleted %s files%s%s.",
    "<br><span style='color:%s'>注意：包含 T3 系统级项目，删除后可能失去旧系统回退或搜索加速能力。</span>":
        "<br><span style='color:%s'>Note: T3 system-level items included; "
        "removing them may lose rollback to the old OS or search acceleration.</span>",
    "<br><br><span style='color:%s'>当前非管理员权限，系统目录会被跳过。</span>":
        "<br><br><span style='color:%s'>Not running as admin — system folders will be skipped.</span>",
    "<br><br><span style='color:%s'>当前非管理员权限，系统待机缓存部分会被跳过（仍可释放各进程的内存）。</span>":
        "<br><br><span style='color:%s'>Not running as admin — the standby-cache step is skipped "
        "(per-process memory is still released).</span>",
    "<br><br><span style='color:%s'>其中 <b>%d 组</b>分布在多个不同位置（例如不同整合包各自的 mods），"
    "内容一样但可能各有各的用处，删错会让某个整合包缺模组。</span>":
        "<br><br><span style='color:%s'><b>%d groups</b> span multiple locations "
        "(e.g. mods of different modpacks). They are identical but may each be in use; "
        "deleting the wrong one can leave a modpack missing mods.</span>",

    # ---------------- 补充：通用组合模板 ----------------
    "%s 缓存": "%s cache",
    "%s 日志": "%s logs",
    # 值相同也要登记：模板命中后 %s 里的中文应用名会被单独再翻一次
    # （微信 GPUCache → WeChat GPUCache）
    "%s GPUCache": "%s GPUCache",
    "%s Service Worker": "%s Service Worker",

    # ---------------- 补充：应用名（用于「应用名 + 缓存/日志」组合） ----------------
    "微信": "WeChat",
    "钉钉": "DingTalk",
    "企业微信": "WeCom",
    "飞书": "Feishu",
    "飞书(国际)": "Lark",

    # ---------------- 补充：可清理项说明（engine 侧） ----------------
    "服务账户的临时目录（Win7 上也可能有）": "Temp folder of the service account (may exist on Win7 too)",
    "网络服务账户的临时目录": "Temp folder of the NetworkService account",
    "更新组件日志": "Update component logs",
    "更新分发用的 P2P 缓存": "P2P cache for update delivery",
    "图标数据库，清理后会自动重建": "Icon database; rebuilt automatically after cleaning",
    "错误报告队列": "Error report queue",
    "系统级错误报告": "System-level error reports",
    "镜像维护日志": "Image servicing logs",
    "各类系统组件的运行日志": "Runtime logs of various system components",
    "新版图形后端缓存": "New graphics backend cache",
    "启动脚本缓存": "Startup script cache",
    "图形着色缓存": "Graphics shader cache",
    "启动器日志": "Launcher logs",
    "启动器内嵌网页缓存": "Launcher embedded web cache",
    "运行日志": "Runtime logs",
    "界面渲染缓存": "UI rendering cache",
    "编辑器缓存与日志": "Editor cache and logs",
    "IDE 索引缓存": "IDE index cache",
    "资源导入缓存": "Asset import cache",
    "Premiere / AE 媒体缓存": "Premiere / AE media cache",
    "npm 包缓存，删后需重新下载": "npm package cache; re-downloaded after cleaning",
    "npm 内容寻址缓存": "npm content-addressable cache",
    "Yarn 包缓存": "Yarn package cache",
    "pnpm 全局存储": "pnpm global store",
    "Python 包缓存": "Python package cache",
    "NuGet 包缓存": "NuGet package cache",
    "Maven/Gradle 依赖缓存": "Maven / Gradle dependency cache",
    "Maven 本地仓库": "Maven local repository",
    "Rust 包缓存": "Rust package cache",
    "Go 编译缓存": "Go build cache",
    "CUDA 计算缓存": "CUDA compute cache",
    "集成显卡着色缓存": "Integrated GPU shader cache",
    "同步日志": "Sync logs",
    "当前账户的图标 / 通知缓存": "Icon / notification cache of the current account",
    "IIS / HTTP 组件的错误日志": "Error logs of IIS / HTTP components",
    "防火墙拦截记录": "Firewall block records",
    "会略微增加软件首次启动时间": "Slightly increases first-launch time",
    "WPS 自动备份的旧副本": "Old auto-backup copies by WPS",
    "WPS 运行日志": "WPS runtime logs",
    "VS / 运行库的安装缓存，删除后修复安装需重新下载":
        "Installer cache for VS / runtimes; repairs will re-download",
    "Steam 应用缓存": "Steam app cache",
    "Steam 清单缓存": "Steam manifest cache",
    "已下载的清单文件": "Downloaded manifest files",
    "Steam 下载临时": "Steam download temp",
    "未完成的下载内容": "Incomplete download data",
    "客户端临时目录": "Client temp folder",
    "客户端日志": "Client logs",
    "升级前的旧系统，删除后无法回退上一版本":
        "Previous OS from an upgrade; cannot roll back after deletion",
    "删除后搜索会变慢": "Search gets slower after cleaning",
    "数据盘上的临时/缓存目录": "Temp / cache folders on data drives",

    # ---------------- 补充：深度清理项 ----------------
    "已下载的更新包，清掉后需要时会自动重新下载（SoftwareDistribution\\Download）":
        "Downloaded update packages; re-downloaded when needed (SoftwareDistribution\\Download)",
    "Explorer 生成的图片/视频缩略图，清掉后打开文件夹会重新生成":
        "Image / video thumbnails generated by Explorer; regenerated when folders are opened",
    "Windows 错误报告": "Windows error reports",
    "程序崩溃时系统收集的错误日志和转储摘要，对日常使用无影响":
        "Error logs and dump summaries collected on crashes; no impact on daily use",
    "崩溃转储文件": "Crash dump files",
    "蓝屏/程序崩溃时写下的 Minidump 和 MEMORY.DMP，仅供事后排查":
        "Minidumps and MEMORY.DMP written on BSOD / crashes; only for postmortem analysis",
    "P2P 分发的更新缓存，清掉不影响已装更新":
        "P2P update delivery cache; installed updates are unaffected",
    "预读取缓存 Prefetch": "Prefetch cache",
    "程序启动加速缓存，清掉后前几次打开程序会变慢，系统会重新学习":
        "App launch acceleration cache; first launches get slower while Windows relearns",
    "已安装软件的补丁/卸载包，清掉后修复和卸载可能失败":
        "Patch / uninstall packages of installed software; repairs and uninstalls may fail",

    # ---------------- 补充：扫描 / 清理过程状态行 ----------------
    "没有同尺寸文件": "No files of the same size",
    "比对内容 %d/%d": "Comparing content %d/%d",
    "开始精确校验…": "Verifying exactly…",
    "精确校验 %d/%d": "Exact verification %d/%d",
    "去重完成": "Dedup done",
    "遍历 %s 盘…": "Scanning drive %s…",
    "遍历 %s 盘 · 已发现 %s 个文件": "Scanning drive %s · %s files found",
    "%s 盘遍历完成 · %s 个文件": "Drive %s done · %s files",
    "按大小分组，比对内容…": "Grouping by size, comparing content…",
    "重复文件查找完成": "Duplicate search finished",
    "识别到 %d 个固定盘：%s": "Found %d internal drives: %s",
    "清理目标模板 %d 项": "%d cleanup targets",
    "检查：%s": "Checking: %s",
    "检查完成": "Check finished",
    "开始查找重复文件（>= %s）": "Searching duplicates (>= %s)",
    "重复文件：%d 组，可回收 %s": "Duplicates: %d groups, %s reclaimable",
    "候选超过上限，已跳过 %s 个文件": "Candidate limit reached, skipped %s files",
    "分析中": "Analyzing",
    "遍历 %s": "Scanning %s",
    "扫描 %s: — %s 个文件": "Scanning %s: — %s files",
    "(无扩展名)": "(no extension)",
    "扫描 %s 完成 · %s 个文件": "Scan of %s done · %s files",
    "%s: 完成 — %s 文件 / %s": "%s: done — %s files / %s",
    "统计缓存 %s": "Measuring cache %s",
    "按目录名自动识别：%s": "Detected by folder name: %s",
    "缓存统计完成": "Cache measurement done",
    "整盘散落": "Scattered",
    "%s —— 单一缓存达到这个体积，通常意味着某个软件在持续写入不清理。":
        "%s — a single cache this large usually means an app keeps writing without cleanup.",
    "临时": "temp",
    "清理：%s": "Cleaning: %s",
    "删除%s %d/%d": "Deleting %s %d/%d",
    "释放进程内存：%s": "Releasing memory of: %s",
    "交还系统级工作集…": "Returning system working sets…",
    "裁剪系统文件缓存…": "Trimming system file cache…",
    "刷新卷缓存…": "Flushing volume caches…",
    "刷新修改页缓存…": "Flushing modified pages…",
    "清空系统待机缓存…": "Purging standby cache…",
    "刷新注册表缓存…": "Flushing registry cache…",
    "合并内存列表…": "Combining memory lists…",
    "刷新系统文件缓存…": "Refreshing file cache…",
    "Dism 启动失败：%s": "Dism failed to start: %s",
    "回收": "Reclaimable",
    "chkdsk 启动失败：%s": "chkdsk failed to start: %s",
    "启动失败：%s": "Failed to start: %s",
    "错误": "Error",
    "Dism 失败：%s": "Dism failed: %s",
    "没有 Windows.old，跳过": "No Windows.old — skipped",
    "> 接管权限并删除 %s": "> Taking ownership and deleting %s",
    "Windows.old 已删除": "Windows.old deleted",
    "部分文件被占用，未能完全删除": "Some files are in use; not fully deleted",
    "> 停止 wuauserv / bits 并清空更新缓存": "> Stopping wuauserv / bits and clearing update cache",
    "更新缓存已清空": "Update cache cleared",
    "休眠已关闭，hiberfil.sys 已释放": "Hibernation off; hiberfil.sys released",
    "关闭失败（可能已被关闭）": "Turn-off failed (possibly already off)",
    "> 清理缩略图缓存": "> Cleaning thumbnail cache",
    "已删除 %d 个缩略图缓存文件": "Deleted %d thumbnail cache files",
    "> 清理 Windows 错误报告": "> Cleaning Windows error reports",
    "错误报告已清空": "Error reports cleared",
    "> 清理崩溃转储": "> Cleaning crash dumps",
    "已删除 %d 个转储文件": "Deleted %d dump files",
    "> 清理传递优化缓存": "> Cleaning Delivery Optimization cache",
    "传递优化缓存已清空": "Delivery Optimization cache cleared",
    "> 清理预读取缓存": "> Cleaning Prefetch cache",
    "预读取缓存已清空（前几次启动程序会变慢）":
        "Prefetch cache cleared (first launches will be slower)",
    "Windows Installer 缓存不建议清理，跳过（如确认要清请手动操作）":
        "Windows Installer cache is not recommended for cleaning — skipped (clean manually if sure)",
    "%s:   %s%s   总 %s / 空闲 %s": "%s:   %s%s   total %s / free %s",
    # ---- 内存清理选择 / 内存管理 ----
    "内存管理": "Memory management",
    "打开作者的 GitHub 主页": "Open the author's GitHub profile",
    "当前占用 <b>%d%%</b> · 可用 <b>%s</b> / 共 %s":
        "Current usage <b>%d%%</b> · <b>%s</b> free of %s",
    "要清理的内存区域：": "Memory regions to clean:",
    "工作集": "Working set",
    "系统文件缓存": "System file cache",
    "已修改页面列表": "Modified page list",
    "备用列表": "Standby list",
    "备用列表（无优先级）": "Standby list (low priority)",
    "卷缓存（已修改文件缓存）": "Volume cache (modified file cache)",
    "注册表缓存（Win8.1+）": "Registry cache (Win8.1+)",
    "合并内存列表（Win10+）": "Combine memory lists (Win10+)",
    "默认全部勾选；取消勾选可跳过对应阶段。不会关闭任何程序、不会丢失数据。":
        "All regions are selected by default; uncheck to skip a stage. No app is closed and no data is lost.",
    "立即清理": "Clean now",
    "自动清理": "Auto cleanup",
    "内存占用超过以下值时清理：": "Clean when memory usage exceeds:",
    "每隔指定时间清理：": "Clean every:",
    "分钟": "min",
    "满足条件时在后台自动清理，不弹窗打扰；两次清理至少间隔 30 秒。":
        "Cleans silently in the background when a condition is met; at least 30 seconds between runs.",
    "全局快捷键": "Global hotkey",
    "清理内存：": "Clean memory:",
    "勾选后可在任何窗口按下组合键清理内存":
        "When enabled, press the shortcut in any window to clean memory",
    "立即清理…": "Clean now…",
    "可用 %s / 共 %s": "%s available / %s total",
    "快捷键格式无效，请使用 Ctrl / Alt / Shift + 字母、数字或 F1–F24":
        "Invalid hotkey. Use Ctrl / Alt / Shift + a letter, digit or F1–F24",
    "快捷键无效": "Invalid hotkey",
    "请使用 Ctrl / Alt / Shift + 字母、数字或 F1–F24。":
        "Use Ctrl / Alt / Shift + a letter, digit or F1–F24.",
    "全局快捷键已启用：%s": "Global hotkey enabled: %s",
    "快捷键注册失败，可能被其他程序占用":
        "Failed to register the hotkey; it may be used by another app",
    "快捷键不可用": "Hotkey unavailable",
    "这个快捷键可能已被其他程序占用，请换一个组合键。":
        "This hotkey may be used by another app. Please choose another combination.",
    "自动清理完成 · 释放 %s · 占用 %d%% → %d%%":
        "Auto cleanup done · freed %s · usage %d%% → %d%%",
    "没有选中": "Nothing selected",
    "至少勾选一个要清理的内存区域。": "Select at least one memory region to clean.",
}

