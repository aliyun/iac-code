# 文件存储 NAS

本页是阿里云文件存储 NAS 的 ROS 编排通用参考，读取路径为 `knowledge://clouds/aliyun/products/nas/nas.md`。适用于以 `ROSTemplateFormatVersion: 2015-09-01` 编写或离线校验涉及 NAS 的模板，覆盖 `ALIYUN::NAS::FileSystem`、`ALIYUN::NAS::MountTarget`、`ALIYUN::NAS::AccessGroup`、`ALIYUN::NAS::AccessRule` 四类资源，以通用型（`FileSystemType` 为 `standard`）NFS 文件系统与专有网络（VPC）挂载为主；极速型、CPFS 的必填属性与枚举不同，单列说明，勿沿用通用型参数。内容依据文末官方来源与离线模板证据。本页仅证明模板生成与离线校验，不代表库存、权限、部署或运行时健康已验证；模板生成成功与客户端实际挂载是两个阶段。

## 导航

- 资源关系与选型：见「资源关系与选型」
- 关键属性、枚举与返回属性：见「常用字段与条件约束」
- 逻辑 ID 保留与 Ref / Fn::GetAtt 规则：见「命名与引用规则」
- 最小变更与未确认字段处理：见「模板编写原则」
- 易错差异：见「易错差异」
- 交付前检查：见「必要校验」
- 出处：见「官方来源」

## 资源关系与选型

文件系统类型、协议、存储类型、挂载网络与访问权限是五个独立选择维度，应分别确定，不要互相沿用：

- `ALIYUN::NAS::FileSystem` 是文件系统本体，返回属性 `FileSystemId`。要求 `ProtocolType` 与 `StorageType`；通用型 `FileSystemType` 为 `standard`。同时指定 `VpcId` 和 `VSwitchId` 会预配默认挂载点；已显式声明独立 `MountTarget` 时，应检查是否真的还需要另一处默认挂载点，避免冗余接入路径。
- `ALIYUN::NAS::MountTarget` 是挂载点，通过 `Properties.FileSystemId` 挂接文件系统、通过 `Properties.AccessGroupName` 绑定权限组，把存储接入指定网络，返回属性 `MountTargetDomain` 即客户端使用的挂载域名。专有网络 `NetworkType` 取 `Vpc`，需提供相互匹配的现有 `VpcId` 与 `VSwitchId`。
- `ALIYUN::NAS::AccessGroup` 是权限组容器，必填 `AccessGroupType` 与 `AccessGroupName`，返回属性 `AccessGroupName`，可供 `AccessRule`、`MountTarget` 或输出引用。
- `ALIYUN::NAS::AccessRule` 是权限规则，通过 `Properties.AccessGroupName` 挂在目标权限组下，逐条定义客户端网段的访问权限，返回属性 `AccessRuleId`。
- `AccessGroup` 与 `AccessRule` 可面向既有存储独立声明与交付，同栈无须创建 `FileSystem` 或 `MountTarget`；权限组与文件系统的关联由 `MountTarget` 的 `AccessGroupName` 完成。
- 同栈子资源用 `Fn::GetAtt` 读取父资源的返回属性（如规则引用组的 `AccessGroupName`、挂载点引用文件系统的 `FileSystemId`）；既有 VPC、交换机、文件系统或权限组不在栈内重复创建，用无默认值的 `String` 参数传入并以 `Ref` 绑定。
- 挂载域名交给客户端后，还需确认网络可达、协议客户端与权限规则配合；模板生成与离线校验通过不等于客户端可挂载或部署成功。

## 常用字段与条件约束

下列字段均位于对应资源的 `Properties` 下，完整路径形如 `Resources.<逻辑ID>.Properties.<字段名>`；NAS 这四个资源的下列属性为平铺字段，无额外配置对象层级。不得凭字段名或 API/SDK 参数推断 ROS 层级与取值。

### 文件系统 ALIYUN::NAS::FileSystem

| 字段 | 必填性 | 说明 |
| --- | --- | --- |
| `ProtocolType` | 必填 | 通用型支持 `NFS`、`SMB`，按客户端协议、工作负载与地域支持选择。 |
| `StorageType` | 必填 | 通用型为 `Performance`（性能型）或 `Capacity`（容量型），按工作负载和地域支持选择。 |
| `FileSystemType` | 选型 | 通用型取 `standard`；极速型、CPFS 取值与必填属性不同，使用前逐项核对官方 ROS Schema。 |
| `ChargeType` | 可选 | 按量付费取 `PayAsYouGo`。 |
| `Description`、`Tags` | 可选 | 用于标注用途；仅在用户要求或确有需要时填写。 |
| `VpcId`、`VSwitchId` | 可选 | 同时指定时预配默认挂载点；已有独立 `MountTarget` 时先确认是否必要。 |

