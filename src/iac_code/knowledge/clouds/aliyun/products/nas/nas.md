# 文件存储 NAS

文件存储 NAS（Apsara File Storage NAS）是面向 ECS、E-HPC、容器服务等计算节点的共享文件存储服务，兼容 POSIX 文件接口，适合多客户端共享访问、弹性扩展与业务系统上云迁移，官方说明见 [什么是文件存储 NAS](https://help.aliyun.com/zh/nas/product-overview/what-is-nas)。用 ROS 编排 NAS 时，建议按“先查可用区，再建文件系统，然后配置网络与访问权限，最后按需管理文件集”的顺序决策；本页保留选型入口与关键边界，字段细节见同目录专题页。

## 资源能力地图

- `DATASOURCE::NAS::Zones`：按 `FileSystemType` 查询地域内 NAS 可用区，不创建云资源；`ZoneIds` 可直接输出可用区 ID 列表，用于展示、选型或后续引用。查询输入、输出与局部模板写法见 [NAS 可用区查询](knowledge://clouds/aliyun/products/nas/nas-zone-query.md)。
- `ALIYUN::NAS::FileSystem`：文件系统本体，决定文件系统类型、协议、存储类型与计费；返回 `FileSystemId`，详见 [NAS 文件系统与挂载点](knowledge://clouds/aliyun/products/nas/nas-filesystem-mounttarget.md)。
- `ALIYUN::NAS::MountTarget`：挂载点，把文件系统、权限组与 VPC 网络关联起来；返回 `MountTargetDomain`，详见同上专题。
- `DATASOURCE::NAS::FileSystems`：按类型或文件系统 ID 批量只读查询既有文件系统，不创建资源、不接管生命周期；返回 `FileSystemIds` 与含状态、计费类型、存储类型的详情列表，迁移盘点见 [NAS 存量文件系统盘点](knowledge://clouds/aliyun/products/nas/nas-filesystems-inventory.md)。
- `ALIYUN::NAS::AccessGroup` 与 `ALIYUN::NAS::AccessRule`：分别承担权限容器与客户端授权规则，返回 `AccessGroupName` 与 `AccessRuleId`，详见 [NAS 访问权限](knowledge://clouds/aliyun/products/nas/nas-access-control.md)。
- `DATASOURCE::NAS::AccessGroup`：按名称只读查询单个既有权限组，不创建、不修改、不接管生命周期；返回规则数量、权限组类型与挂载点引用数，用于挂载或读写异常时核实配置与评估改动影响，见 [NAS 权限组配置核实](knowledge://clouds/aliyun/products/nas/nas-accessgroup-query.md)。
- `ALIYUN::NAS::Fileset`：已有文件系统下的目录级管理单元，典型用于 CPFS；返回 `FsetId` 等属性，详见 [NAS 文件集](knowledge://clouds/aliyun/products/nas/nas-fileset.md)。
- `ALIYUN::NAS::DataFlow`：在既有文件系统（官方示例为 CPFS）与同地域 OSS 存储桶之间配置数据流动；复用既有文件系统与文件集（`FsetId`），只声明本资源，吞吐须小于文件系统 IO 带宽；返回 `DataFlowId`、`FileSystemId`。前置条件、字段约束与局部写法见 [NAS 数据流动](knowledge://clouds/aliyun/products/nas/nas-dataflow.md)。
- 关联链：可用区查询结果影响文件系统与交换机选择；`MountTarget` 引用 `FileSystemId` 与 `AccessGroupName`；`AccessRule` 引用 `AccessGroupName`；`Fileset` 引用 `FileSystemId`，但不替代挂载点；`DataFlow` 引用 `FileSystemId` 与 `FsetId`。

## 核心选型与操作判断

- 工具选择：只读查询可用区、既有文件系统或既有权限组时用 `DATASOURCE::NAS::Zones`、`DATASOURCE::NAS::FileSystems`、`DATASOURCE::NAS::AccessGroup`；创建资源或接管其生命周期（文件系统、挂载点、权限、文件集、数据流动）时用对应 `ALIYUN::NAS::*` 类型。需求为“只读查询已有对象、不接管生命周期”时选数据源，不要误用创建类型；两类资源支持的返回属性不同，各自按资源定义核对。
- 新建完整链路时，先用 `DATASOURCE::NAS::Zones` 确认目标文件系统类型在地域内的可用区，再创建 `FileSystem`、`AccessGroup`、`AccessRule` 与 `MountTarget`。可用区与存储类型支持随地域和时间变化，不要把某次查询结果固化为静态白名单。
- 迁移盘点：把控制台创建的存量文件系统纳入 ROS 前，用 `DATASOURCE::NAS::FileSystems` 批量核对状态、计费类型与存储类型再决定复用或新建；承载业务数据的既有文件系统应引用复用，误声明为新建只会得到空的新文件系统，业务读不到原数据。状态 `Running` 才可做创建挂载点等后续操作；栈更新默认不刷新查询结果（`Never`），迁移期间核对最新现状须显式选 `Always`。盘点决策与保护边界见 [NAS 存量文件系统盘点](knowledge://clouds/aliyun/products/nas/nas-filesystems-inventory.md)。
- `FileSystem` 的类型（常见如 `standard`、`extreme`、`cpfs`）会改变其他属性的有效性与必填性；不要把通用型的协议、存储类型或计费组合沿用到极速型或 CPFS。
- VPC 挂载的网络、权限组与可用区边界见 [NAS 文件系统与挂载点](knowledge://clouds/aliyun/products/nas/nas-filesystem-mounttarget.md) 与 [NAS 访问权限](knowledge://clouds/aliyun/products/nas/nas-access-control.md)；选择交换机时同时考虑客户端可达路径。
- 给已有文件系统新增或收紧访问时，只声明权限组、权限规则，必要时加挂载点；不需要重建 `FileSystem`。复用栈外资源时，用无默认值的 String 参数经 `Ref` 传入。
- 排查客户端挂载或读写异常时，先按名称只读核实既有权限组的类型、规则数与挂载点引用数，再决定收紧规则、更换绑定还是排查他处；查询在栈更新时默认不刷新（`Never`），需要最新配置显式选 `Always`，决策与易错点见 [NAS 权限组配置核实](knowledge://clouds/aliyun/products/nas/nas-accessgroup-query.md)。
- 在已有文件系统下创建文件集时，只声明 `ALIYUN::NAS::Fileset`；它依附于文件系统，不承担网络接入或访问授权，客户端仍通过 `MountTarget` 访问。
- 文件系统默认挂载点预配与显式挂载点的取舍见 [NAS 文件系统与挂载点](knowledge://clouds/aliyun/products/nas/nas-filesystem-mounttarget.md)。
- 数据源查询只反映查询或上次刷新时刻的账号可见结果；模板静态校验只证明结构与引用正确，不证明云端可用区、库存、配额、授权生效或部署结果。

## 模板表达要点

- 同栈子资源用 `Fn::GetAtt` 取父资源返回属性，例如挂载点取文件系统的 `FileSystemId`，规则与挂载点取权限组的 `AccessGroupName`；栈外已有资源经参数 `Ref` 传入。数据源返回值同样用 `Fn::GetAtt` 引用，局部示例见对应查询专题。
- 只填写需求明确要求、必填或条件必填的字段，参数定义与模板顶层同样不主动补可选字段；参数 `Description`、资源描述、标签、默认挂载点、数据源刷新策略等可选能力仅在需求明确要求时写入，即使惯例常见也不主动补写。字段约束与局部示例见各专题页。

## 官方资料

- 文件存储 NAS 产品入口：https://help.aliyun.com/zh/nas/
- 什么是文件存储 NAS：https://help.aliyun.com/zh/nas/product-overview/what-is-nas
- `DATASOURCE::NAS::Zones`：https://help.aliyun.com/zh/ros/developer-reference/datasource-nas-zones
- `DATASOURCE::NAS::AccessGroup`：https://help.aliyun.com/zh/ros/developer-reference/datasource-nas-accessgroup
- `DATASOURCE::NAS::FileSystems`：https://help.aliyun.com/zh/ros/developer-reference/datasource-nas-filesystems
- `ALIYUN::NAS::FileSystem`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-nas-filesystem
- `ALIYUN::NAS::MountTarget`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-nas-mounttarget
- `ALIYUN::NAS::AccessGroup`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-nas-accessgroup
- `ALIYUN::NAS::AccessRule`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-nas-accessrule
- `ALIYUN::NAS::Fileset`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-nas-fileset
- `ALIYUN::NAS::DataFlow`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-nas-dataflow
- 官方 ROS 模板示例：https://github.com/aliyun/ros-templates/blob/master/resources/nas/nas.yml
