# 堡垒机（BastionHost）ROS 产品参考

## 适用范围与导航

本页适用于编写与离线静态校验阿里云堡垒机（BastionHost）原生 ROS 模板（JSON/YAML），覆盖 `ALIYUN::BastionHost::Instance`（创建堡垒机实例）与 `ALIYUN::BastionHost::Host`（将主机纳入堡垒机实例）两类核心资源。本页仅支撑模板生成与离线/静态校验，不宣称云端库存、权限、部署或运行时健康已验证。

- 本页路径：`knowledge://clouds/aliyun/products/bastionhost/bastionhost.md`
- 产品知识与专题导航：[knowledge://clouds/aliyun/products/index.md](knowledge://clouds/aliyun/products/index.md)
- ROS 原生模板最佳实践（条件部署、资源引用、常用函数、Outputs）：[knowledge://clouds/aliyun/products/ros/ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)
- 模板参数规范（Parameters、AssociationProperty、Label、分组等通用规则）：[knowledge://clouds/aliyun/products/ros/template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)

模板级通用规则以上述页面为准，不在此重复。本页属性约束依据官方资源文档与离线官方 `GetResourceType` 属性摘要（来源见文末），仅覆盖已列出的字段，摘要中被截断的条件注记已在文中标注。未列出的字段、被截断的说明或版本差异，使用前应查询目标官方 schema（ROS `GetResourceType` 或对应帮助文档）；无法确认时向用户说明，不得凭字段名或 API/SDK 参数推断 ROS 层级、内部结构或取值。

## 资源关系与典型场景

- `Instance` 创建堡垒机实例，可用输出属性为 `InstanceId`（实例标识）；`Host` 将一台主机纳入指定堡垒机实例，可用输出属性为 `HostId`（主机标识）。标识类输出均通过 `Fn::GetAtt` 获取，可写入 `Outputs`。
- 依赖方向为 Host → Instance：`Host.Properties.InstanceId`（string，必填）指向主机所属的堡垒机实例 ID（不是 ECS 实例 ID）。实例 ID 的两种来源：
  1. 同模板创建实例：先声明 `Instance` 资源，再在 `Host.Properties.InstanceId` 中引用其实例标识，已核实写法为 `{"Fn::GetAtt": ["<实例逻辑ID>", "InstanceId"]}`（`InstanceId` 是官方列出的输出属性）；`{"Ref": "<实例逻辑ID>"}` 也可引用该已声明资源，但本资源 `Ref` 的返回值未在离线摘要中列出，如需改用 `Ref` 取实例 ID，先按 ROS 通用规则以官方 schema/文档确认其返回值。引用即建立隐式依赖，保证实例先于主机创建，无需额外 `DependsOn`；仅当顺序无法用引用表达时才使用 `DependsOn`。
  2. 使用已有实例：由已声明参数传入实例 ID（`Ref`）；实例 ID 可调用 `DescribeInstances` 接口查询。
- 修改既有模板时，本页约束仅适用于 BastionHost 资源，不据此删除或改写其他既有非目标资源。

典型场景：先创建堡垒机实例，再将主机纳入该实例。最短局部示例（尖括号内的逻辑 ID、属性键与取值均为占位符，非完整模板，亦非命名建议；实际模板必须逐字保留用户指定的名称，并按下方属性表填写必填属性，不主动补齐可选默认值）：

```json
{
  "Resources": {
    "<实例逻辑ID>": {
      "Type": "ALIYUN::BastionHost::Instance",
      "Properties": { "<必填属性>": "<值或参数引用>" }
    },
    "<主机逻辑ID>": {
      "Type": "ALIYUN::BastionHost::Host",
      "Properties": {
        "InstanceId": { "Fn::GetAtt": ["<实例逻辑ID>", "InstanceId"] },
        "<其余必填属性>": "<值或参数引用>"
      }
    }
  },
  "Outputs": {
    "<实例标识输出名>": { "Value": { "Fn::GetAtt": ["<实例逻辑ID>", "InstanceId"] } },
    "<主机标识输出名>": { "Value": { "Fn::GetAtt": ["<主机逻辑ID>", "HostId"] } }
  }
}
```

可验证点（静态校验）：两类资源 `Type` 拼写正确；`Host.InstanceId` 实际引用同模板 `Instance` 资源的逻辑 ID，依赖成立且无需额外 `DependsOn`；`Outputs` 的 `Fn::GetAtt` 目标均为已声明资源，且属性为其合法输出属性（`InstanceId` / `HostId`）。

## ALIYUN::BastionHost::Instance（堡垒机实例）

用途：购买/创建堡垒机实例，指定资产授权数、版本、扩展存储与附加带宽；订阅类可选属性控制时长与续费。输出属性：`InstanceId`（`Fn::GetAtt` 获取）。

### 必填属性（均为该资源 Properties 下的直接属性）

| 属性 | 类型 | 约束与说明 |
|---|---|---|
| Plan | integer | 资产授权数与并发上限规格；单位：资产数；允许值 50、100、200、500、1000、2000、5000、10000 |
| Version | string | 实例版本；允许值 Enterprise、Basic；官方描述说明 Enterprise 为双引擎架构、支持多可用区部署、高稳定性（完整版本差异说明在摘要中截断，以官方文档为准） |
| ExtendedStoragePlans | integer | 默认存储容量不足时购买的扩展存储套餐；单位 TB；范围 0–500 |
| ExtraBandwidth | integer | 在默认配置上叠加的额外带宽，保障运维效率；单位 Mbps；范围 0–200 |
| StartInstanceParam | map | 启动堡垒机实例所需参数；完整路径 `Properties.StartInstanceParam`；官方摘要未展开内部子字段，填写前必须查询官方 schema 确认内部结构，不得凭字段名推断层级或臆造取值 |

### 可选属性（仅在用户要求或满足启用条件时写入，不主动补齐默认值）

| 属性 | 类型 | 约束与启用条件 |
|---|---|---|
| AutoPay | boolean | 是否自动支付账单 |
| AutoRenew | boolean | 是否自动续费预付费实例；续费周期为按月 |
| Period | integer | 订阅时长；schema 允许值 1、2、3、6；PeriodUnit=Month 时有效值为 1、3、6；PeriodUnit=Year 时的有效范围在摘要中截断，使用前查官方 schema 确认 |
| PeriodUnit | string | 订阅时长单位；允许值 Month、Year；默认 Month |
| ResourceGroupId | string | 资源组 ID |

易错点：`Version` 与 `Plan` 是不同维度——`Version` 是版本枚举（Enterprise/Basic），`Plan` 是数值型资产授权规格，不得混用。必填属性即使取值为 0 或等于服务默认值也必须显式声明（`ExtendedStoragePlans`、`ExtraBandwidth` 均允许 0）。

## ALIYUN::BastionHost::Host（纳管主机）

用途：在指定堡垒机实例下创建主机，将主机纳入堡垒机纳管。输出属性：`HostId`（`Fn::GetAtt` 获取）。

### 必填属性（均为该资源 Properties 下的直接属性）

| 属性 | 类型 | 约束与说明 |
|---|---|---|
| InstanceId | string | 要纳入的堡垒机实例 ID（必填，易误判为可选；不是 ECS 实例 ID）；可来自同模板 `Instance` 资源的 `InstanceId` 输出，或 `DescribeInstances` 查询的已有实例 |
| HostName | string | 主机名称；最长 128 字符 |
| ActiveAddressType | string | 主机端点类型；允许值 Private（内网端点）、Public（公网端点） |
| OSType | string | 操作系统；允许值 Linux、Windows |
| Source | string | 主机来源；允许值 Ecs、Local、Rds；官方描述仅展开 Local（本地/线下主机）与 Ecs（ECS 实例），Rds 在枚举内但说明未展开，以枚举为准，适用条件查官方文档确认 |

### 可选与条件必填属性

| 属性 | 类型 | 约束与启用条件 |
|---|---|---|
| Comment | string | 主机描述；最长 500 字符 |
| HostPrivateAddress | string | 内网端点，可填域名或 IP；官方条件注记在摘要中截断，与 ActiveAddressType 的对应关系及是否条件必填以官方 schema 确认 |
| HostPublicAddress | string | 公网端点，可填域名或 IP；官方条件注记在摘要中截断，与 ActiveAddressType 的对应关系及是否条件必填以官方 schema 确认 |
| InstanceRegionId | string | ECS 实例或专属集群主机所在地域 ID；官方注明特定场景下条件必填（触发条件文本截断），涉及相应导入场景时先查官方 schema |
| SourceInstanceId | string | ECS 实例或专属集群主机的 ID；官方注明随 Source 取值条件必填（触发枚举文本截断），使用前以官方 schema 确认 |

易错点：实例语义区分——`InstanceId` 是堡垒机实例 ID，不得描述或填写为 ECS 实例/资产实例 ID；ECS 实例或专属集群主机的 ID 对应 `SourceInstanceId`，其所在地域对应 `InstanceRegionId`，勿混用。

## 生成与引用通用规则

- 逻辑 ID 逐字保留：用户明确指定的资源逻辑 ID 必须逐字保留，`Ref` / `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用示例名称替代；修改既有模板时，用户指定的命名与未授权改动的部分必须原样保留。本条为通用规则，不固化任何具体场景 ID；本文占位符不构成命名建议。
- 两类引用运算符合法目标不同，不得合并为同一组规则：
  - `Ref` 的合法目标：已声明的资源、已声明的参数、支持的 ROS 伪参数。
  - `Fn::GetAtt` 只能获取已声明资源的合法属性（本产品为 `Instance` → `InstanceId`、`Host` → `HostId`），不能把参数或伪参数作为被取属性的资源。
- 属性填写边界：生成或修改业务模板时，仅补充用户要求、必填或条件必填的属性，不主动补齐可选默认值（如 `PeriodUnit` 默认 `Month` 只是产品知识，不构成自动写入的理由）；可选能力（自动支付、自动续费、订阅时长、资源组等）可按需介绍并说明启用条件。用户明确指定的取值（含版本、规格等）即使等于服务默认值也应显式写入对应属性。
- 参数化：数值规格可用 Number 类型参数；`StartInstanceParam` 等 map 属性可用 Json 类型参数；用户明确指定参数类型时以用户要求为准，不得自行更改。敏感输入参数设置 `NoEcho: true` 避免取值回显。参数通用规则以模板参数规范页为准；AssociationProperty 等未确认的元数据取值不得臆造。
- 类型与枚举：`Plan`、`ExtendedStoragePlans`、`ExtraBandwidth`、`Period` 为 integer，不得写成字符串；枚举值大小写敏感（如 `Ecs` 而非 `ECS`，`Private`/`Public`、`Linux`/`Windows`、`Enterprise`/`Basic`、`Month`/`Year`）；遵守范围与长度限制。
- 层级与路径：常用嵌套字段须写明所属资源与完整属性路径，区分 `Properties`、配置对象与列表项；不得凭字段名或 API/SDK 参数推断 ROS 层级。
- 范围限定：场景选择（如环境开关或条件命名）不能推广为产品全局限制；资源类型约束只适用于本次涉及的资源，不据此删除既有非目标资源。
- 未确认字段：任务必需但未确认的内容（`StartInstanceParam` 子字段、地址类字段条件注记、`Period` 的 Year 范围、`Rds` 来源适用条件、`SourceInstanceId`/`InstanceRegionId` 触发条件、版本差异、`Instance` 的 `Ref` 返回值等），应查询目标官方 schema（`GetResourceType` 或官方文档）；仍无法确认时在交付中明确说明，不得臆造取值或产品能力。

## 必要校验（离线静态）

交付前至少完成以下静态检查，不声称云端部署结果：

1. 模板可解析为 JSON（如 `python3 -c "import json; json.load(open('template.json'))"`）。
2. 资源 Type 拼写正确（`ALIYUN::BastionHost::Instance` / `ALIYUN::BastionHost::Host`）；必填属性齐全：Instance 为 `Plan`、`Version`、`ExtendedStoragePlans`、`ExtraBandwidth`、`StartInstanceParam`；Host 为 `InstanceId`、`HostName`、`ActiveAddressType`、`OSType`、`Source`。
3. 属性类型、枚举、范围与长度符合上文属性表（Plan、Version、OSType、Source、ActiveAddressType 枚举；ExtendedStoragePlans 0–500；ExtraBandwidth 0–200；HostName ≤128；Comment ≤500）；条件必填字段在触发条件满足时按官方条件补齐。
4. 引用逐项核对：`Ref` 目标均为已声明资源/参数/伪参数；`Fn::GetAtt` 目标为已声明资源且属性是其合法输出属性（`InstanceId` / `HostId`）；Host 依赖同模板 Instance 时，`Host.InstanceId` 的引用表达式实际指向已声明的实例逻辑 ID，依赖关系成立；Outputs 中的标识类表达式与用户要求一致。
5. 用户指定的逻辑 ID、参数名、引用表达式及要求保留的内容逐字核对，不被知识库示例写法替代。
6. 使用 `Conditions` 时，核对条件表达式及资源、输出的 `Condition` 关联正确。
7. 静态校验仅证明模板结构、依赖、引用与 Outputs 正确性；库存、权限、部署与运行时健康不在本页验证范围内。

## schema 查询与临时故障重试

官方元数据或文档查询工具（`GetResourceType`、文档搜索）出现临时不可用或 DNS 解析失败时，短暂等待后对同一调用重试一次；仍失败则报告临时故障，基于已核实的离线资料编写并说明未确认项，不得据此认定资源类型或接口不受支持，也不得臆造 schema 内容。

## 官方来源

- `ALIYUN::BastionHost::Instance` 官方 ROS 文档：https://help.aliyun.com/zh/ros/developer-reference/aliyun-bastionhost-instance
- `ALIYUN::BastionHost::Host` 官方 ROS 文档：https://help.aliyun.com/zh/ros/developer-reference/aliyun-bastionhost-host#concept-b0f2903
- 属性类型、必填性、枚举、范围、长度与输出属性取自上述文档对应的官方 `GetResourceType` 属性摘要（离线官方知识）；摘要中截断部分使用前以官方文档/schema 核实。