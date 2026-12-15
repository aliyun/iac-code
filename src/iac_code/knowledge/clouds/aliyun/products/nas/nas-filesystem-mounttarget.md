# NAS 文件系统与挂载点（ROS）

本页是 [文件存储 NAS 主参考](knowledge://clouds/aliyun/products/nas/nas.md) 的专题，覆盖 `ALIYUN::NAS::FileSystem` 与 `ALIYUN::NAS::MountTarget` 的字段约束、依赖关系与易错边界。适用于新建文件系统、配置挂载网络或复用已有资源。

## 何时采用

- 需要新建 NAS 文件系统，或为已有文件系统新增挂载点。
- 需要把文件系统、权限组与 VPC 网络关联，供 ECS、容器等客户端共享访问。
- 需要在创建前判断类型、协议、存储类型、计费与可用区支持。

依赖关系：先有文件系统，再创建挂载点；挂载点通过 `FileSystemId` 引用文件系统，通过 `AccessGroupName` 绑定权限组，通过 `VpcId` 与 `VSwitchId` 落到目标网络。同栈引用用 `Fn::GetAtt`，栈外已有资源用无默认值的 String 参数 `Ref` 传入。

## 文件系统字段要点

以下属性均位于 `ALIYUN::NAS::FileSystem` 的 `Properties` 下：

- `ProtocolType`：必填 String，创建后不可更新；通用型（`standard`）取 `NFS` 或 `SMB`，按客户端协议选择。
- `StorageType`：必填 String，创建后不可更新；通用型取 `Performance`（性能型）或 `Capacity`（容量型），按工作负载与地域支持选择。
- `FileSystemType`：可选 String，枚举 `standard`（默认）、`extreme`、`cpfs`；决定其他属性的有效性与必填性。
- `ChargeType`：可选 String，枚举 `PayAsYouGo`（按量付费）、`Subscription`（包年包月）。
- `Duration`：条件必填 Integer，当 `ChargeType` 为 `Subscription` 时有效且必填，单位月；可用时长以官方 schema 为准。
- `Capacity`：条件必填 Integer，当 `FileSystemType` 为 `extreme` 或 `cpfs` 时有效且必填，单位 GB；取值范围随类型不同，以官方 schema 为准；允许更新。
- `VpcId` 与 `VSwitchId`：同时指定可预配一个默认挂载点；当 `FileSystemType` 为 `cpfs` 时两者必填。
- `Bandwidth`：条件必填 Integer，当 `FileSystemType` 为 `cpfs` 时必填，单位 Mbps，取值由 `Capacity` 确定。
- `EncryptType`：可选 Integer，落盘加密类型；仅 `FileSystemType` 为 `standard` 或 `extreme` 时有效；具体取值以官方 schema 为准。
- `SnapshotId`：可选 String，从快照创建，目前仅支持极速型；新文件系统版本需与快照源一致。
- `ZoneId`：可选 String，可用区 ID；存储类型可用性随可用区/地域变化，极速型与 CPFS 需结合目标地域的可用区支持确认后再选值。
- `Description`：可选 String，2~128 个字符，以英文字母或汉字开头，用于标注用途。
- `Tags`：可选 List，每个文件系统最多 20 个标签；列表项完整路径为 `Properties.Tags[].Key`（String，必填，1~128 字符）与 `Properties.Tags[].Value`（String，可选，0~128 字符）。
- `DeletionForce`：可选 Boolean，是否强制删除。
- `ResourceGroupId`：可选 String，资源组 ID，允许更新。

可引用输出：`Fn::GetAtt` 支持 `FileSystemId`。

## 挂载点字段要点

以下属性均位于 `ALIYUN::NAS::MountTarget` 的 `Properties` 下：

- `FileSystemId`：必填 String，目标文件系统 ID；同栈用 `Fn::GetAtt [<文件系统逻辑ID>, FileSystemId]`，已有文件系统经参数 `Ref` 传入；创建后不可更新。
- `AccessGroupName`：必填 String，权限组名称；同栈用 `Fn::GetAtt [<权限组逻辑ID>, AccessGroupName]`，既有组经参数 `Ref` 传入；允许更新（可换绑权限组）。
- `NetworkType`：必填 String，枚举 `Vpc`（专有网络）、`Classic`（经典网络）；创建后不可更新。自 2022-11-21 起通用型 NAS 不支持新建经典网络挂载点，新建场景应选 `Vpc`。
- `VpcId`：可选 String，VPC 网络 ID；schema 标为可选，`NetworkType` 为 `Vpc` 时须提供与客户端匹配的现有 VPC，属场景条件必填。
- `VSwitchId`：可选 String，交换机 ID，须属于同一 `VpcId`；schema 标为可选，VPC 挂载场景条件必填。交换机所在可用区决定挂载点位置并影响客户端可达路径。
- `Status`：可选 String，挂载点状态，枚举 `Active`、`Inactive`；允许更新。
- `EnableIpv6`：可选 Boolean，是否创建 IPv6 挂载点；仅中国内地地域的极速型 NAS 支持，且文件系统须已启用 IPv6。创建后不可更新。
- `SecurityGroupId`：可选 String，安全组 ID；创建后不可更新。

可引用输出：`Fn::GetAtt` 支持 `MountTargetDomain`（挂载域名）。

## 局部示例

以下为最小局部片段；既有网络与权限组经参数传入，同栈资源可改用 `Fn::GetAtt`。

```yaml
Resources:
  <挂载点逻辑ID>:
    Type: ALIYUN::NAS::MountTarget
    Properties:
      FileSystemId: {Fn::GetAtt: [<文件系统逻辑ID>, FileSystemId]}
      AccessGroupName: {Ref: <权限组名参数>}
      NetworkType: Vpc
      VpcId: {Ref: <VPC参数>}
      VSwitchId: {Ref: <交换机参数>}
```

## 易错边界

- 极速型（`extreme`）与 CPFS（`cpfs`）的 `ProtocolType`、`StorageType` 枚举与通用型不同，本页未逐项收录；使用这两类时先查询官方 ROS Schema 确认必填属性与取值，不得沿用通用型组合。
- 除 `Capacity`、`Description`、`Tags`、`DeletionForce`、`ResourceGroupId` 允许更新外，其余文件系统属性创建后不可更新，以官方 schema 为准。
- 同时指定 `VpcId` 和 `VSwitchId` 会在创建文件系统时预配默认挂载点；模板中已显式声明 `MountTarget` 时，先确认是否需要这处默认挂载点，避免重复接入路径。仅在文件系统类型允许省略这两个属性时，可通过省略它们并单独声明 `MountTarget` 来避免预配。CPFS 创建时这两个属性仍是必填项，即使模板另有 `MountTarget` 也要保留。
- VPC 场景固定用 `NetworkType: Vpc`，`VpcId` 与 `VSwitchId` 必须相互匹配且与客户端网络一致；权限组须为 `Vpc` 类型。可用区支持范围需在目标地域确认。
- 挂载域名交给客户端后，还需确认网络可达、安装对应协议客户端（NFS/SMB）并满足权限规则；官方建议挂载点状态为 `Active` 后再执行客户端挂载。模板生成、部署成功与客户端已挂载是不同阶段，离线校验不验证运行时挂载。

## 官方来源

- `ALIYUN::NAS::FileSystem`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-nas-filesystem
- `ALIYUN::NAS::MountTarget`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-nas-mounttarget
- 经典网络挂载点限制（2022-11-21 起通用型不支持新建）：https://help.aliyun.com/zh/nas/user-guide/usage-notes
- 挂载点状态为 Active 后再挂载（CreateMountTarget）：https://help.aliyun.com/zh/nas/developer-reference/api-nas-2017-06-26-createmounttarget
