# 海尔 LH55U3200 本地兼容测试

基于杨家三郎的[麦动 KTV v1.5.10](https://github.com/ktv668899/maidong-ktv/releases/tag/v1.5.10)。保留[原协议](../../LICENSE)，仅供个人非商用学习和测试。此目录针对该 APK 的混淆结果，换版本需逐项重新核对。尚未改动上游 Gradle 工程或配置自动发布。

## 设备与使用

- 目标为 Android 4.0.4、API 15、armeabi-v7a、横屏遥控器。测试包沿用 com.local.ktv 和独立签名。无法覆盖其他证书签名的原版，请先备份自己的数据。
- 测试版保留 AndroidX 生命周期初始化，适配旧版视图、动画、数据库游标、存储及 TLS。用上游 PNG 资源处理系统无法识别的矢量图，保留 AppCompat 自检资源。使用应用内置的原生点歌路径，停用脚本桥初始化、自动更新检查、开机自启、远程诊断上传和对共享 muse 目录的清理。联网点歌仍依赖上游服务及相应的使用权限。上游歌曲服务的设备心跳仍保留。
- IJK 使用 ARMv7 软解码，最大缓冲区调整为 3 MiB，允许播放落后时丢帧。无可用麦克风时将重试间隔从 5 秒延长到 30 秒。原唱、伴唱、麦克风和高码率视频需单独测试。
- 在共享存储的 MaidongKTV/import 放入自己有权播放的素材，重启后进入「本地」。上游文件校验要求至少 6 MiB。手机与电视连接同一可信局域网后可以用应用显示的二维码点歌。
- 共享存储只有约 796 MiB。曲库目录所在卷可用空间低于 1700 MiB 时跳过完整同步，防止下载及解压耗尽空间。没有数据库也可进入首页。找不到可读数据库时，“搜索”和“歌名”转到本地检索，部分分类和排行榜为空。
- 首选手动准备的 U 盘目录 /mnt/usb/卷名/MaidongKTV/database，未找到时使用应用根目录下的 database。首次访问数据库时确定位置，插拔 U 盘后请重启应用。U 盘还支持 KTV 和 songs 媒体目录。挂载点、权限及网络服务需另行实测。
- 在有权限使用的现有 SQLite 曲库上，可离线运行 `python3 compact.py 原始文件.db muse.db`。只保留当前版本查询用到的表和列，过滤已删除记录，重建查询索引。默认输出上限为 400 MiB，超过时停止，不会覆盖原文件。先通过 `python3 test_compact.py` 检查示例。不要将数据库或密钥上传到仓库。把转换结果放入目标设备的 MaidongKTV/database 目录，文件名为 muse.db。电视独立检索，无需后台电脑。

## T9 搜索验证

- 转换时在同一个只读源库快照中逐行核对各表保留的字段。所有 `songs.deleted_at IS NULL` 的曲目均保留，同名版本按原记录保存。转换中途不按数量、热度或语种截断。验证失败或超过容量预算时不生成目标文件。索引也占空间，实际大小取决于输入库。
- 对纯英文、数字和其他 ASCII 输入，T9 在原有首字母和全拼前缀匹配之外增加歌名完整匹配，忽略英文字母大小写。保留上游中文搜索和电视端计数上限。歌名匹配不包含自动繁简转换或别名推断。
- 海尔实机通过局域网点歌接口查询 10,004 条有效模拟记录，验证了同名双版本、无拼音字段的英文和数字歌名、首字母、全拼前缀、歌手、末尾样本及已删除记录。测试库不含媒体。尚未验证真实 Muse 数据量、覆盖率或在线点播。
- 手机点歌接口查询电视上的数据。没有实际曲库时只能检索本地媒体。第三方音乐目录的记录编号不能直接代替麦动的点歌编号。

## 本地构建

在仓库上一级准备以下文件。构建工具不需要联网。

- .build/ktv/original.apk 为上游 v1.5.10 发布的 maidong-ktv-release.apk
- .build/ktv/conscrypt-android-2.2.1.aar 为 org.conscrypt 的 Android AAR。也支持从同级 .build/source-gradle 的 Gradle 缓存读取
- .build/apktool.jar 为 Apktool 2.11.1
- .build/android-14 为 Android SDK Build Tools 34 的解压目录，包含 zipalign、lib/d8.jar 与 lib/apksigner.jar
- .build/source-sdk/platforms/android-33/android.jar 为 Android SDK 平台存根

JDK 21 和 Python 3 环境下，从仓库运行 `python3 tools/haier/build.py 9`。脚本核验原 APK 及 Conscrypt 摘要，执行反编译、代码修改、重新打包、对齐、签名和检查。首次在仓库上一级的 Haier-Signing-Backup 创建独立本地密钥。更新安装必须保留同一密钥。工作目录 .build/ktv/base 和 patched 是生成的临时目录，请勿手工改动。
