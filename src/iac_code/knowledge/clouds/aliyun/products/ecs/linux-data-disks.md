# Linux ECS 数据盘识别与初始化

## 找到本次授权的盘

- Linux 数据盘挂载前用云盘 ID 和序列号确认设备。ROS 的 Device 不能保证是来宾系统的路径。找不到 /dev/xvdb 时，实际设备可能是 /dev/vdb 或 /dev/nvme1n1。不要按盘符、枚举顺序或容量取第一块盘。
- 独立创建的云盘可引用 ALIYUN::ECS::Disk 的 DiskId，初始化命令依赖挂载完成。随实例创建时可用 DATASOURCE::ECS::Disks 按 InstanceId、DiskType=data 和约定的盘名查询。先核实归属及结果数量，再传入目标盘 ID。查询结果多于一块时不能默认取首项。
- 等待设备时设定超时，每次重新用 `lsblk -b -o NAME,TYPE,SIZE,SERIAL,FSTYPE,UUID,MOUNTPOINTS` 枚举。阿里云云盘 ID 为 `d-` 加完整序列号，可用 udevadm 或 NVMe 控制器的序列号交叉核实。目标必须唯一，容量只作复核。超时、身份不明或匹配冲突时输出脱敏的设备和挂载状态并失败退出。

## 写入前检查与重试

- 用 `findmnt` 和块设备树排除系统盘、启动盘及其父子设备。核对只读状态、分区、占用和已有签名。格式化前再次确认设备身份，只对本次明确授权初始化的全新空盘创建文件系统。探测失败、已有分区或未知签名时停止，不能把查不到 UUID 当成空盘证明。
- 所有写入前同时读取持久配置（/etc/fstab 或约定的挂载单元）和当前挂载源。挂载点被别的设备占用、目标盘在别处使用、目录中有待保护文件或配置冲突时，立即停止，不能先格式化再检查。
- 区分首次初始化和重试。仅全新空盘且挂载点和配置均空闲时才创建文件系统。重复执行时保留已有文件系统，先比对目标盘 UUID 与原挂载记录。已有文件系统但没有原记录时，不能自行补登记来证明归属，应停止并确认接管授权。已有记录且 UUID、类型和目录都一致时，已挂载则验证，未挂载才按原配置挂载。
- 创建文件系统后重新读取 UUID。按 UUID 在 /etc/fstab 中只保留一条对应记录，挂载到约定目录。已挂载也要核对实际来源。用 `findmnt --mountpoint` 检查精确挂载点、源设备和文件系统，失败时返回非零状态，不能仅凭目录存在或写入 fstab 报成功。

参考：[块存储序列号](https://help.aliyun.com/zh/ecs/user-guide/query-the-serial-number-of-a-disk)、[ROS 云盘](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ecs-disk)、[ROS 云盘查询](https://help.aliyun.com/zh/ros/developer-reference/datasource-ecs-disks)。