返回属性：`FileSystemId`，可被 `Fn::GetAtt` 读取，常用于挂载点绑定与模板输出。

### 挂载点 ALIYUN::NAS::MountTarget

| 字段 | 说明 |
| --- | --- |
| `FileSystemId` | 目标文件系统。同栈创建时用 `Fn::GetAtt` 读取 `FileSystem` 的 `FileSystemId`；既有文件系统由参数传入。 |
| `AccessGroupName` | 绑定的权限组名称，可 `Ref` 参数，或 `Fn::GetAtt` 引用同栈 `AccessGroup` 的返回属性 `AccessGroupName`；权限组类型应与网络类型匹配。 |
| `NetworkType` | 专有网络取 `Vpc`。 |
| `VpcId`、`VSwitchId` | `NetworkType` 为 `Vpc` 时提供相互匹配的既有 VPC 与交换机（交换机须属于该 VPC）。交换机归属特定可用区，挂载点的网络位置由所选交换机决定，应结合客户端所在网络与可用区选择；跨可用区访问需另行确认网络连通与产品支持。 |

返回属性：`MountTargetDomain`（挂载域名），常作为模板输出。

### 权限组 ALIYUN::NAS::AccessGroup

| 字段 | 必填性 | 说明 |
| --- | --- | --- |
| `AccessGroupType` | 必填 | 通用 VPC 场景选 `Vpc` 权限组，与 `Vpc` 网络挂载点匹配。 |
| `AccessGroupName` | 必填 | 权限组名称。 |
| `FileSystemType` | 未确认 | 需要显式声明适用文件系统类型时使用；显式声明时与目标文件系统的 `FileSystemType` 取值一致（通用型为 `standard`）。该字段的必填性、完整枚举与默认值未被本页离线资料覆盖，使用前以官方 ROS Schema 确认。 |

返回属性：`AccessGroupName`。

### 权限规则 ALIYUN::NAS::AccessRule

| 字段 | 说明 |
| --- | --- |
| `AccessGroupName` | 指向目标权限组。 |
| `SourceCidrIp` | 授权的 IPv4 客户端来源网段，应收窄到实际客户端网段。 |
| `RWAccessType` | `RDWR`（读写）或 `RDONLY`（只读）；只读需求显式写 `RDONLY`，不依赖默认值。 |
| `UserAccessType` | `no_squash`、`root_squash` 或 `all_squash`。 |
| `Priority` | 1 至 100 的整数。 |

返回属性：`AccessRuleId`。

权限语义：来源网段、读写模式、身份映射是三个独立控制项，应分别按需求显式设置，不能互相替代，不应默认给所有地址写权限。

- `no_squash`：所有用户保持身份。
- `root_squash`：root 映射为匿名用户，其余用户保持身份。
- `all_squash`：所有用户映射为匿名用户。

## 命名与引用规则

