# 向量检索服务 Milvus

向量检索服务 Milvus 是阿里云向量检索服务，在 ROS 模板中通过资源类型 `ALIYUN::Milvus::Instance` 创建实例。本页地址：[knowledge://clouds/aliyun/products/milvus/milvus.md](knowledge://clouds/aliyun/products/milvus/milvus.md)，适用于在阿里云 ROS 原生模板（JSON/YAML）中声明该资源以创建 Milvus 实例的典型场景，覆盖必填属性、取值约束、网络前置依赖、可选能力、输出核对与校验方法。属性类型、必填性、长度与枚举约束及输出属性均依据官方 ROS 资源目录与 `GetResourceType` 属性摘要核实（来源见文末，URL 仅标识出处，无需联网抓取）。本页仅支持模板生成与离线校验，不据此宣称云端库存、权限、部署或运行时健康已验证。

## 导航

- 资源关系与前置依赖
- 必填属性与取值约束
- 可选能力与启用条件
- 输出属性
- 命名与引用通用规则
- 最短局部示例（占位符）
- 查询顺序、重试与校验
- 官方来源

## 资源关系与前置依赖

- `ALIYUN::Milvus::Instance` 创建一个 Milvus 实例。典型场景：在模板中声明该资源，通过网络与实例配置参数传入取值，创建成功后经资源栈输出获取实例 ID。
- 网络前置依赖：`VpcId`（string，必填，实例所属专有网络 VPC 的 ID）、`VSwitchIds`（list，必填，至少 1 项，该 VPC 内的交换机配置）、`ZoneId`（string，必填，实例的主可用区 ID）。可传入已有 VPC ID 与交换机配置（`VSwitchIds` 列表项结构须先核实），或在同一模板中先声明网络资源后通过 `Ref` 引用其逻辑 ID；所选交换机应属于指定 VPC，可用区规划应与 `ZoneId` 一致。网络资源自身的类型与字段以对应产品官方 schema 为准，本页不覆盖。
- 需要按条件创建时，在 `Conditions` 中用 `Fn::Equals` 定义判断（如比较环境参数），并在资源与输出定义中通过 `Condition` 字段引用同一条件名，保持资源与输出的条件绑定一致。
- `Components` 与 `VSwitchIds` 列表项的内部字段结构未被官方属性摘要覆盖，写入具体值前须核对官方 schema（见「查询顺序、重试与校验」）。

## 必填属性与取值约束

以下属性均位于资源 `Properties` 下，全部必填：

| 属性 | 类型 | 约束 | 说明 |
| --- | --- | --- | --- |
| `Components` | list | 最少 1 项（`Length.Min = 1`） | 实例组件规格；列表项内部结构未在属性摘要中给出，写入前查询官方 schema，不得凭字段名推断层级 |
| `DbAdminPassword` | string | 长度 8–30；字符要求见下方正则 | 数据库管理员密码 |
| `DbVersion` | string | 属性摘要未给出枚举 | 数据库引擎版本；写入具体版本前查询官方 schema 或文档核实可用取值 |
| `InstanceName` | string | 最小长度 1（`Length.Min = 1`） | 实例名称 |
| `PaymentType` | string | 枚举 `PayAsYouGo`、`Subscription` | 计费方式：按量付费或订阅 |
| `VSwitchIds` | list | 最少 1 项（`Length.Min = 1`） | 交换机配置；列表项内部结构未在属性摘要中给出，勿凭名称假定为纯字符串数组，使用前查询官方 schema |
| `VpcId` | string | — | 实例所属 VPC 的 ID |
| `ZoneId` | string | — | 实例主可用区 ID |

`DbAdminPassword` 须同时包含大写字母、小写字母、数字和特殊字符各至少一个，允许字符仅限字母、数字与 `@#$%^*_+-`。官方 AllowedPattern（原文保留）：

```text
^(?=.*[A-Z])(?=.*[a-z])(?=.*[0-9])(?=.*[@#$%^*_+\-])[A-Za-z0-9@#$%^*_+\-]+$
```

`DbAdminPassword` 等敏感值应通过 `NoEcho: true` 的参数传入，避免在模板或输出中明文暴露；`Components`、`VSwitchIds` 等 list 属性可整体经 `Json` 类型参数以 `Ref` 传入。

## 可选能力与启用条件

生成或修改业务模板时，仅补充用户明确要求、必填或条件必填的属性，不主动补齐可选默认值。以下属性均为可选，仅在用户要求或满足启用条件时写入；条件必填关系未在摘要中确认的，以官方 schema 为准。

| 能力 | 属性（类型） | 约束与启用条件 |
| --- | --- | --- |
| 订阅计费 | `PaymentDuration`（integer）、`PaymentDurationUnit`（string）、`AutoPay`（boolean）、`AutoRenew`（boolean）、`PromotionNo`（string） | `PaymentType` 为 `Subscription` 时相关：`PaymentDuration` 为订阅时长，`PaymentDurationUnit` 枚举 `Month`、`Year`；`AutoPay` 为订单是否自动支付，`AutoRenew` 为订阅是否自动续费，`PromotionNo` 为优惠编号；是否条件必填以官方 schema 为准 |
| 部署形态 | `Ha`（boolean）、`MultiZoneMode`（string）、`IsMultiAzStorage`（boolean）、`LoadReplicas`（integer） | `Ha` 为是否启用高可用；`MultiZoneMode` 为多可用区部署模式，枚举 `Single`、`Two`、`Two_ha`；`IsMultiAzStorage` 为是否启用多可用区存储；`LoadReplicas` 为加载副本数量；这些字段之间及与 `ZoneId` 的组合约束未在摘要中给出，使用前查询官方 schema |
| 加密 | `Encrypted`（boolean）、`KmsKeyId`（string） | `Encrypted` 为是否启用 OSS 加密；`KmsKeyId` 为加密所用 KMS 密钥 ID，需要指定密钥加密时填写；两者联动约束未在摘要中给出 |
| 备份恢复 | `AutoBackup`（boolean）、`BackupRestoreInfo`（map） | `AutoBackup` 为是否启用自动备份；`BackupRestoreInfo` 为备份恢复信息，内部字段未在摘要中给出，写入前查询官方 schema |
| 实例配置 | `Configuration`（string）、`AiFunction`（boolean） | `Configuration` 为 YAML 格式的实例配置字符串，不是 ROS map；`AiFunction` 为是否启用 AI 功能 |
| 资源管理 | `ResourceGroupId`（string）、`Tags`（list） | `ResourceGroupId` 为资源组 ID；`Tags` 最多 20 项，每项含 `Key` 与 `Value` 两个属性（完整路径 `Properties.Tags[].Key`、`Properties.Tags[].Value`） |

## 输出属性

来源确认可用的输出属性为 `InstanceId`（实例 ID），通过 `Fn::GetAtt` 获取，可用于资源栈输出；其他输出属性以官方 schema 为准。资源栈创建成功后可从栈输出获取 `InstanceId` 核对实例。下方为输出片段，尖括号内的名称须替换：

```json
{
  "Outputs": {
    "<输出名>": {
      "Value": {"Fn::GetAtt": ["<资源逻辑ID>", "InstanceId"]}
    }
  }
}
```

## 命名与引用通用规则

- 用户明确指定的资源逻辑 ID 必须逐字保留，`Ref` / `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用示例名称替代。
- `Ref` 可以引用已声明的资源、已声明的参数或支持的 ROS 伪参数。
- `Fn::GetAtt` 只能获取已声明资源的合法属性（如本资源的 `InstanceId`），不能把参数或伪参数作为被取属性的资源。
- 两个函数的合法目标集合不同，不得合并为同一组目标混用。
- 修改既有模板时保留用户指定命名与未授权改动的部分，仅调整用户要求或必填/条件必填内容，不据此删除既有非目标资源。
- 属性层级以 ROS 官方 schema 为准，区分 `Properties`、配置对象与列表项，不得凭字段名或 API/SDK 参数推断 ROS 层级。
- 参数元数据（如 `NoEcho`、`AssociationProperty`、`AssociationPropertyMetadata`）位于 `Parameters` 下对应参数的定义内，只按用户明确指定的字段和值填写。
- 实例名称、密码、网络 ID 等取值由调用方参数或用户指定值提供，不固化示例值。

## 最短局部示例（占位符）

以下片段仅示意资源声明结构：八个必填属性均显式声明并经 `Ref` 绑定到调用方参数。占位符须替换为用户指定的逻辑 ID 与参数名，不得将占位符或示例名称原样写入交付：

```json
{
  "Resources": {
    "<实例逻辑ID>": {
      "Type": "ALIYUN::Milvus::Instance",
      "Properties": {
        "Components": {"Ref": "<组件规格Json参数>"},
        "DbAdminPassword": {"Ref": "<密码参数>"},
        "DbVersion": {"Ref": "<版本参数>"},
        "InstanceName": {"Ref": "<实例名称参数>"},
        "PaymentType": {"Ref": "<计费方式参数>"},
        "VSwitchIds": {"Ref": "<交换机配置Json参数>"},
        "VpcId": {"Ref": "<VpcId参数>"},
        "ZoneId": {"Ref": "<可用区参数>"}
      }
    }
  }
}
```

## 查询顺序、重试与校验

1. 先使用本页已核实的字段、约束与引用规则编写模板。
2. 本页未覆盖的内容须查询目标官方 schema：ROS `GetResourceType`，传入 `ResourceType=ALIYUN::Milvus::Instance`；或查阅官方文档页。未覆盖项包括：`Components` 与 `VSwitchIds` 列表项内部字段、`BackupRestoreInfo` 内部字段、`DbVersion` 可用取值、部署形态字段间的组合约束、`Encrypted`/`KmsKeyId` 联动、订阅相关字段是否条件必填。
3. 元数据接口返回“暂时不可用”时，短暂等待后按原参数对同一调用重试一次；仍失败则如实报告临时失败，并在交付中说明未确认项，不得据此判定 API 或资源类型不受支持，也不得凭记忆编造字段或列表项结构。
4. 文档搜索遇到 DNS 解析失败等临时网络故障时，同样重试或改用离线官方资料。
5. 无法确认的字段须明确标注未确认并说明查询目标，不写入推测值。
6. 离线校验：模板须为合法 JSON/YAML 并通过 ROS 模板校验；逐项核对必填属性齐全、取值满足长度、枚举与正则约束；逐项核对 `Ref` / `Fn::GetAtt` 表达式与用户指定的逻辑 ID、参数名及输出要求一致，目标均已声明且类别/属性合法；使用条件时核对条件名在资源与输出间引用一致。本页知识不宣称库存、权限、部署或运行时结果已验证，不得把模板校验通过表述为云端部署成功。

## 官方来源

- `ALIYUN::Milvus::Instance` 资源文档（属性类型、必填性、长度/枚举约束与输出 `InstanceId` 的核对依据）：https://help.aliyun.com/zh/ros/developer-reference/aliyun-milvus-instance
- 属性类型、必填性与约束来自该资源的 `GetResourceType` 属性摘要（离线提供，出处指向上述文档）。