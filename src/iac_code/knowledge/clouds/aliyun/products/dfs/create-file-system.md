# 创建文件系统与容量吞吐规划

本专题适用于 `ALIYUN::DFS::FileSystem` 的创建时机、容量规划、介质与冗余选择、吞吐决策和文件系统边界。字段约束核对自 [ALIYUN::DFS::FileSystem 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dfs-filesystem#concept-42ccc82)；产品定位、挂载点和用量限制另见官方产品文档。

## 何时采用

- 需要为大数据分析、计算等 Hadoop 生态负载提供 HDFS 协议兼容共享存储时，创建 `ALIYUN::DFS::FileSystem`。`ProtocolType` 仅支持 `HDFS`，不能在该资源上切换其他协议。
- 新客户或适合对象存储语义的场景，先按官方产品概述评估 OSS-HDFS，再决定是否沿用已有 DFS 能力。
- 已有文件系统满足容量、性能和可用性需求时，复用该文件系统；只调整网段授权时，改用 [配置网段访问授权](knowledge://clouds/aliyun/products/dfs/authorize-network-access.md)，不为了授权变更重建文件系统。

## 依赖与资源来源

- `ZoneId` 必填，表示可用区。部署前确认目标地域的可用区支持情况，建议由调用方提供实际值，不硬编码未经核实的示例可用区。
- 已核实的 `ProtocolType`、`SpaceCapacity`、`StorageType`、`ZoneId` 均为业务值，不引用其他 ROS 资源；创建成功后可用 `Fn::GetAtt` 获取 `FileSystemId`，供后续引用或记录。
- 计算节点访问文件系统需要挂载点，并在 `core-site.xml` 中使用挂载点域名。挂载点 ROS 资源及其绑定字段不在已核实范围内，同栈创建前先核对官方 ROS 资源目录与 `GetResourceType` schema。
- 复用已有文件系统时，本栈不声明 `ALIYUN::DFS::FileSystem`；如需新增授权，先确认目标文件系统的挂载点和权限组关系，再进入访问规则专题。

## 容量与容量边界

- `SpaceCapacity` 必填，单位 GiB，ROS 资源定义范围为 1~10485760；实际存储数据量达到容量后无法继续写入。按当前数据量、增长预期和扩容规划设定。
- 官方快速入门说明，容量配置不用作计费依据，计费以实际写入数据产生的计费存储量为准。
- ROS schema 范围是模板字段校验边界，不等于所有地域的可用容量。官方页面在单个文件系统容量上限上表述不一致：使用限制页为 1 PiB，快速入门页为 1 EiB。大容量设计先以官方产品指南和地域可用性核对，再确定参数值。
- 官方使用限制还说明：每个账号在单个地域内最多创建 3 个文件系统，每个文件系统最多 2 个挂载点。多环境或多文件系统规划应先核对配额。

## 介质、冗余、吞吐与标识

- `StorageType` 必填，取值 `STANDARD`（默认，标准型）或 `PERFORMANCE`（性能型）。按性能要求选择；即使取值等于默认语义，ROS 必填字段仍需显式写入。
- `DataRedundancyType` 可选，取值 `LRS`（默认，本地冗余）或 `ZRS`（同城冗余）。`ZRS` 的附加适用条件在已提供摘要中不完整，启用前查官方资源定义。
- `ThroughputMode` 可选，取值 `Standard`（默认，标准吞吐）或 `Provisioned`（预置吞吐）。选择 `Provisioned` 时，`ProvisionedThroughputInMiBps` 必填，范围 1~5120，单位 MB/s；标准吞吐模式不需要配置预置吞吐数值。
- `FileSystemName` 可选，已知长度 6~64 且需全局唯一；完整命名规则以官方资源定义为准。`Description` 可选，长度上限 100。
- `PartitionNumber`、`StorageSetName` 为预留参数，不用于表达环境、部署模式或业务语义。

## 容易踩的坑

- 枚举大小写逐字使用：`HDFS`、`STANDARD`、`PERFORMANCE`、`LRS`、`ZRS` 为全大写，`Standard`、`Provisioned` 为首字母大写，不得统一改写。
- 单位不能混淆：`SpaceCapacity` 为 GiB，`ProvisionedThroughputInMiBps` 为 MB/s，两者均为数值属性。
- `ThroughputMode` 为 `Provisioned` 时，必须同时提供合法的 `ProvisionedThroughputInMiBps`。
- 属性直接位于资源 `Properties` 下，无嵌套配置对象或列表项；不要凭 API 或 SDK 参数名推断 ROS 层级。

## 官方资料

- [ALIYUN::DFS::FileSystem 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dfs-filesystem#concept-42ccc82)
- [文件存储HDFS版产品概述](https://help.aliyun.com/zh/hdfs/what-is)
- [文件存储HDFS版基本概念](https://help.aliyun.com/zh/hdfs/basic-concepts)
- [文件存储HDFS版快速入门](https://help.aliyun.com/zh/hdfs/quick-start-1)
- [产品使用限制与性能指标](https://help.aliyun.com/zh/hdfs/restrictions-on-use)
