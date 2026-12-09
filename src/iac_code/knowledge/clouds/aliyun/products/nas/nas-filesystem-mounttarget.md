# NAS 文件系统与挂载点（ROS）

本页是 [文件存储 NAS 主参考](knowledge://clouds/aliyun/products/nas/nas.md) 的细节页，覆盖 `ALIYUN::NAS::FileSystem` 与 `ALIYUN::NAS::MountTarget` 的字段约束；权限组与权限规则、引用与模板生成通用规则见主参考。

## ALIYUN::NAS::FileSystem（文件系统）

必填属性：`ProtocolType`、`StorageType`（均为 String，创建后不可更新）。表中属性均位于该资源的 `Properties` 下。

| 属性 | 必填 | 约束与适用条件 |
| --- | --- | --- |
| `ProtocolType` | 是 | 通用型（`standard`）取 `NFS` 或 `SMB`，极速型（`extreme`）取 `NFS`，CPFS（`cpfs`）取 `cpfs` |
| `StorageType` | 是 | 通用型取 `Performance`（性能型）、`Capacity`（容量型）或 `Premium`（高级型），极速型取 `standard` 或 `advance`，CPFS 取 `advance_100` 或 `advance_200`。按地域及规格支持选择 |
| `FileSystemType` | 否 | 枚举 `standard`（默认）、`extreme`、`cpfs`；决定其他属性的有效性与必填性 |
| `ChargeType` | 否 | 枚举 `PayAsYouGo`（按量付费）、`Subscription`（包年包月） |
| `Duration` | 条件必填 | Integer，当 `ChargeType` 为 `Subscription` 时有效且必填，单位月；可用时长以官方 schema 为准 |
| `Capacity` | 条件必填 | Integer，当 `FileSystemType` 为 `extreme` 或 `cpfs` 时有效且必填，单位 GiB；取值范围随类型不同，以官方 schema 为准；允许更新 |
| `VpcId` / `VSwitchId` | 条件必填 | 同时指定可预配一个默认挂载点；当 `FileSystemType` 为 `cpfs` 时两者必填 |
| `Bandwidth` | 条件必填 | Integer，`FileSystemType` 为 `cpfs` 时必填。NAS API 和 ROS CDK 使用 MB/s，中文 ROS 属性表写作 Mbps。生成模板前核对目标地域的 CPFS 可购买规格和适用的 ROS schema |
| `EncryptType` | 否 | Integer，`0` 不加密，通用型和极速型可选 `1`（NAS 托管密钥）或 `2`（KMS 密钥）。KMS 的地域支持按目标环境确认 |
| `SnapshotId` | 否 | 从快照创建，仅支持极速型高级型（`StorageType: advance`）；新文件系统版本与快照源一致 |
| `ZoneId` | 条件必填 | 极速型与 CPFS 必填。通用型未指定时，系统按协议和存储类型选择可用区 |
| `Description` | 否 | 2~128 个字符，以英文字母或汉字开头，不能以 `http://` 或 `https://` 开头 |
| `ResourceGroupId` | 否 | String，资源组 ID；允许更新 |
| `Tags` | 否 | List，每个文件系统最多 20 个标签；列表项完整路径为 `Properties.Tags[].Key`（String，必填，1~128 字符）与 `Properties.Tags[].Value`（String，可选，0~128 字符） |
| `DeletionForce` | 否 | Boolean，是否强制删除 |

要点：

- 除 `Capacity`、`Description`、`ResourceGroupId`、`Tags`、`DeletionForce` 允许更新外，其余属性创建后不可更新（以官方 schema 为准）。
- 同时指定 `VpcId` 和 `VSwitchId` 会在创建文件系统时预配默认挂载点；模板中已显式声明 `ALIYUN::NAS::MountTarget` 时，先确认是否真的需要这处默认挂载点，避免重复接入路径。通用型只需独立挂载点时，可在 `FileSystem` 省略这两个可选属性。CPFS 创建时仍须提供二者。
- 可引用输出：`Fn::GetAtt` 支持 `FileSystemId`。

## ALIYUN::NAS::MountTarget（挂载点）

挂载点把文件系统与权限组关联到网络：`Properties.FileSystemId` 指向文件系统，`Properties.AccessGroupName` 绑定权限组，`Properties.VpcId` + `Properties.VSwitchId` 决定客户端所在网络。

| 属性 | 必填 | 约束与适用条件 |
| --- | --- | --- |
| `FileSystemId` | 是 | 目标文件系统 ID；同栈用 `Fn::GetAtt [<文件系统逻辑ID>, FileSystemId]`，已有文件系统经参数 `Ref` 传入；创建后不可更新 |
| `AccessGroupName` | 是 | 权限组名称；同栈用 `Fn::GetAtt [<权限组逻辑ID>, AccessGroupName]`，既有组经参数 `Ref` 传入；允许更新（可换绑权限组） |
| `NetworkType` | 是 | 枚举 `Vpc`（专有网络）、`Classic`（经典网络）；创建后不可更新。自 2022-11-21 起通用型 NAS 不支持新建经典网络挂载点，新建场景应选 `Vpc` |
| `VpcId` | 否 | VPC 网络 ID；schema 标为可选，`NetworkType` 为 `Vpc` 时须提供与客户端匹配的现有 VPC，属场景条件必填 |
| `VSwitchId` | 否 | 交换机 ID，须属于同一 `VpcId`；schema 标为可选，VPC 挂载场景条件必填。交换机所在可用区决定挂载点位置并影响客户端可达路径 |
| `Status` | 否 | 挂载点状态，枚举 `Active`、`Inactive`；允许更新 |
| `EnableIpv6` | 否 | Boolean，是否创建 IPv6 挂载点。仅中国内地极速型 NAS 支持，且文件系统须已启用 IPv6。创建后不可更新 |
| `SecurityGroupId` | 否 | 安全组 ID；创建后不可更新 |

要点：

- VPC 场景固定用 `NetworkType: Vpc`，`VpcId` 与 `VSwitchId` 必须相互匹配且与客户端网络一致；权限组须为 `Vpc` 类型（见主参考）。可用区支持范围需在目标地域确认。
- 可引用输出：`Fn::GetAtt` 支持 `MountTargetDomain`（挂载域名）。
- 挂载域名交给客户端后，还需确认网络可达、安装对应协议客户端（NFS/SMB）并满足权限规则；官方建议挂载点状态为 `Active` 后再执行客户端挂载。模板生成、部署成功与客户端已挂载是不同阶段，离线校验不验证运行时挂载。

## 官方来源

- ALIYUN::NAS::FileSystem：https://help.aliyun.com/zh/ros/developer-reference/aliyun-nas-filesystem
- ALIYUN::NAS::MountTarget：https://help.aliyun.com/zh/ros/developer-reference/aliyun-nas-mounttarget
- 经典网络挂载点限制（2022-11-21 起通用型不支持新建）：https://help.aliyun.com/zh/nas/user-guide/usage-notes
- 挂载点状态为 Active 后再挂载（CreateMountTarget 说明）：https://help.aliyun.com/zh/nas/developer-reference/api-nas-2017-06-26-createmounttarget
- 规格、可用区与吞吐量单位（CreateFileSystem）：https://help.aliyun.com/zh/nas/developer-reference/api-nas-2017-06-26-createfilesystem
- ROS CDK 文件系统属性（吞吐量单位与通用型存储规格）：https://cdk.alibabacloud.com/csharp/ROS-CDK-nas/Structs/FileSystemProps/
