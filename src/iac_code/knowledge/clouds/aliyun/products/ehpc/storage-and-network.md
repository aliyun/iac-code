# 共享存储与网络接入

本页覆盖 `ALIYUN::EHPC::Cluster` 的存储与网络配套选择，字段完整定义见[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ehpc-cluster#concept-2427604)。

## 何时采用

决定复用已有 NAS 文件系统、安全组，还是让集群同栈自动新建，以及配置登录节点访问方式时阅读本页。这些选择都写入集群资源的 `Properties`，由服务管理配套 NAS、安全组等资源。

## 共享存储（NAS）

- `VolumeType` 仅支持 NAS 文件存储，不能选其他存储产品。
- 同栈新建：`VolumeId` 留空时默认创建 Performance 型 NAS 文件系统，此时 `VolumeMountpoint` 可留空。
- 复用已有：指定 `VolumeId` 时需配套挂载目标 `VolumeMountpoint`（完整配套规则在摘要中截断，以官方文档为准）。
- `VolumeProtocol`：`nfs`/`smb`，默认 `nfs`。
- `AdditionalVolumes`（list，最多 10 项）挂载附加 NAS 文件系统；子字段结构未在离线摘要给出，查官方 schema。
- `RemoteDirectory` 为挂载的远程目录，最终挂载路径由 NAS 挂载点与远程目录组合而成（形如 `NasMountpoint:/RemoteDirectory`，完整说明摘要截断）。

## 网络与安全组

- 仅支持 VPC：`VSwitchId` 必填；`VpcId`、`ZoneId` 指定所属 VPC 与可用区。
- 安全组二选一：复用已有安全组填 `SecurityGroupId`；不用已有安全组时填 `SecurityGroupName` 新建（应用默认策略，完整说明摘要截断）。两者对应不同场景，不要同时随意填写。
- 集群输出属性 `SecurityGroupId` 可经 `Fn::GetAtt` 获取，供后续资源引用实际生效的安全组。
- `NetworkInterfaceTrafficMode` 为弹性网卡通信模式：`Standard` 使用 TCP 通信；`HighPerformance` 的说明在摘要中截断，语义与启用条件查官方文档。

## 登录节点访问

- `Password` 为登录节点 root 密码，8–30 字符且至少包含三类字符（完整字符类别在摘要中截断，以官方文档为准）；`KeyPairName` 为密钥对名称。
- `WithoutElasticIp`（boolean，默认 `false`）涉及登录节点是否使用弹性公网 IP（EIP）；字段名与官方描述语义存在歧义，配置前以官方文档确认，不要按字段名反推语义。
- `RemoteVisEnable`（boolean，默认 `false`）为 VNC 远程可视化开关。

## 易错边界

- `VolumeId` 留空即自动新建 NAS 文件系统，是新建资源而非复用；复用已有文件系统时不要漏配挂载目标。
- 安全组两字段对应“已有”与“新建”两种场景，按场景二选一。
- `WithoutElasticIp` 的字段名与描述有歧义，未确认语义前不要据其做公网访问设计。
