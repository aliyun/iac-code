# 文件存储 NAS

文件存储 NAS（File Storage NAS）是面向阿里云 ECS 实例、E-HPC、容器服务等计算节点的分布式文件系统，提供可共享访问、弹性扩展、高可靠、高性能的文件存储，兼容 POSIX 文件接口，适合多台计算节点共同读写同一份数据。用 ROS 编排 NAS 时按顺序决策：文件系统形态与规格、可用区与挂载网络、CPFS 是否需经协议服务以 NFS 接入、客户端访问权限、是否需要目录级管理。产品定位见[什么是文件存储 NAS](https://help.aliyun.com/zh/nas/product-overview/what-is-nas)与[文件存储 NAS 产品文档](https://help.aliyun.com/zh/nas/)。

## 核心资源与选型

- `ALIYUN::NAS::FileSystem`：创建文件系统本体，决定类型、协议、存储规格与计费，返回 `FileSystemId`。`FileSystemType` 常见取值为 `standard`、`extreme`、`cpfs`，会影响 `Capacity`、`ZoneId`、`VpcId`/`VSwitchId`、`Bandwidth` 等字段是否必填；选型与条件见[规划 NAS 文件系统与挂载点](knowledge://clouds/aliyun/products/nas/nas-filesystem-mounttarget.md)。
- `ALIYUN::NAS::MountTarget`：为已有文件系统创建网络入口并绑定权限组，返回 `MountTargetDomain`。VPC 挂载依赖相互匹配的既有 `VpcId` 与 `VSwitchId`；新建通用型挂载点应使用 VPC 网络。网络决策见[规划 NAS 文件系统与挂载点](knowledge://clouds/aliyun/products/nas/nas-filesystem-mounttarget.md)。
- `ALIYUN::NAS::ProtocolService`：为既有 CPFS 文件系统启用 NFS 协议接入，返回 `ProtocolServiceId` 与 `FileSystemId`；不创建存储、VPC 或交换机。协议服务 VPC 须与文件系统 VPC 保持一致；除 `Description` 外，身份、网络、协议、规格与吞吐字段创建后不可更新。是否采用、字段约束、局部示例与 `Fn::GetAtt` 输出检查点见[为 CPFS 文件系统启用 NFS 协议服务](knowledge://clouds/aliyun/products/nas/nas-protocol-service.md)。
- `ALIYUN::NAS::AccessGroup`：创建权限规则容器，返回 `AccessGroupName`。组类型须与挂载点网络类型一致，文件系统类型须与目标文件系统一致；详见[配置 NAS 客户端访问权限](knowledge://clouds/aliyun/products/nas/nas-access-control.md)。
- `ALIYUN::NAS::AccessRule`：在权限组内逐条控制来源网段、读写与用户映射，依赖 `Properties.AccessGroupName` 指向目标组，返回 `AccessRuleId`。规则须经挂载点绑定的权限组作用于客户端；详见[配置 NAS 客户端访问权限](knowledge://clouds/aliyun/products/nas/nas-access-control.md)。
- `ALIYUN::NAS::Fileset`：在已有文件系统下按绝对路径创建目录级管理单元，依赖 `FileSystemId` 与 `FileSystemPath`，返回 `FsetId` 等标识。它不提供挂载域名，也不改变既有授权；详见[管理 NAS 文件集](knowledge://clouds/aliyun/products/nas/nas-fileset.md)。
- `DATASOURCE::NAS::AccessGroup`：复用既有权限组、其生命周期不由 ROS 接管，而挂载点换绑核对、授权审计或栈输出需要类型、描述、规则数量或挂载点使用数量时，按必填且允许更新的 `AccessGroupName` 只读查询；只传名称时无需声明查询，刷新决策与五个 `Fn::GetAtt` 输出见[查询既有 NAS 权限组信息](knowledge://clouds/aliyun/products/nas/nas-accessgroup-lookup.md)。
- `DATASOURCE::NAS::AccessGroups`：只读盘点或审计既有权限组，以可选且允许更新的 `AccessGroupName` 筛选，返回 `AccessGroupNames` 名称列表与 `AccessGroups` 详情列表；审计需反映栈外变化时显式选择 `Always`。只需传组名给下游时无需查询，刷新策略、双列表引用及 `Vpc`/`Classic` 与挂载点网络核对见[批量盘点既有 NAS 权限组](knowledge://clouds/aliyun/products/nas/nas-accessgroups-lookup.md)。
- `DATASOURCE::NAS::FileSystem`：按传入的 `FileSystemId`（String，必填，允许更新）查询既有文件系统的存储类型、协议、可用区、加密、容量与付费类型等属性，供复用场景的挂载规划、条件核对与栈输出；不创建资源、不接管生命周期。栈更新刷新策略默认 `Never`，需取最新值时写 `Always`；查询输入、返回属性与输出引用见[查询既有 NAS 文件系统信息](knowledge://clouds/aliyun/products/nas/nas-filesystem-lookup.md)。
- `DATASOURCE::NAS::FileSystems`：只读盘点既有文件系统，按 `FileSystemType` 筛选多个对象并批量输出 ID、状态与详情；`FileSystemId` 可选，可缩小到单个对象。已知 ID 的单对象属性查询用 `DATASOURCE::NAS::FileSystem`，筛选、刷新、列表引用及 `Running` 前置条件见[按类型盘点既有 NAS 文件系统](knowledge://clouds/aliyun/products/nas/nas-filesystems-lookup.md)。
- `DATASOURCE::NAS::Zones`：创建文件系统前查询目标地域可用区，返回 `ZoneIds` 与 `Zones`；`FileSystemType` 可选且默认 `all`，完整取值以[官方数据源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-nas-zones#concept-469e4ff)为准。

## 复用还是同栈创建

- 文件系统、VPC、交换机或权限组已存在且无需 ROS 接管时，用无默认值参数传入 ID 或名称，只补缺失能力（如新增挂载点、授权规则或文件集），不重复创建同用途资源。
- 既有 CPFS 文件系统仅需补 NFS 协议接入时，用无默认值参数传入文件系统与匹配网络并声明 `ALIYUN::NAS::ProtocolService`，不为此重建文件系统；字段约束与云端校验边界见[为 CPFS 文件系统启用 NFS 协议服务](knowledge://clouds/aliyun/products/nas/nas-protocol-service.md)。
- 同栈创建时用返回属性衔接依赖：`MountTarget` 取文件系统的 `FileSystemId`；`MountTarget` 与 `AccessRule` 取权限组的 `AccessGroupName`；`Fileset` 与 `ProtocolService` 取文件系统的 `FileSystemId`。
- 新建 `AccessGroup` 与 `AccessRule` 后，须由 `MountTarget` 绑定该权限组，规则才会影响客户端；只给已有挂载点补规则时，优先在当前绑定的权限组内调整。
- 通用型文件系统同时声明 `VpcId` 与 `VSwitchId` 会预配默认挂载点，是否与显式 `MountTarget` 并存的取舍见[规划 NAS 文件系统与挂载点](knowledge://clouds/aliyun/products/nas/nas-filesystem-mounttarget.md)。

## 运行边界

- 容量、带宽与可用区支持随地域和文件系统类型变化，创建前先用 `DATASOURCE::NAS::Zones` 核对目标类型的可用区支持，再确认可购规格。
- 字段枚举、地域支持或规格不确定时，先查对应官方 ROS schema 与产品文档；未核实前不把常见示例当作完整校验白名单。
- 模板部署成功不等于客户端已挂载；网络、协议客户端、授权与挂载点状态的前置条件见[规划 NAS 文件系统与挂载点](knowledge://clouds/aliyun/products/nas/nas-filesystem-mounttarget.md)。

## 官方资料

- [ALIYUN::NAS::FileSystem](https://help.aliyun.com/zh/ros/developer-reference/aliyun-nas-filesystem)
- [ALIYUN::NAS::MountTarget](https://help.aliyun.com/zh/ros/developer-reference/aliyun-nas-mounttarget)
- [ALIYUN::NAS::AccessGroup](https://help.aliyun.com/zh/ros/developer-reference/aliyun-nas-accessgroup)
- [ALIYUN::NAS::AccessRule](https://help.aliyun.com/zh/ros/developer-reference/aliyun-nas-accessrule)
- [ALIYUN::NAS::Fileset](https://help.aliyun.com/zh/ros/developer-reference/aliyun-nas-fileset)
- [ALIYUN::NAS::ProtocolService](https://help.aliyun.com/zh/ros/developer-reference/aliyun-nas-protocolservice)
- [DATASOURCE::NAS::AccessGroup](https://help.aliyun.com/zh/ros/developer-reference/datasource-nas-accessgroup)
- [DATASOURCE::NAS::AccessGroups](https://help.aliyun.com/zh/ros/developer-reference/datasource-nas-accessgroups)
- [DATASOURCE::NAS::FileSystem](https://help.aliyun.com/zh/ros/developer-reference/datasource-nas-filesystem)
- [DATASOURCE::NAS::FileSystems](https://help.aliyun.com/zh/ros/developer-reference/datasource-nas-filesystems)
- [DATASOURCE::NAS::Zones](https://help.aliyun.com/zh/ros/developer-reference/datasource-nas-zones)
