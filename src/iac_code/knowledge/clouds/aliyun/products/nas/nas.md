# 文件存储 NAS

文件存储 NAS（Apsara File Storage NAS）为多台客户端提供共享文件存储。用 ROS 编排 NAS 时，把五件事分开决策：文件系统类型（通用型 `standard`、极速型 `extreme`、文件存储 CPFS `cpfs`）、协议（如 `NFS`/`SMB`）、存储类型（如 `Performance`/`Capacity`）、挂载网络（VPC 与交换机）、访问权限（权限组与权限规则）。本页给出四类资源的关联关系、权限组与权限规则的字段约束和最小用法；`ALIYUN::NAS::FileSystem` 与 `ALIYUN::NAS::MountTarget` 的完整字段表见 [NAS 文件系统与挂载点](knowledge://clouds/aliyun/products/nas/nas-filesystem-mounttarget.md)。

本页同时收录 `ALIYUN::NAS::Fileset`（文件集）：在已有文件系统下创建目录级管理单元；其字段约束、与 `FileSystem`/`MountTarget` 的引用关系及完整 ROS JSON 示例见下文 `ALIYUN::NAS::Fileset` 小节。

## 资源关系与选型

- `ALIYUN::NAS::FileSystem`：文件系统本体，决定类型、协议、存储类型与计费；返回属性 `FileSystemId`。
- `ALIYUN::NAS::AccessGroup`：权限规则的容器；返回属性 `AccessGroupName`。
- `ALIYUN::NAS::AccessRule`：权限组内的客户端规则，`Properties.AccessGroupName` 指向目标组，逐条控制来源网段、读写与用户映射；返回属性 `AccessRuleId`。
- `ALIYUN::NAS::MountTarget`：挂载点，`Properties.FileSystemId` 指向文件系统、`Properties.AccessGroupName` 绑定权限组、`Properties.VpcId` 与 `Properties.VSwitchId` 指向既有 VPC 与交换机；返回属性 `MountTargetDomain`（挂载域名）。
- `ALIYUN::NAS::Fileset`：已有文件系统下的文件集（目录管理单元），`Properties.FileSystemId` 指向目标文件系统、`Properties.FileSystemPath` 指定文件集绝对路径、`Properties.Description` 为可选描述；返回属性 `FsetId`、`FileSystemId`、`FileSystemPath`。它不替代挂载点，客户端仍经 `MountTarget` 的挂载域名访问，字段约束与完整示例见下文 `ALIYUN::NAS::Fileset` 小节。
- 关联链：`MountTarget` 的 `Properties.FileSystemId` 指向文件系统；`MountTarget` 与 `AccessRule` 的 `Properties.AccessGroupName` 指向同一个权限组名称；客户端拿到的挂载域名由挂载点返回，访问是否放行由该权限组内的规则决定。
- Fileset 与 FileSystem、MountTarget 的引用关系：`Fileset` 的 `Properties.FileSystemId` 指向文件系统——同栈用 `Fn::GetAtt [<文件系统逻辑ID>, FileSystemId]`，已有文件系统经无默认值的 String 参数 `Ref` 传入；Fileset 不声明网络或权限组属性，客户端网络接入与访问放行仍由 `MountTarget` 与权限组/规则承担，创建 Fileset 不替代挂载点，也不改变既有挂载关系。
- 新建完整链路时按 FileSystem → AccessGroup → AccessRule → MountTarget 组织依赖；同栈子资源用 `Fn::GetAtt` 取父资源的返回属性（挂载点取文件系统的 `FileSystemId`，规则与挂载点取权限组的 `AccessGroupName`）。已有文件系统、VPC、交换机或权限组声明为无默认值的 String 参数经 `Ref` 传入，不重复创建对应资源。
- 网络与可用区：专有网络挂载点 `NetworkType` 取 `Vpc`，`VSwitchId` 必须属于同一 `VpcId`；交换机决定挂载点所在可用区与网段，应与客户端网络可达。权限组类型须与挂载网络匹配，VPC 场景选 `Vpc` 权限组。存储类型与挂载点的可用区支持范围随地域变化，需在目标地域确认。
- `FileSystem` 同时指定 `Properties.VpcId` 与 `Properties.VSwitchId` 会在创建文件系统时预配一个默认挂载点；模板已显式声明独立 `ALIYUN::NAS::MountTarget` 时，先确认是否真的需要这处默认挂载点，避免重复接入路径。只建独立挂载点时，不在 `FileSystem` 中写这两个属性。
- 给已有文件系统新增或收紧客户端访问时，只声明 `AccessGroup` 与 `AccessRule`（必要时加 `MountTarget`），无须新建 `FileSystem`。这是该场景的交付边界，不是 NAS 产品限制。
- 在已有文件系统下创建文件集时，只声明 `ALIYUN::NAS::Fileset`，文件系统 ID、路径与描述经参数传入，无须新建 `FileSystem` 或 `MountTarget`。这是该场景的交付边界，不是 NAS 产品限制。
- 极速型与 CPFS 的必填属性和枚举与通用型不同，不得沿用通用型参数；条件必填与差异见 [NAS 文件系统与挂载点](knowledge://clouds/aliyun/products/nas/nas-filesystem-mounttarget.md)，未核实字段使用前查询目标官方 ROS Schema。

## 引用与模板生成通用规则

- 用户明确指定的资源逻辑 ID 必须逐字保留；`Ref` / `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用示例名称替代。用户指定的命名及未授权改动的部分一律保留。
- `Ref` 可以引用已声明资源、已声明参数或支持的 ROS 伪参数（如 `ALIYUN::Region`、`ALIYUN::StackId`）。
- `Fn::GetAtt` 只能获取已声明资源的合法返回属性；参数和伪参数不能作为被取属性的对象。两个运算符的合法目标集合不同，不得混用；各资源可引用的属性见下文各节的返回值。
- 生成或修改业务模板时，仅补充用户要求、必填或条件必填的属性，不主动补齐可选默认值；需求用文字明确指定的模式、版本或规格要落实到对应 ROS 属性，即使等于服务默认值也显式写入。本页介绍的可选能力（如 `Description`、`Tags`、默认挂载点预配）仅在需求启用时写入。
- 参数元数据 `AssociationProperty` / `AssociationPropertyMetadata` 位于 `Parameters` 下对应参数的定义内，不写入资源层；只按需求指定的字段和值填写，不自行扩展，也不得凭字段名或 API/SDK 参数名推断 ROS 属性层级。
- 需求明确要求为环境值声明 `Conditions` 时，即使没有任何资源或输出引用这些条件，也逐项写入 `Conditions` 段，并按需求指定的函数与操作数顺序核对每个条件表达式；需求未要求时不自行添加条件。
- 字段查阅顺序：先查本页对应资源小节，再沿文中 `knowledge://` 链接读取细节页，确认字段的适用条件后再填值；未覆盖或存疑的字段（极速型/CPFS 枚举、地域相关可选项、版本差异等）再查对应官方 ROS 资源文档（见文末来源），仍不能确认时查询目标官方 ROS Schema；任务必需但始终无法确认的字段，在交付说明中写明未确认，不臆造取值。填值完成后按“校验与易错点”一节的清单逐项核对，再交付模板。
- 元数据与文档查询的临时故障重试：查询官方 ROS Schema 的元数据工具（如 `GetResourceType`）返回“临时不可用”，或抓取官方文档出现域名解析失败等临时网络故障时，稍候原样重试同一查询一次；仍失败则按上一条顺序改用官方资源文档、任务随附的离线官方资料与本页已核实字段，并在交付说明中报告该临时失败与未确认字段。不得把临时故障当成资源、API 或字段不受支持，也不得凭记忆补造未核实的字段或输出属性。

## ALIYUN::NAS::AccessGroup（权限组）

表中属性均位于该资源的 `Properties` 下。

| 属性 | 必填 | 类型 | 约束与适用条件 |
| --- | --- | --- | --- |
| `AccessGroupName` | 是 | String | 以大小写字母、数字或中横线开头，3~64 个字符；创建后不可更新 |
| `AccessGroupType` | 是 | String | 枚举 `Vpc`、`Classic`；须与挂载点网络类型一致，VPC 内客户端选 `Vpc`（`Classic` 为存量场景）；创建后不可更新 |
| `Description` | 否 | String | 默认与名称相同；允许更新 |
| `FileSystemType` | 否 | String | 枚举 `standard`（默认，通用型）、`extreme`（极速型）、`cpfs`（CPFS）；须与权限组要服务的文件系统类型一致；创建后不可更新 |

要点：

- 通用型 NFS/SMB 场景取 `FileSystemType: standard`。它虽有默认值，但需求明确要求显式指定文件系统类型时，即使等于默认值也要写入 `Properties`。
- `AccessGroupName` 的字符约束作用于最终取值；名称来自参数时用 `Ref` 绑定，由输入满足约束。
- 可引用输出：`Fn::GetAtt` 仅支持 `AccessGroupName`（权限组名称）。同栈的挂载点或规则用它引用组名；既有权限组用无默认值的 String 参数经 `Ref` 传入，无需重复创建组资源。

## ALIYUN::NAS::AccessRule（权限规则）

表中属性均位于该资源的 `Properties` 下。

| 属性 | 必填 | 类型 | 约束与适用条件 |
| --- | --- | --- | --- |
| `AccessGroupName` | 是 | String | 目标权限组名称；创建后不可更新 |
| `SourceCidrIp` | 否 | String | 授权来源 IPv4 地址或 CIDR 网段，格式须为单一 IP 地址或 CIDR 网段；`Classic` 权限组只支持单一 IP 地址，不支持网段（VPC 权限组可用 CIDR）；允许更新。schema 标为可选，但放行 IPv4 客户端的场景应显式给出来源网段，按实际客户端网段收敛 |
| `Ipv6SourceCidrIp` | 否 | String | 源端 IPv6 CIDR 网段，支持 CIDR 格式与 IPv6 地址范围；仅中国内地各地域的极速型 NAS 支持，且文件系统须已开启 IPv6；只支持 VPC 网络，与 IPv4 来源互斥，不能同时填写；允许更新 |
| `RWAccessType` | 否 | String | 枚举 `RDWR`（读写，默认）、`RDONLY`（只读）；允许更新 |
| `UserAccessType` | 否 | String | 枚举 `no_squash`（默认，不映射）、`root_squash`（仅 root 映射为匿名用户，其余用户保持身份）、`all_squash`（所有用户映射为匿名用户）；允许更新 |
| `Priority` | 否 | Integer | 1~100，默认 1，1 为最高优先级；允许更新 |
| `FileSystemType` | 否 | String | 枚举 `standard`（默认）、`extreme`；应与所属权限组的文件系统类型一致；允许更新 |

要点：

- 同栈引用权限组用 `Fn::GetAtt [<权限组逻辑ID>, AccessGroupName]`；组在栈外时用 `Ref <参数名>` 传入名称。
- 来源网段、读写模式、用户映射是三个独立控制项，分别按需设置，互不替代；不要默认给所有地址写权限，也不要把 `RDONLY` 与 `root_squash` 当成同一个开关。
- `Priority` 是 Integer，不是字符串，取值必须落在 1~100，默认 1；数值越小优先级越高，1 为最高优先级；同一授权对象匹配到多条规则时，高优先级规则生效（排序语义出自官方 CreateAccessRule 说明，见文末来源）。
- 规则的 `FileSystemType` 枚举（`standard`/`extreme`）与权限组（含 `cpfs`）不同，勿把组的枚举沿用到规则。
- 可引用输出：`Fn::GetAtt` 仅支持 `AccessRuleId`（规则序号）。

### 最小使用场景：为已有文件系统授权客户端

文件系统与网络已存在，只需新建一个 `Vpc` 权限组和一条规则时：仅声明这两个资源；外部输入（组名、客户端网段）声明为无默认值的 String 参数并用 `Ref` 绑定；规则经 `Fn::GetAtt` 挂到同栈组上。最短局部结构示例（尖括号为占位符，逻辑 ID、参数名与取值以用户指定为准）：

```yaml
Resources:
  <权限组逻辑ID>:
    Type: ALIYUN::NAS::AccessGroup
    Properties:
      AccessGroupName: {Ref: <组名参数>}
      AccessGroupType: Vpc
      FileSystemType: standard   # 仅在需求明确要求显式声明时保留
  <权限规则逻辑ID>:
    Type: ALIYUN::NAS::AccessRule
    Properties:
      AccessGroupName:
        Fn::GetAtt: [<权限组逻辑ID>, AccessGroupName]
      SourceCidrIp: {Ref: <客户端网段参数>}
      RWAccessType: <RDWR 或 RDONLY>
      UserAccessType: <no_squash / root_squash / all_squash>
      Priority: <1~100 的整数>
Outputs:
  <输出名>:
    Value:
      Fn::GetAtt: [<权限组逻辑ID>, AccessGroupName]
  <另一输出名>:
    Value:
      Fn::GetAtt: [<权限规则逻辑ID>, AccessRuleId]
```

- `RWAccessType`、`UserAccessType`、`Priority` 只在需求明确要求时写入；需求未要求的可选项不主动补齐。
- 需要输出时用 `Fn::GetAtt` 取 `AccessGroupName` 与 `AccessRuleId`；这两个属性分别是两个资源唯一的合法 GetAtt 目标。
- 该场景不新建 `FileSystem` 或 `MountTarget`；若还要交付挂载点，按 `ALIYUN::NAS::MountTarget` 小节与细节页补充并核对网络参数。

## ALIYUN::NAS::FileSystem（文件系统）

- 必填 `Properties.ProtocolType`、`Properties.StorageType`（均不可更新）；通用型（`FileSystemType: standard`）按客户端协议与工作负载、地域支持选择 `NFS`/`SMB` 与 `Performance`/`Capacity`。
- `Properties.FileSystemType` 取 `standard`/`extreme`/`cpfs`，决定其他属性的有效性与必填性；`Properties.ChargeType` 取 `PayAsYouGo`（按量付费）或 `Subscription`（包年包月，此时 `Duration` 必填）；`Description`、`Tags` 可用于标注用途。
- 同时指定 `Properties.VpcId` 和 `Properties.VSwitchId` 会预配默认挂载点，注意与显式 `MountTarget` 的重复。
- 可引用输出：`Fn::GetAtt` 支持 `FileSystemId`。
- 条件必填（`Subscription` 时的 `Duration`、`extreme`/`cpfs` 时的 `Capacity`、`cpfs` 时的 `VpcId`/`VSwitchId`/`Bandwidth`）、极速型与 CPFS 差异、标签列表项路径与可更新性见 [NAS 文件系统与挂载点](knowledge://clouds/aliyun/products/nas/nas-filesystem-mounttarget.md)。
- 在已有文件系统下按目录粒度创建文件集见下文 `ALIYUN::NAS::Fileset` 小节；Fileset 经 `FileSystemId` 依附于文件系统，不改变文件系统与挂载点的既有配置。

## ALIYUN::NAS::MountTarget（VPC 挂载点）

- 必填 `Properties.FileSystemId`、`Properties.NetworkType`、`Properties.AccessGroupName`；把文件系统与权限组关联到网络。
- `NetworkType` 取 `Vpc`（专有网络）或 `Classic`（经典网络）；自 2022-11-21 起通用型 NAS 不支持新建经典网络挂载点，新建场景应选 `Vpc`。
- VPC 场景提供相匹配的既有 `Properties.VpcId` 与 `Properties.VSwitchId`，交换机须属于该 VPC；这两个字段在 schema 中标为可选，但 VPC 挂载缺少它们就无法落到目标网络，属场景条件必填。
- 可引用输出：`Fn::GetAtt` 支持 `MountTargetDomain`（挂载域名）。把域名交给客户端后，还需确认网络可达、协议客户端已安装以及权限规则放行；官方建议挂载点状态为 `Active` 后再执行客户端挂载。模板生成、部署成功与客户端已挂载是不同阶段。
- 挂载点绑定关系的最短局部示例（占位符，既有网络与权限组经参数传入）：

```yaml
<挂载点逻辑ID>:
  Type: ALIYUN::NAS::MountTarget
  Properties:
    FileSystemId: {Fn::GetAtt: [<文件系统逻辑ID>, FileSystemId]}
    AccessGroupName: {Ref: <权限组名参数>}   # 组在同栈时改用 Fn::GetAtt 取 AccessGroupName
    NetworkType: Vpc
    VpcId: {Ref: <VPC 参数>}
    VSwitchId: {Ref: <交换机参数>}
```

- `Status`、`EnableIpv6`、`SecurityGroupId` 等字段约束与可更新性见 [NAS 文件系统与挂载点](knowledge://clouds/aliyun/products/nas/nas-filesystem-mounttarget.md)。

## ALIYUN::NAS::Fileset（文件集）

Fileset（文件集）是已有文件系统内的目录级管理单元：先有文件系统，再在其下按绝对路径创建文件集。官方字段说明围绕 CPFS 文件系统给出（CPFS 文件系统 ID 以 `cpfs-` 开头，`FileSystemPath` 受 CPFS 路径限制），典型场景是在已有 CPFS 文件系统下新建文件集；其他文件系统类型是否支持 Fileset 未在离线官方资料中确认，使用前查询目标官方 ROS Schema，不得把 CPFS 场景的取值推广为产品全局限制。

表中属性均位于该资源的 `Properties` 下。

| 属性 | 必填 | 类型 | 约束与适用条件 |
| --- | --- | --- | --- |
| `FileSystemId` | 是 | String | 目标文件系统 ID；CPFS 文件系统 ID 必须以 `cpfs-` 开头（官方示例形如 `cpfs-099394bd928c****`）；同栈用 `Fn::GetAtt [<文件系统逻辑ID>, FileSystemId]`，已有文件系统经无默认值的 String 参数 `Ref` 传入 |
| `FileSystemPath` | 是 | String | 文件集的绝对路径；所指定路径的父目录必须是已存在的目录；CPFS 另有路径限制，完整路径规则以官方文档/schema 为准 |
| `Description` | 否 | String | 文件集描述，2~128 个字符，须以字母开头；其余字符约束以官方文档为准；仅在需求要求时写入 |

要点：

- 可引用输出：`Fn::GetAtt` 支持 `FsetId`（文件集 ID）、`FileSystemId`、`FileSystemPath`。需要输出文件集标识时取 `FsetId`；`FileSystemId`/`FileSystemPath` 回显所属文件系统与路径。实际取值在部署成功后才可取得，离线校验只核对输出表达式引用了已声明资源的合法返回属性。
- 与 `FileSystem`/`MountTarget` 的关系：Fileset 依附于文件系统，本页收录的属性不含网络或权限组字段，也不引用 `AccessGroup` 或 `MountTarget`，不产生挂载域名；客户端网络接入与访问放行仍由 `MountTarget` 与权限组/规则承担。创建 Fileset 不替代挂载点，也不改变既有挂载关系。
- 环境条件：目标文件系统已存在且 ID 正确；`FileSystemPath` 的父目录已存在；描述取值满足长度与开头字符约束。这些前置条件由调用方输入与既有环境保证，模板离线校验不验证云端目录是否存在。
- 本页仅收录上述三个属性；其他部署模式的条件必选项依据对应官方资源定义核对，未覆盖字段使用前查询目标官方 ROS Schema。

### 最小使用场景：在已有文件系统下创建文件集（完整 JSON 示例）

文件系统已存在，只需在其下创建一个文件集：仅声明一个 `ALIYUN::NAS::Fileset` 资源，显式写出 `Properties`；文件系统 ID、路径与描述全部由调用方提供，声明为无默认值的 String 参数并用 `Ref` 绑定；输出用 `Fn::GetAtt` 取 `FsetId`。`Description` 在 schema 中可选，本例因需求明确要求而显式写入。下例的逻辑 ID `Primary`、参数名 `PrimaryDescription`/`PrimaryFileSystemId`/`PrimaryFileSystemPath`、输出名 `PrimaryResult` 与表达式为该示例需求指定的命名，须逐字保留；复用到其他任务时改用各自用户指定的命名，不得照搬本例名称（见“引用与模板生成通用规则”）。完整 JSON 模板：

```json
{
  "ROSTemplateFormatVersion": "2015-09-01",
  "Parameters": {
    "PrimaryDescription": {
      "Type": "String"
    },
    "PrimaryFileSystemId": {
      "Type": "String"
    },
    "PrimaryFileSystemPath": {
      "Type": "String"
    }
  },
  "Resources": {
    "Primary": {
      "Type": "ALIYUN::NAS::Fileset",
      "Properties": {
        "Description": {"Ref": "PrimaryDescription"},
        "FileSystemId": {"Ref": "PrimaryFileSystemId"},
        "FileSystemPath": {"Ref": "PrimaryFileSystemPath"}
      }
    }
  },
  "Outputs": {
    "PrimaryResult": {
      "Value": {"Fn::GetAtt": ["Primary", "FsetId"]}
    }
  }
}
```

- 输入说明：`PrimaryFileSystemId` 填已有文件系统 ID（CPFS 以 `cpfs-` 开头）；`PrimaryFileSystemPath` 填父目录已存在的绝对路径；`PrimaryDescription` 填 2~128 字符、以字母开头的描述。三个参数均无默认值，由调用方在创建栈时提供，模板不添加默认值或额外参数元数据。
- 适用条件：仅适用于“已有文件系统下新建文件集”的场景；不新建 `FileSystem`、`MountTarget` 或权限组，也不主动补齐未要求的可选属性。
- 可验证输出：`PrimaryResult` 经 `{"Fn::GetAtt": ["Primary", "FsetId"]}` 返回新建文件集 ID；离线可校验该表达式只引用已声明资源 `Primary` 的合法返回属性，部署后才可核对实际 `FsetId` 取值。

## 校验与易错点

- 校验工具与回读：模板写入后回读实际文件，用与交付格式匹配的解析器解析（交付 JSON 时用可用的 JSON 解析器，如 Python 的 `json` 模块），确认解析通过且内容与预期一致；写入命令成功不等于校验通过。解析成功后再按下列清单逐项核对结构、必填属性、枚举与引用；语法错误与结构/引用错误分开定位修复，解析不通过时先解决语法问题。本页 YAML 片段仅为结构示意，不代表交付序列化格式；交付格式以任务要求为准。
- 离线校验清单：模板含 `ROSTemplateFormatVersion: "2015-09-01"`，序列化格式以任务要求为准，任务要求交付 JSON 时整个文件必须是合法 JSON；仅创建用户要求的资源；必填与条件必填属性齐全（`FileSystem` 的 `ProtocolType`/`StorageType`，`extreme`/`cpfs` 的 `Capacity`，`cpfs` 的 `VpcId`/`VSwitchId`/`Bandwidth`，`Subscription` 的 `Duration`；`MountTarget` 的 `FileSystemId`/`NetworkType`/`AccessGroupName` 及 VPC 场景的 `VpcId`/`VSwitchId`；`AccessGroup` 的 `AccessGroupType`/`AccessGroupName`；`AccessRule` 的 `AccessGroupName` 与来源网段）。
- `Fileset` 场景补充核对：必填 `Properties.FileSystemId` 与 `Properties.FileSystemPath` 齐全（均为 String，经 `Ref`/`Fn::GetAtt` 绑定到已声明参数或资源）；`Description` 仅在需求要求时写入，且满足 2~128 字符、以字母开头；对 `Fileset` 用 `Fn::GetAtt` 时属性限于 `FsetId`、`FileSystemId`、`FileSystemPath`；`FileSystemPath` 为绝对路径且父目录已存在、文件系统 ID 与目标一致（CPFS 以 `cpfs-` 开头）由调用方输入保证，离线校验不验证云端状态。
- 枚举与范围：组名 3~64 字符且开头字符合法；`AccessGroupType` 与 `NetworkType` 匹配；`RWAccessType`、`UserAccessType` 取值合法；`Priority` 为 1~100 的整数；IPv4 与 IPv6 来源互斥。
- 引用：逐个 `Ref` 核对目标为已声明资源/参数/支持的伪参数；逐个 `Fn::GetAtt` 核对资源已声明且属性在其返回值列表内（`FileSystemId`、`MountTargetDomain`、`AccessGroupName`、`AccessRuleId`）；用户指定的逻辑 ID 逐字保留；输出与需求逐项对应；逐参数复核需求明确指定的 `AssociationProperty` 等元数据位于对应参数定义内且字段和值一致。
- 常见错误：把 `Priority` 写成字符串或超出 1~100；对参数或伪参数用 `Fn::GetAtt`；规则引用组时写成不存在的属性（组只有 `AccessGroupName` 可取）；权限组 `FileSystemType` 与目标文件系统不一致；把规则的 `FileSystemType` 枚举当成组的枚举；`VSwitchId` 与 `VpcId` 不匹配；同时显式声明 `MountTarget` 又在 `FileSystem` 中预配默认挂载点。
- 校验失败后的重试：按本清单定位失败项，修正模板后重新校验；同一字段反复报错时，停止尝试相近取值，回到该资源的官方 ROS Schema 核对字段层级、类型与枚举后再改；引用类报错先核对目标资源/参数是否已声明、`Fn::GetAtt` 的属性是否在该资源的返回值列表内。不得为通过校验而放宽必填、枚举、范围或引用约束，不得删改用户指定的逻辑 ID、参数或属性来绕过错误；仅对新改动或报错项复核，已通过的检查不重复执行。
- 模板生成与离线校验只证明语法、结构与引用正确，不证明库存、配额、账号权限、部署结果或运行时健康；地域/可用区支持、挂载域名可达性与客户端实际挂载须在真实环境另行确认。

## 官方来源

- ALIYUN::NAS::AccessGroup：https://help.aliyun.com/zh/ros/developer-reference/aliyun-nas-accessgroup
- ALIYUN::NAS::AccessRule：https://help.aliyun.com/zh/ros/developer-reference/aliyun-nas-accessrule
- ALIYUN::NAS::Fileset：https://help.aliyun.com/zh/ros/developer-reference/aliyun-nas-fileset
- ALIYUN::NAS::FileSystem：https://help.aliyun.com/zh/ros/developer-reference/aliyun-nas-filesystem
- ALIYUN::NAS::MountTarget：https://help.aliyun.com/zh/ros/developer-reference/aliyun-nas-mounttarget
- 官方模板示例：https://github.com/aliyun/ros-templates/blob/master/resources/nas/nas.yml
- 经典网络挂载点限制（2022-11-21 起通用型不支持新建）：https://help.aliyun.com/zh/nas/user-guide/usage-notes
- 挂载点状态为 Active 后再挂载（CreateMountTarget 说明）：https://help.aliyun.com/zh/nas/developer-reference/api-nas-2017-06-26-createmounttarget
- 权限规则优先级排序（1 为最高）与经典网络来源限制（CreateAccessRule 说明）：https://help.aliyun.com/zh/nas/developer-reference/api-nas-2017-06-26-createaccessrule
