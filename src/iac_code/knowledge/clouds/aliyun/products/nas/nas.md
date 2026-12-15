# 文件存储 NAS

阿里云文件存储 NAS 是面向 ECS、E-HPC、容器服务等计算节点的共享分布式文件系统，兼容 POSIX 文件接口；ROS 编排使用 `ALIYUN::NAS::*` 与 `DATASOURCE::NAS::*` 类型。

## 选型与依赖

- 先定 `FileSystemType`：`standard` 为默认通用型，`extreme` 为极速型，`cpfs` 为文件存储 CPFS；类型决定条件必填与容量/吞吐语义，勿跨类型沿用参数。
- 网络与权限分开规划：`MountTarget` 决定文件系统接入哪个网络；`AccessGroup` 与 `AccessRule` 决定哪些来源网段、以何种读写与身份映射访问。
- 既有 VPC、交换机、文件系统、权限组用无默认值参数并以 `Ref` 绑定；同栈子资源用 `Fn::GetAtt` 读取父资源返回属性。
- 创建前用 `DATASOURCE::NAS::Zones` 查询目标地域与类型的可用区；协议、存储规格、容量与带宽组合随地域变化，不要外推。
- 在既有 CPFS 文件系统内做独立管理单元时评估 `ALIYUN::NAS::Fileset`；它不替代文件系统、挂载点或权限控制。

## 资源与关键约束