- 用户明确指定的资源逻辑 ID 必须逐字保留；`Ref` / `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用示例名称替代。禁止固化测试题 ID 不代表可以忽略当前用户的命名要求。
- 两个运算符的合法目标不同，不得合并或混用：`Ref` 可以引用已声明资源、已声明参数或支持的 ROS 伪参数；`Fn::GetAtt` 只能获取已声明资源的合法返回属性，参数与伪参数不能作为被取属性的资源。
- NAS 常用可引用返回属性：`FileSystem` 的 `FileSystemId`、`MountTarget` 的 `MountTargetDomain`、`AccessGroup` 的 `AccessGroupName`、`AccessRule` 的 `AccessRuleId`。
- 外部既有值（VPC、交换机、文件系统、权限组名称、客户端网段等）使用无默认值的 `String` 参数，通过 `Ref` 绑定。
- 参数的 `AssociationProperty` 用于控制台选择辅助：VPC ID 可用 `ALIYUN::ECS::VPC::VPCId`，交换机 ID 可用 `ALIYUN::VPC::VSwitch::VSwitchId`，普通名称/网段类用 `String`；它不改变参数类型与资源属性本身。
- 可选控制台辅助（仅在用户要求时使用）：交换机参数可用 `AssociationPropertyMetadata` 的 `VpcId` 以 `${VPC参数名}` 联动筛选；`Label`/`Description` 可用多语言对象（如 `zh-cn`、`en`）；`Metadata` 的 `ALIYUN::ROS::Interface.ParameterGroups` 可为参数分组。

最短局部示例（占位符，仅示意结构，非完整模板）：

```json
"<规则逻辑ID>": {
  "Type": "ALIYUN::NAS::AccessRule",
  "Properties": {
    "AccessGroupName": { "Fn::GetAtt": ["<权限组逻辑ID>", "AccessGroupName"] },
    "SourceCidrIp": { "Ref": "<网段参数名>" },
    "RWAccessType": "<RDWR|RDONLY>",
    "UserAccessType": "<no_squash|root_squash|all_squash>"
  }
}
```

```json
"<输出名>": { "Value": { "Fn::GetAtt": ["<挂载点逻辑ID>", "MountTargetDomain"] } }
```

## 模板编写原则

- 生成或修改业务模板时，仅补充用户要求、必填或条件必填的属性，不主动补齐可选默认值；常用可选能力（如 `Description`、`Tags`、预配默认挂载点、控制台辅助）按启用条件介绍，由用户决定是否使用。
- 查询顺序与重试：先读本页并按「导航」定位资源与字段；本页未覆盖、标注未确认或与需求冲突的字段，查询目标官方 ROS Schema（如 GetResourceType）或文末官方资源文档；在线检索不可用或重试仍失败时，以本页已验证的离线字段为准；仍无法确认的字段在交付说明中注明，不得凭推断填写。
- 资源类型约束只适用于本次涉及的资源，不据此删除既有非目标资源；用户指定的命名与未授权改动的部分必须保留。

## 易错差异

1. 属性名与枚举以 ROS Schema 为准：AccessRule 的读写属性是 `RWAccessType`（`RDWR`/`RDONLY`），用户映射属性是 `UserAccessType`（`no_squash`/`root_squash`/`all_squash`）。不要用 OpenAPI 参数名（如 `RWAccess`/`UserAccess`）或控制台展示值（如 `ReadOnly`/`RootSquash`）替代。
2. 通用型 `FileSystemType: standard` 不适用于极速型、CPFS；后者的必填字段与枚举须另行查询官方 Schema，勿沿用通用型参数。
3. `StorageType` 与 `ProtocolType` 的支持情况随地域/可用区变化，选型前按目标地域确认，不要假设所有地域支持同一组组合。
4. `FileSystem` 的 `VpcId`+`VSwitchId` 会预配默认挂载点，与独立 `MountTarget` 可能重复；显式声明挂载点时不要顺手在 `FileSystem` 上配置 `VpcId`/`VSwitchId`，除非确实需要默认挂载点。
5. `AccessGroupType`（权限组）与 `NetworkType`（挂载点）都可取 `Vpc`，但分属不同资源，不能混用或互相替代；`Vpc` 网络挂载点要求 `VpcId` 与 `VSwitchId` 匹配，权限组类型也须与网络类型匹配。
6. 取得 `MountTargetDomain` 不等于客户端可挂载：还需网络可达、协议客户端与权限规则配合；离线校验通过也不代表部署或运行时健康。

## 必要校验

- 模板为合法 JSON，`ROSTemplateFormatVersion` 为 `2015-09-01`，交付前做本地语法与结构检查。
- 资源类型拼写正确：`ALIYUN::NAS::FileSystem` / `ALIYUN::NAS::MountTarget` / `ALIYUN::NAS::AccessGroup` / `ALIYUN::NAS::AccessRule`。
- 必填属性齐全：FileSystem 的 `ProtocolType`、`StorageType`；AccessGroup 的 `AccessGroupType`、`AccessGroupName`。
- 枚举取值合法（如 `ProtocolType`、`StorageType`、`NetworkType`、`RWAccessType`、`UserAccessType`）；`Priority` 为 1 至 100 的整数；`SourceCidrIp` 为合法 IPv4 网段。
- `Ref` 目标为已声明资源、参数或支持的伪参数；`Fn::GetAtt` 目标为已声明资源，且属性在其返回属性之列（`FileSystemId`、`MountTargetDomain`、`AccessGroupName`、`AccessRuleId`）。
- 逻辑 ID 与用户指定逐字一致；仅补充必需属性，未主动添加可选默认值；外部输入使用无默认值参数绑定。
- 任务仅要求生成模板时：不调用云 API、不部署、不查询库存；本页证据范围仅为模板生成与离线校验。

## 官方来源

- ALIYUN::NAS::FileSystem：https://help.aliyun.com/zh/ros/developer-reference/aliyun-nas-filesystem
- ALIYUN::NAS::MountTarget：https://help.aliyun.com/zh/ros/developer-reference/aliyun-nas-mounttarget
- ALIYUN::NAS::AccessGroup：https://help.aliyun.com/zh/ros/developer-reference/aliyun-nas-accessgroup
- ALIYUN::NAS::AccessRule：https://help.aliyun.com/zh/ros/developer-reference/aliyun-nas-accessrule
- 官方模板示例：https://github.com/aliyun/ros-templates/blob/master/resources/nas/nas.yml

未覆盖字段或版本差异（含 `AccessGroup.FileSystemType` 的必填性与完整枚举、`Tags` 子项结构、极速型/CPFS 字段）：以目标地域对应的官方 ROS Schema 与上述文档为准，生成前查询确认，无法确认时明确说明。