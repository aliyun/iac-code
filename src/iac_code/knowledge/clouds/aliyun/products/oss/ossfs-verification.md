# ossfs / ossfs2 挂载检查与远端验证

## 什么时候可以写入

- 先检查本次挂载命令的退出码。挂载失败、超时或退出状态不明时，停止写入和性能测试，保留错误信息。预建的本地目录也能通过可读检查和 `ls`，不能据此报告挂载成功。
- 命令成功后，在执行读写的进程所在挂载命名空间核对挂载表。Linux 可用 `findmnt --mountpoint "$dir" -o TARGET,FSTYPE,SOURCE` 或解析 `/proc/self/mountinfo`。仅用 `findmnt --target` 可能查到父文件系统。
- 挂载点必须精确匹配目标目录，文件系统类型须与当前驱动相符。核对可辨识的挂载源和配置中的 Bucket、前缀。无匹配、类型错误或来源冲突时停止，不能把其他 FUSE 挂载当成目标 OSS。

## 怎样证明写到了目标 Bucket

- 挂载检查通过且允许测试写入后，用应用身份写入本次唯一的小文件，检查写入和关闭结果。按挂载前缀与相对路径确定对象键，绕过挂载目录，从目标 Bucket 用 `GetObject` 读回并比对内容。只读场景可核对已有的已知对象，不主动写探针。
- 只有远端内容一致才报告写入验证通过。挂载目录里的回读可能命中缓存。远端对象缺失、内容不符或无读取权限时说明验证结果，暂不开展写入压测。清理仅限本次创建的测试对象。

参考 [ossfs 2.0 挂载](https://help.aliyun.com/zh/oss/developer-reference/mount-buckets-using-ossfs-2-0)、[findmnt](https://man7.org/linux/man-pages/man8/findmnt.8.html) 和 [GetObject](https://help.aliyun.com/zh/oss/developer-reference/getobject)。
