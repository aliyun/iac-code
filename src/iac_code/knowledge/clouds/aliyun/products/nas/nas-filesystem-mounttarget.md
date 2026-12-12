# 规划 NAS 文件系统与挂载点

本页覆盖 `ALIYUN::NAS::FileSystem`、`ALIYUN::NAS::MountTarget` 与 `DATASOURCE::NAS::Zones` 的选型、依赖与条件，返回[文件存储 NAS 主参考](knowledge://clouds/aliyun/products/nas/nas.md)。客户端授权见[配置 NAS 客户端访问权限](knowledge://clouds/aliyun/products/nas/nas-access-control.md)。

## 何时采用

- 需要新的共享存储、切换文件系统类型或由 ROS 接管存储生命周期时，创建 `ALIYUN::NAS::FileSystem`。
- 文件系统已存在但缺少网络入口，或要为既有文件系统换绑权限组时，创建或更新 `ALIYUN::NAS::MountTarget`，不重建存储。
- 只需在已有文件系统下做目录级管理、不改变网络与授权时，改用[管理 NAS 文件集](knowledge://clouds/aliyun/products/nas/nas-fileset.md)。
- 只查询地域与可用区支持、不创建云资源时，使用 `DATASOURCE::NAS::Zones`。

## 可用区查询

- `DATASOURCE::NAS::Zones` 查询目标地域可创建指定类型 NAS 文件系统的可用区。`FileSystemType` 可选，默认 `all`；常见示例包括 `standard`（通用型）与 `extreme`（极速型），完整取值和含义以[官方数据源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-nas-zones#concept-469e4ff)为准。
- `RefreshOptions` 可选，常见取值为 `Always` 或 `Never`，决定栈更新时是否刷新数据源。
- 可用输出为 `ZoneIds` 与 `Zones`。后续 `FileSystem` 的 `ZoneId` 应来自实际可创建该类型的可用区，并与客户端网络规划一致。

## 文件系统能力与条件

- `ProtocolType` 与 `StorageType` 必填且创建后不可更新，直接决定客户端协议、性能层级和计费。常见组合：通用型 `standard` 使用 `NFS` 或 `SMB`，可选 `Performance`、`Capacity`、`Premium`；极速型 `extreme` 使用 `NFS`，可选 `standard` 或 `advance`；CPFS `cpfs` 使用 `cpfs` 协议，可选 `advance_100` 或 `advance_200`。地域与规格支持不同，完整枚举以[ROS FileSystem schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-nas-filesystem)和[CreateFileSystem](https://help.aliyun.com/zh/nas/developer-reference/api-nas-2017-06-26-createfilesystem)为准。
- `FileSystemType` 可选，常见取值为 `standard`、`extreme`、`cpfs`。它决定其他字段是否有效或必填，不能把通用型参数直接用于极速型或 CPFS。
- `ChargeType` 可选 `PayAsYouGo` 或 `Subscription`；选择 `Subscription` 时 `Duration` 变为必填 Integer，单位为月，可用时长以官方 schema 为准。
- `FileSystemType` 为 `extreme` 或 `cpfs` 时，`Capacity` 有效且必填，单位 GiB，取值范围随类型和地域变化。`cpfs` 还必填 `Bandwidth`；NAS API 与 ROS CDK 使用 MB/s，中文 ROS 属性表写作 Mbps，生成配置前核对目标 schema 与可购规格。
- `ZoneId` 在极速型与 CPFS 场景必填；通用型未指定时由系统按协议和存储类型选择可用区。业务有可用区亲和要求时应显式选择 Zones 查询到的可用区。
- `VpcId` 与 `VSwitchId` 同时指定会预配一个默认挂载点。显式声明 `MountTarget` 时先确认是否需要默认入口；通用型只需要独立挂载点时可以省略这两个可选字段。CPFS 场景二者必填。
- `EncryptType` 为 Integer：`0` 表示不加密；通用型和极速型可选 `1`（NAS 托管密钥）或 `2`（KMS 密钥），KMS 地域支持需按目标环境确认。`SnapshotId` 仅支持极速型高级型从快照创建，新文件系统版本须与快照源一致。
- `Description` 为 2~128 个字符，以英文字母或汉字开头，不能以 `http://` 或 `https://` 开头。每个文件系统最多 20 个 `Tags`，列表项路径为 `Properties.Tags[].Key`（必填，1~128 字符）与 `Properties.Tags[].Value`（可选，0~128 字符）。
- `Capacity`、`Description`、`ResourceGroupId`、`Tags`、`DeletionForce` 允许更新；其余多数身份与规格字段创建后不可更新，以官方 schema 为准。可引用输出为 `FileSystemId`。

## 挂载点网络与依赖

- `MountTarget` 必填 `FileSystemId`、`NetworkType`、`AccessGroupName`。同栈文件系统用 `Fn::GetAtt` 取 `FileSystemId`；已有文件系统经参数传入。权限组同理：同栈组取 `AccessGroupName`，既有组传入名称。
- `VpcId` 与 `VSwitchId` 在 schema 中可选，但 `NetworkType` 为 `Vpc` 时属于场景条件必填。交换机必须属于同一 VPC，并与客户端网络可达；交换机所在可用区会影响挂载点位置。
- `NetworkType` 取 `Vpc` 或 `Classic`，创建后不可更新。自 2022-11-21 起通用型 NAS 不支持新建经典网络挂载点，新建场景应选 `Vpc`，`Classic` 仅适用于存量兼容场景（[使用限制](https://help.aliyun.com/zh/nas/user-guide/usage-notes)）。
- `AccessGroupName` 允许更新，可用于换绑权限组；换组后客户端授权按新组内规则生效。权限组类型须与挂载点网络类型一致。
- `Status` 可选 `Active` 或 `Inactive`，允许更新；官方建议挂载点状态为 `Active` 后再执行客户端挂载（[CreateMountTarget](https://help.aliyun.com/zh/nas/developer-reference/api-nas-2017-06-26-createmounttarget)）。`EnableIpv6` 仅中国内地极速型 NAS 支持，且文件系统须已启用 IPv6；`SecurityGroupId` 创建后不可更新。
- 可引用输出为 `MountTargetDomain`。域名只代表入口创建；客户端还须网络可达、安装 NFS/SMB 客户端并满足权限规则，实际挂载应在运行环境确认。

## 复用与易错边界

- 已有文件系统：用无默认值参数传入 `FileSystemId`，避免为新增挂载点重建存储。已有 VPC 与交换机仍经参数传入，不由 NAS 资源创建；需要其存储类型、协议、可用区等属性时用 `DATASOURCE::NAS::FileSystem` 查询，见[查询既有 NAS 文件系统信息](knowledge://clouds/aliyun/products/nas/nas-filesystem-lookup.md)。
- 同栈文件系统：`MountTarget` 用 `Fn::GetAtt` 取 `FileSystemId` 建立依赖；既有网络与权限组可用参数复用。
- 易错点：极速型或 CPFS 漏掉容量、带宽、可用区或网络字段；`VSwitchId` 不属于 `VpcId`；权限组网络类型与挂载点不一致；通用型同时预配默认挂载点和显式挂载点；把部署成功等同于客户端挂载成功。

## 官方依据

- [ALIYUN::NAS::FileSystem](https://help.aliyun.com/zh/ros/developer-reference/aliyun-nas-filesystem)
- [ALIYUN::NAS::MountTarget](https://help.aliyun.com/zh/ros/developer-reference/aliyun-nas-mounttarget)
- [DATASOURCE::NAS::Zones](https://help.aliyun.com/zh/ros/developer-reference/datasource-nas-zones#concept-469e4ff)
- [CreateFileSystem 规格、可用区与吞吐量单位](https://help.aliyun.com/zh/nas/developer-reference/api-nas-2017-06-26-createfilesystem)
- [经典网络挂载点限制](https://help.aliyun.com/zh/nas/user-guide/usage-notes)
- [CreateMountTarget 状态说明](https://help.aliyun.com/zh/nas/developer-reference/api-nas-2017-06-26-createmounttarget)
- [ROS CDK FileSystemProps](https://cdk.alibabacloud.com/csharp/ROS-CDK-nas/Structs/FileSystemProps/)