- `ALIYUN::NAS::FileSystem`：创建文件系统本体，返回 `FileSystemId`。必填 `ProtocolType` 与 `StorageType`；通用型协议常见示例 `NFS`、`SMB`，存储规格常见示例 `Performance`、`Capacity`，完整取值以资源定义为准。`extreme` 与 `cpfs` 必填 `Capacity`；`cpfs` 还必填 `VpcId`、`VSwitchId` 与 `Bandwidth`。`EncryptType` 仅在 `standard` 或 `extreme` 下有效；`ChargeType` 为 `Subscription` 时必填 `Duration`。同时指定 `VpcId` 与 `VSwitchId` 会预配默认挂载点，显式声明 `MountTarget` 时先确认是否重复。
- `ALIYUN::NAS::MountTarget`：把文件系统接入网络，返回 `MountTargetDomain`。必填 `FileSystemId`、`NetworkType` 与 `AccessGroupName`；`NetworkType` 取 `Classic` 或 `Vpc`。VPC 挂载需提供相互匹配的既有 `VpcId` 与 `VSwitchId`；`FileSystemId`、网络类型与网络位置不可更新，`AccessGroupName` 可更新。取得域名不等于客户端可挂载，还需网络可达、协议客户端与权限规则配合。
- `ALIYUN::NAS::AccessGroup`：创建权限组容器，返回 `AccessGroupName`。必填 `AccessGroupType` 与 `AccessGroupName`；类型取 `Vpc` 或 `Classic`，名称长度 3–64 个字符，以英文字母（大小写）、数字或中横线开头。`FileSystemType` 可选，取 `standard`（默认）、`extreme` 或 `cpfs`，且不可更新。权限组可独立交付，实际与文件系统的关联由挂载点完成。
- `ALIYUN::NAS::AccessRule`：在权限组下声明单条授权，返回 `AccessRuleId`。必填 `AccessGroupName`，该属性不可更新。`RWAccessType` 取 `RDWR`（默认）或 `RDONLY`；`UserAccessType` 取 `no_squash`（默认）、`root_squash` 或 `all_squash`；`Priority` 为 1–100 的整数，默认 1。`SourceCidrIp` 用于 IPv4 地址或网段；`Ipv6SourceCidrIp` 用于 IPv6 CIDR，仅极速型 NAS 中国内地各地域且文件系统已开启 IPv6 时支持，并只支持 VPC 网络；IPv4 与 IPv6 互斥。应把来源网段收窄到实际客户端网段。
- `ALIYUN::NAS::Fileset`：在既有 CPFS 文件系统内按绝对路径创建文件集，返回 `FsetId`、`FileSystemId` 与 `FileSystemPath`。必填 `FileSystemId` 与 `FileSystemPath`；CPFS 文件系统 ID 以 `cpfs-` 开头；路径父目录必须已存在。
- `ALIYUN::NAS::DataFlow`：为 CPFS 文件集接通同地域既有 OSS Bucket；创建条件、标识与引用、自动导入与替换排查见[CPFS 数据流动的 OSS 导入与常见故障排查](knowledge://clouds/aliyun/products/nas/dataflow-oss-import.md)。
- `ALIYUN::NAS::ProtocolService`：为 CPFS 文件系统创建协议服务，让 VPC 内客户端经 NFS 共享访问；协议类型仅 `NFS`、规格仅 `General`，`VpcId` 须与文件系统 VPC 一致。必填绑定、标识辨析、单值协议/规格的参数化、不可更新项的变更决策与输出读取见[CPFS 协议服务的 NFS 共享访问](knowledge://clouds/aliyun/products/nas/protocol-service-nfs-access.md)。
- `ALIYUN::NAS::ProtocolMountTarget`：在既有协议服务下创建导出目录，把一个既有文件集或 CPFS 既有目录导出供 VPC 内 NFS 客户端访问；只建协议服务不建导出目录，客户端仍无可挂载对象。必填 `FileSystemId`、`ProtocolServiceId`、`VpcId`、`VSwitchId` 且均不可更新，仅 `Description` 可更新；`FsetId` 与 `Path` 必须二选一，一个文件集或同一目录仅允许一个导出。对象选择、唯一性核实、命名引用与替换决策见[CPFS 协议服务导出目录的对象选择与变更](knowledge://clouds/aliyun/products/nas/protocol-export-directory.md)。
- `DATASOURCE::NAS::FileSystem`：按 ID 只读查询单个既有文件系统的当前配置（协议、存储、加密、付费与到期等），不接管其生命周期。`FileSystemId` 必填且可更新；`RefreshOptions` 默认 `Never`，栈更新时不重新读取，排查依赖最新配置时显式设 `Always`。核实用法与刷新决策见[既有文件系统的配置核实与刷新策略](knowledge://clouds/aliyun/products/nas/filesystem-config-check.md)。
- `DATASOURCE::NAS::AccessGroup`：按名称只读查询单个既有权限组，用于调整授权或挂载绑定前核实类型、规则数与挂载点引用数，不接管生命周期；显式绑定优先且不要重复生成默认参数，输出经 `Fn::GetAtt` 逐项读取该类型的单对象返回清单，需盘点多个组时用 `DATASOURCE::NAS::AccessGroups`。参数命名、刷新与输出核对见[单个权限组的按名称查询核实](knowledge://clouds/aliyun/products/nas/accessgroup-single-query.md)。
- `DATASOURCE::NAS::AccessGroups`：只读盘点既有权限组，返回 `AccessGroupNames` 名称列表与 `AccessGroups` 详情列表，不创建、不修改、不接管生命周期。仅 `AccessGroupName` 与 `RefreshOptions` 两个可选输入且均允许更新；改查询名即更换查询对象，默认 `Never` 栈更新不刷新、需最新结果显式 `Always`。接入既有模板的最小改动与配置保留规则见[权限组列表查询接入与配置保留](knowledge://clouds/aliyun/products/nas/accessgroups-query-preservation.md)。
- `DATASOURCE::NAS::Zones`：只读查询可用区，返回 `ZoneIds` 与 `Zones`。`FileSystemType` 可选取 `standard`、`extreme` 或 `cpfs`，默认 `all`；`RefreshOptions` 取 `Always` 或 `Never`。

## 易错边界

- `AccessGroupType` 与 `NetworkType` 都可取 `Vpc`，但分属不同资源，不能混用或互相替代。
- 摘录只列部分取值时按常见示例处理，完整枚举与校验以官方定义为准，不推断缺失约束。

## 官方资料

- 产品概述：https://help.aliyun.com/zh/nas/product-overview/what-is-nas
- `ALIYUN::NAS::FileSystem`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-nas-filesystem
- `ALIYUN::NAS::MountTarget`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-nas-mounttarget
- `ALIYUN::NAS::AccessGroup`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-nas-accessgroup
- `ALIYUN::NAS::AccessRule`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-nas-accessrule
- `ALIYUN::NAS::Fileset`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-nas-fileset
- `ALIYUN::NAS::DataFlow`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-nas-dataflow
- `ALIYUN::NAS::ProtocolService`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-nas-protocolservice
- `ALIYUN::NAS::ProtocolMountTarget`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-nas-protocolmounttarget
- `DATASOURCE::NAS::FileSystem`：https://help.aliyun.com/zh/ros/developer-reference/datasource-nas-filesystem
- `DATASOURCE::NAS::AccessGroup`：https://help.aliyun.com/zh/ros/developer-reference/datasource-nas-accessgroup
- `DATASOURCE::NAS::AccessGroups`：https://help.aliyun.com/zh/ros/developer-reference/datasource-nas-accessgroups
- `DATASOURCE::NAS::Zones`：https://help.aliyun.com/zh/ros/developer-reference/datasource-nas-zones
