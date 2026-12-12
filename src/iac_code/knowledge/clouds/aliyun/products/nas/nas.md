# 文件存储 NAS

文件存储 NAS（File Storage NAS）是面向阿里云 ECS 实例、E-HPC、容器服务等计算节点的分布式文件系统，可共享访问、弹性扩展、高可靠、高性能，兼容 POSIX 文件接口，适合多台计算节点共同读写同一份数据。ROS 编排按序决策：文件系统形态与规格、可用区与挂载网络、CPFS 是否需经协议服务以 NFS 接入并导出目录、客户端访问权限、目录级管理与 OSS 数据导入。定位见[什么是文件存储 NAS](https://help.aliyun.com/zh/nas/product-overview/what-is-nas)与[产品文档](https://help.aliyun.com/zh/nas/)。

## 核心资源与选型

- `ALIYUN::NAS::FileSystem`：创建文件系统本体，决定类型、协议、规格与计费，返回 `FileSystemId`。`FileSystemType` 常见取值 `standard`/`extreme`/`cpfs`，影响 `Capacity`、`ZoneId`、`VpcId`/`VSwitchId`、`Bandwidth` 等是否必填；选型与条件见[规划 NAS 文件系统与挂载点](knowledge://clouds/aliyun/products/nas/nas-filesystem-mounttarget.md)。
- `ALIYUN::NAS::MountTarget`：为已有文件系统创建网络入口并绑定权限组，返回 `MountTargetDomain`。VPC 挂载须相互匹配的既有 `VpcId` 与 `VSwitchId`。网络决策见[规划 NAS 文件系统与挂载点](knowledge://clouds/aliyun/products/nas/nas-filesystem-mounttarget.md)。
- `ALIYUN::NAS::ProtocolService`：为既有 CPFS 文件系统启用 NFS 协议接入，返回 `ProtocolServiceId`；不创建存储、VPC 或交换机。VPC 须与文件系统一致；更新限制、示例与输出检查点见[为 CPFS 文件系统启用 NFS 协议服务](knowledge://clouds/aliyun/products/nas/nas-protocol-service.md)。
- `ALIYUN::NAS::ProtocolMountTarget`：在已启用 NFS 协议服务的 CPFS 上，把已存在的文件集或目录导出给 VPC 内客户端。`FsetId` 与 `Path` 必须且只能指定其一，同一文件集或目录仅允许一个导出；必填字段、更新限制与排查见[为 CPFS 协议服务配置导出目录](knowledge://clouds/aliyun/products/nas/nas-protocol-mount-target.md)。
- `ALIYUN::NAS::AccessGroup`：创建权限规则容器，返回 `AccessGroupName`。组类型与文件系统类型须分别匹配挂载点网络与目标文件系统；详见[配置 NAS 客户端访问权限](knowledge://clouds/aliyun/products/nas/nas-access-control.md)。
- `ALIYUN::NAS::AccessRule`：在权限组内逐条控制来源网段、读写与用户映射，依赖 `Properties.AccessGroupName`，返回 `AccessRuleId`。规则须经挂载点绑定的权限组作用于客户端；详见[配置 NAS 客户端访问权限](knowledge://clouds/aliyun/products/nas/nas-access-control.md)。
- `ALIYUN::NAS::Fileset`：在已有文件系统下按绝对路径创建目录级管理单元，依赖 `FileSystemId` 与 `FileSystemPath`，返回 `FsetId` 等；不提供挂载域名，也不改变既有授权。详见[管理 NAS 文件集](knowledge://clouds/aliyun/products/nas/nas-fileset.md)。
- `ALIYUN::NAS::DataFlow`：把同地域既有 OSS Bucket 的数据导入既有 CPFS 文件系统的文件集，返回 `DataFlowId`；源端仅支持 OSS，带宽仅 600/1200/1500 MB/s 且须小于文件系统 IO 带宽，默认不自动导入源端更新。条件与导入策略见[从 OSS 向 CPFS 导入数据](knowledge://clouds/aliyun/products/nas/nas-dataflow.md)。
- `DATASOURCE::NAS::AccessGroup`：按必填可更新的 `AccessGroupName` 只读查询单个既有权限组的类型、规则数量与挂载点使用数量，供换绑核对、授权审计或栈输出，不接管生命周期；只传名称给下游时无需查询。刷新决策与五个输出见[查询既有 NAS 权限组信息](knowledge://clouds/aliyun/products/nas/nas-accessgroup-lookup.md)。
- `DATASOURCE::NAS::AccessGroups`：只读盘点或审计既有权限组，以可选可更新的 `AccessGroupName` 筛选，返回 `AccessGroupNames` 与 `AccessGroups` 双列表；需反映栈外变化时显式选 `Always`。刷新策略、双列表引用与网络类型核对见[批量盘点既有 NAS 权限组](knowledge://clouds/aliyun/products/nas/nas-accessgroups-lookup.md)。
- `DATASOURCE::NAS::FileSystem`：按必填可更新的 `FileSystemId` 只读查询既有文件系统的存储类型、协议、可用区、加密、容量、带宽与付费等属性，供挂载规划、核对与输出，不接管生命周期；刷新默认 `Never`，需最新值用 `Always`。输入与返回属性见[查询既有 NAS 文件系统信息](knowledge://clouds/aliyun/products/nas/nas-filesystem-lookup.md)。
- `DATASOURCE::NAS::FileSystems`：只读盘点既有文件系统，按 `FileSystemType` 筛选并批量输出 ID、状态与详情，`FileSystemId` 可选、可缩小到单个对象；查单对象属性用 `DATASOURCE::NAS::FileSystem`，筛选、刷新与 `Running` 前置条件见[按类型盘点既有 NAS 文件系统](knowledge://clouds/aliyun/products/nas/nas-filesystems-lookup.md)。
- `DATASOURCE::NAS::Zones`：创建前查询目标地域可用区，返回 `ZoneIds` 与 `Zones`；`FileSystemType` 可选且默认 `all`，完整取值以[官方文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-nas-zones#concept-469e4ff)为准。

## 复用还是同栈创建

- 文件系统、VPC、交换机或权限组已存在且无需 ROS 接管时，用无默认值参数传入 ID 或名称，只补缺失能力（如挂载点、授权规则、文件集、导出目录、协议服务或数据流动），不重复创建同用途资源。
- 同栈创建用返回属性衔接依赖：`MountTarget`、`Fileset` 与 `ProtocolService` 取文件系统的 `FileSystemId`；`MountTarget` 与 `AccessRule` 取权限组的 `AccessGroupName`；`ProtocolMountTarget` 取协议服务的 `ProtocolServiceId` 与文件集的 `FsetId`；`DataFlow` 取 CPFS `FileSystemId` 与文件集 `FsetId`。
- 新建权限组与规则后，须由 `MountTarget` 绑定才影响客户端；只补规则时优先在挂载点当前绑定的组内调整。
- 通用型文件系统同时声明 `VpcId` 与 `VSwitchId` 会预配默认挂载点，与显式 `MountTarget` 并存的取舍见[规划 NAS 文件系统与挂载点](knowledge://clouds/aliyun/products/nas/nas-filesystem-mounttarget.md)。

## 运行边界

- 容量、带宽与可用区支持随地域和类型变化，创建前先用 `DATASOURCE::NAS::Zones` 核对，再确认可购规格。
- 字段枚举、地域或规格不确定时先查官方 ROS schema 与产品文档；不把常见示例当作完整校验白名单。
- 部署成功不等于客户端已挂载；网络、授权与挂载点状态前置条件见[规划 NAS 文件系统与挂载点](knowledge://clouds/aliyun/products/nas/nas-filesystem-mounttarget.md)。

## 官方资料

- [ALIYUN::NAS::FileSystem](https://help.aliyun.com/zh/ros/developer-reference/aliyun-nas-filesystem)
- [ALIYUN::NAS::MountTarget](https://help.aliyun.com/zh/ros/developer-reference/aliyun-nas-mounttarget)
- [ALIYUN::NAS::AccessGroup](https://help.aliyun.com/zh/ros/developer-reference/aliyun-nas-accessgroup)
- [ALIYUN::NAS::AccessRule](https://help.aliyun.com/zh/ros/developer-reference/aliyun-nas-accessrule)
- [ALIYUN::NAS::Fileset](https://help.aliyun.com/zh/ros/developer-reference/aliyun-nas-fileset)
- [ALIYUN::NAS::DataFlow](https://help.aliyun.com/zh/ros/developer-reference/aliyun-nas-dataflow)
- [ALIYUN::NAS::ProtocolService](https://help.aliyun.com/zh/ros/developer-reference/aliyun-nas-protocolservice)
- [ALIYUN::NAS::ProtocolMountTarget](https://help.aliyun.com/zh/ros/developer-reference/aliyun-nas-protocolmounttarget)
- [DATASOURCE::NAS::AccessGroup](https://help.aliyun.com/zh/ros/developer-reference/datasource-nas-accessgroup)
- [DATASOURCE::NAS::AccessGroups](https://help.aliyun.com/zh/ros/developer-reference/datasource-nas-accessgroups)
- [DATASOURCE::NAS::FileSystem](https://help.aliyun.com/zh/ros/developer-reference/datasource-nas-filesystem)
- [DATASOURCE::NAS::FileSystems](https://help.aliyun.com/zh/ros/developer-reference/datasource-nas-filesystems)
- [DATASOURCE::NAS::Zones](https://help.aliyun.com/zh/ros/developer-reference/datasource-nas-zones)
