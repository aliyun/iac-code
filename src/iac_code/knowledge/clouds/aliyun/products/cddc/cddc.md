# 云数据库专属集群 MyBase（CDDC）ROS 参考

本页适用于阿里云 ROS 原生模板（ROSTemplateFormatVersion `2015-09-01`）中涉及 CDDC 资源的编写、引用与离线校验，覆盖资源 `ALIYUN::CDDC::MyBase`（创建专属集群）与数据源 `DATASOURCE::CDDC::DedicatedHostGroup`（查询已有专属主机组）。页面地址：`knowledge://clouds/aliyun/products/cddc/cddc.md`。字段与约束以随任务提供的官方 GetResourceType 属性摘要及文末官方文档为准；摘要截断、未覆盖字段或版本差异在使用前查询目标官方 schema，无法确认的项标注“待确认”，不得虚构取值或部署能力。本页仅支撑模板生成与离线校验，不证明库存、权限、配额、部署结果或运行时健康。本页资源类型约束仅适用于上述两类 CDDC 资源，不得据此删除模板中既有的其他非目标资源。

## 导航与核实顺序

章节导航：资源关系与典型场景、ALIYUN::CDDC::MyBase 必填属性、常用可选属性与条件约束、主机组数据源、输出与引用规则、模板生成通用规则、易错差异、最短局部示例、校验与交付边界、待确认项汇总、官方来源。

1. 字段核实顺序：本页与随任务提供的离线官方摘要 → 目标资源官方文档 / GetResourceType schema → `ros validate` 模板校验。
2. 本页未覆盖或描述截断的字段，生成前查询目标官方 ROS schema（GetResourceType）或官方文档页；仍无法确认的项明确标注“待确认”并写明查询目标。
3. 在线文档检索（如 `aliyun_doc_search`）依赖网络，离线/网络受限环境会报 DNS 解析错误（如 `Temporary failure in name resolution`），属环境限制而非查询写法问题：不要反复重试同一网络检索，降级使用本地知识库与离线官方摘要。
4. 官方 API 元数据工具 `aliyun_api_doc`（查询 ROS/GetResourceType 等元数据，入参形如 `{"product": "ros", "action": "GetResourceType"}`）偶发临时不可用：稍候重试一次；仍失败则如实报告临时故障，降级使用本地知识库与离线官方摘要，不得据此断言该 API 不受支持。

## 资源关系与典型场景

- `ALIYUN::CDDC::MyBase`：创建包年包月的专属集群 MyBase（主机下单），产出主机实例与订单；网络、规格、引擎、付费等字段必填。
- `DATASOURCE::CDDC::DedicatedHostGroup`：按 `DedicatedHostGroupId` 查询**已存在**的专属主机组，只读数据源，不创建主机组；可挂 `Condition` 控制是否执行查询。
- 依赖方向（仅适用于挂载已有主机组的场景）：专属主机组须先于 MyBase 集群存在，主机组必须已存在或由同一模板中的其他资源先行创建；`DedicatedHostGroupId` 为可选属性，不挂载主机组时无此依赖，该顺序要求不构成 MyBase 的全局前置条件。两种表达方式：
  - 引用传递：把主机组 ID 写入 MyBase 的 `Properties.DedicatedHostGroupId`（如 `{"Fn::GetAtt": ["<数据源逻辑ID>", "DedicatedHostGroupId"]}`）；通过 `Ref` / `Fn::GetAtt` 引用同模板已声明资源会自动形成隐式依赖，ROS 先解析被引用方。
  - 显式 `DependsOn`：若无属性引用但存在创建顺序要求（如主机组由模板内其他资源创建），在 MyBase 上添加指向该资源的 `DependsOn`。创建型主机组资源类型未在离线摘要覆盖，其类型与属性需查官方资源目录与 GetResourceType 确认（待确认）。
- 数据源输出（如 `VpcId`、`Engine`、`ZoneIdList`）可作为 MyBase 对应属性的取值来源，但类型必须匹配：输出类型摘要未给出，`ZoneIdList` 按名称推断为列表（待确认），而 MyBase 的 `Properties.ZoneId` 为字符串，不能整体直传，需选取单个元素，选取函数用法以官方文档为准。
- 典型场景步骤（先查询主机组，再声明集群）：
  1. 声明 `DATASOURCE::CDDC::DedicatedHostGroup`，`DedicatedHostGroupId` 由调用方提供（可用 `Ref` 绑定参数）。
  2. 声明 `ALIYUN::CDDC::MyBase`，按下表补齐全部必填属性；需要挂载到该主机组时，把 `DedicatedHostGroupId` 设为数据源的 `Fn::GetAtt` 输出，引用传递自动保证数据源先解析；需要显式顺序时对 MyBase 写 `DependsOn`。
  3. 若主机组由模板内其他资源创建，用 `DependsOn` 或引用其 ID 保证主机组先于集群。
  4. 输出用 `Fn::GetAtt` 取 `OrderIds` 或 `InstanceIds`。
- 该场景只是典型用法之一，不构成“必须搭配数据源”的产品全局限制；场景选择不能推广为产品的全局限制。

## ALIYUN::CDDC::MyBase 必填属性

以下属性均位于 `Resources.<逻辑ID>.Properties` 下的一级属性；不得凭字段名或 API/SDK 参数推断 ROS 层级。

| 属性路径 | 类型 | 约束 |
| --- | --- | --- |
| `Properties.ECSClassList` | list | `Length` Min=1、Max=1（恰好 1 个列表项）；项内字段摘要未覆盖（待确认），使用前查官方 schema；项内字段完整路径形如 `Properties.ECSClassList[n].<字段>`，区分配置对象与列表项 |
| `Properties.Engine` | string | 数据库类型，枚举：`mysql`、`tair`（小写） |
| `Properties.PayType` | string | 付费类型，当前仅支持预付费；`AllowedValues`：`Subscription`、`PrePaid`、`Prepaid`、`PrePay`、`Prepay`、`PREPAY`、`PRE`（预付费同义别名，建议统一写 `PrePaid`） |
| `Properties.Period` | integer | 订阅时长（月）；`Range` Min=1、Max=12 |
| `Properties.SecurityGroupId` | string | 安全组 ID；多个用半角逗号 `,` 分隔（形如 `sg-<占位符>,sg-<占位符>`），仍是单个字符串属性，不是 list |
| `Properties.VSwitchId` | string | 交换机 ID |
| `Properties.VpcId` | string | 专有网络 VPC ID |
| `Properties.ZoneId` | string | 可用区 ID |

`ECSClassList` 参数化时绑定 `Json` 类型参数（`{"Ref": "<参数名>"}`），不要写成字符串。参数类型须与属性类型匹配：整数属性（如 `Period`）绑定 `Number` 类型参数，字符串属性绑定 `String` 类型参数。

## 常用可选属性与条件约束

以下均为 MyBase `Properties` 下一级属性；介绍常用能力与启用条件，生成模板时仅在用户要求或条件必填时写入，不主动补齐可选默认值。

| 属性路径 | 类型 | 说明与条件 |
| --- | --- | --- |
| `Properties.AutoRenew` | boolean | 是否开启自动续费 |
| `Properties.DedicatedHostGroupId` | string | 已有专属集群（主机组）ID；配合数据源场景使用，取值可来自参数或数据源输出 |
| `Properties.DedicatedHostGroupDescription` | string | 专属集群名称 |
| `Properties.EcsDeploymentSetId` | string | 部署集 ID |
| `Properties.EcsHostName` | string | 主机名；Windows 长度 2–15 字符，可含大小写字母等（完整字符集规则原文截断，待确认） |
| `Properties.EcsInstanceName` | string | 实例名；2–128 字符，须以大小写字母或中文开头（完整规则原文截断，待确认） |
| `Properties.EcsUniqueSuffix` | boolean | 批量创建多实例时自动为 HostName 与 InstanceName 添加有序后缀 |
| `Properties.ImageId` | string | 自定义镜像 ID；使用默认镜像时不要指定该属性 |
| `Properties.InternetChargeType` | string | 公网计费方式；`AllowedValues`：`PayByBandwidth`、`PayByTraffic` |
| `Properties.InternetMaxBandwidthOut` | integer | 最大出公网带宽（Mbit/s）；官方描述取值 0–100、默认 0，schema 仅给出 `Range` Min=0；大于 0 时的附加条件原文截断，上限与附加条件以官方 schema/文档核实为准（待确认） |
| `Properties.KeyPairName` | string | 密钥对名称 |
| `Properties.OsPassword` | string | 主机登录密码，可创建后再设置；8–30 字符，`CustomConstraint`：`ecs.password`（其余要求原文截断，以官方文档为准） |
| `Properties.PasswordInherit` | boolean | 是否使用镜像默认密码，默认 `false`；为 `true` 时使用镜像默认密码，官方提示此时不再指定密码类参数（原文截断，与 `OsPassword` 的完整互斥约束待确认） |
| `Properties.PeriodType` | string | 预付费周期类型，当前仅支持 `Monthly` |
| `Properties.ResourceGroupId` | string | 资源组 ID |
| `Properties.UserData` | string | 用户自定义脚本数据，原始数据最大 16KB |
| `Properties.UserDataInBase64` | boolean | `UserData` 是否已 Base64 编码 |

## 主机组数据源（DATASOURCE::CDDC::DedicatedHostGroup）

属性（位于 `Resources.<逻辑ID>.Properties` 下）：

| 属性路径 | 类型 | 约束 |
| --- | --- | --- |
| `Properties.DedicatedHostGroupId` | string | 必填，要查询的已有主机组 ID |
| `Properties.RefreshOptions` | string | 可选，栈更新时数据源的刷新策略；`AllowedValues`：`Always`、`Never`；`Never` 表示栈更新时从不刷新该数据源；默认值摘要未给出（待确认） |

`Fn::GetAtt` 可用输出属性（名称逐字使用，拼写以官方列表为准）：
`AllocationPolicy`、`BastionInstanceId`、`Category`、`CpuAllocateRation`、`CpuAllocatedAmount`、`CpuAllocationRatio`、`CreateTime`、`DedicatedHostCountGroupByHostType`、`DedicatedHostGroupDesc`、`DedicatedHostGroupId`、`DeployType`、`DiskAllocateRation`、`DiskAllocatedAmount`、`DiskAllocationRatio`、`DiskUsedAmount`、`DiskUtility`、`Engine`、`HostNumber`、`HostReplacePolicy`、`InstanceNumber`、`MemAllocateRation`、`MemAllocatedAmount`、`MemAllocationRatio`、`MemUsedAmount`、`MemUtility`、`OpenPermission`、`Text`、`VpcId`、`ZoneIdList`。

常用输出：`DedicatedHostGroupId`（传入 MyBase）、`VpcId`、`ZoneIdList`、`Engine`、`HostNumber`、`InstanceNumber`。

## 输出与引用规则

- `ALIYUN::CDDC::MyBase` 的 `Fn::GetAtt` 可用属性：`InstanceIds`、`OrderIds`；需要可验证标识时优先使用这两个输出（如 `{"Fn::GetAtt": ["<资源逻辑ID>", "OrderIds"]}`）。
- 数据源的 `Fn::GetAtt` 可用属性见上方列表（含 `DedicatedHostGroupId`）；需要主机组标识时优先使用 `DedicatedHostGroupId` 输出。
- 两类资源的 `Ref` 返回值摘要均未给出（待确认），使用前查询官方文档，不得臆测其返回某个标识。
- 通用引用规则（两个运算符的合法目标集合不同，分别适用，不得合并为同一组规则或混用）：
  - `Ref` 可以引用：已声明资源、已声明参数、支持的 ROS 伪参数（以官方支持列表为准）。
  - `Fn::GetAtt` 只能获取已声明资源（含数据源）的合法输出属性，第一个元素必须是已声明资源的逻辑 ID；不能把参数或伪参数作为被取属性的资源。`Fn::GetAtt` 取的是资源输出属性，不是 `Properties` 字段。
- `Outputs.<输出名>.Value` 中同样遵守上述引用规则，输出结构见下方示例。

## 模板生成通用规则

- 用户明确指定的资源逻辑 ID 必须逐字保留；`Ref` / `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用示例名称替代；用户指定的参数名、输出名及未授权改动的部分必须保留；用户明确要求声明的条件（如按参数每个允许值分别声明的条件）必须逐一声明，条件名与定义表达式逐字按用户约束落实，即使某条件未被任何资源或输出引用，也不得自行省略、合并或改名。
- 用户以文字指定的引用表达式（取哪个资源的哪个属性）须逐项核对落实；即使本页示例使用另一种有效写法，也按用户约束输出。
- 用户文字指定的模式、版本或规格要落实到对应 ROS 属性，即使等于服务默认值也显式写入。
- 生成或修改业务模板时，仅补充用户要求、必填或条件必填的属性，不主动补齐可选默认值；可选能力可按用户要求启用并写明启用条件。
- 任务要求参数化时用 `Ref` 绑定已声明参数，不硬编码业务取值；敏感或调用方要求隐藏回显的参数可在 `Parameters` 级设置 `"NoEcho": true`。`Type`、`NoEcho` 等是参数级属性，不要写入资源 `Properties`。
- 嵌套字段须写明所属资源与完整属性路径，区分 `Properties`、配置对象与列表项；不得凭字段名或 API/SDK 参数推断 ROS 层级。
- 任务必需但未确认的字段：查询目标资源官方 schema（GetResourceType / 官方文档）；无法确认时明确标注“待确认”，不得虚构取值或部署结果。

## 易错差异

- `Engine` 合法值为小写 `mysql`、`tair`；参数描述与示例不得引入枚举外引擎名（如 `Redis`、`MySQL`），示例取值不得超出官方枚举与范围。
- `PayType` 不接受 `PostPaid`、`Postpaid` 等后付费取值；多个 `AllowedValues` 是预付费同义别名，不代表支持后付费。
- `Period` 为整数月，范围 1–12，超范围取值会校验失败；`PeriodType` 当前仅 `Monthly`。
- `ECSClassList` 是 list 而非字符串或单个对象，摘要要求恰好 1 个列表项；项内字段未核实前不要凭记忆虚构结构。
- `SecurityGroupId` 多值是逗号分隔的字符串，不是 list。
- 数据源输出同时存在 `CpuAllocateRation` 与 `CpuAllocationRatio`、`DiskAllocateRation` 与 `DiskAllocationRatio`、`MemAllocateRation` 与 `MemAllocationRatio`，均为合法属性名，拼写相近但不可互换，不得自行“纠正”，必须逐字对照官方列表。
- 数据源输出名为 `DedicatedHostGroupDesc`，而 MyBase 属性名为 `DedicatedHostGroupDescription`，二者是不同字段，不可混用。
- `VpcId` 角色不同：在 MyBase 中是必填输入属性（`Properties.VpcId`），在数据源中是输出属性（`Fn::GetAtt` 目标），名称相近不代表层级或类型相同。
- `ZoneIdList` 等输出与 MyBase 属性的类型匹配需逐项核对（输出类型待确认）；`ZoneIdList` 不能整体直传字符串 `ZoneId`，取单个可用区需配合官方支持的列表选取函数。
- `PasswordInherit=true` 使用镜像默认密码，按官方说明不要再设置密码类参数（完整互斥约束待确认）；使用默认镜像时不要指定 `ImageId`。
- `Fn::GetAtt` 不能作用于参数或伪参数。

## 最短局部示例（占位符）

示例一：先查询主机组，再声明 MyBase（演示依赖传递；实际模板须补齐 MyBase 全部必填属性，逻辑 ID 与参数名以用户指定为准）：

```json
{
  "Resources": {
    "<数据源逻辑ID>": {
      "Type": "DATASOURCE::CDDC::DedicatedHostGroup",
      "Properties": {
        "DedicatedHostGroupId": {"Ref": "<参数名>"}
      }
    },
    "<集群逻辑ID>": {
      "Type": "ALIYUN::CDDC::MyBase",
      "Properties": {
        "DedicatedHostGroupId": {"Fn::GetAtt": ["<数据源逻辑ID>", "DedicatedHostGroupId"]}
      }
    }
  }
}
```

示例二：按参数值启用/禁用资源与输出（条件开关）。用 `Conditions` + `Fn::Equals` 定义条件，第一个操作数为 `{"Ref": "<参数名>"}`，第二个为对应枚举字面值；参数用 `AllowedValues` 限定取值；资源与输出分别挂各自的 `Condition`。下例将相关资源与输出挂同一条件联动启用，避免无条件引用带条件资源的写法；需要与主机组同 VPC 时，可把数据源输出的 `VpcId` 传入 MyBase 的 `Properties.VpcId`。下方为局部示例，使用前须替换尖括号内的占位符并声明引用的参数：

```json
{
  "Conditions": {
    "<条件名>": {"Fn::Equals": [{"Ref": "<参数名>"}, "<允许值>"]}
  },
  "Resources": {
    "<主机组数据源逻辑ID>": {
      "Type": "DATASOURCE::CDDC::DedicatedHostGroup",
      "Condition": "<条件名>",
      "Properties": {"DedicatedHostGroupId": {"Ref": "<主机组ID参数名>"}}
    },
    "<MyBase逻辑ID>": {
      "Type": "ALIYUN::CDDC::MyBase",
      "Condition": "<条件名>",
      "Properties": {
        "DedicatedHostGroupId": {"Fn::GetAtt": ["<主机组数据源逻辑ID>", "DedicatedHostGroupId"]},
        "VpcId": {"Fn::GetAtt": ["<主机组数据源逻辑ID>", "VpcId"]}
      }
    }
  },
  "Outputs": {
    "<输出名>": {
      "Condition": "<条件名>",
      "Value": {"Fn::GetAtt": ["<主机组数据源逻辑ID>", "VpcId"]}
    }
  }
}
```

两例均为非完整模板的占位符最短局部片段；示例中的逻辑 ID、参数名、条件名与输出名不得固化到业务模板，实际模板必须逐字使用用户指定的名称。

## 校验与交付边界

- 模板完成后至少做 JSON 解析（离线可用 `python3 -m json.tool`）与结构核对：资源/参数/输出数量、引用目标存在性、必填属性齐全、枚举与范围。
- `ros validate`（ValidateTemplate，或等价离线模板校验）可用时执行，核对资源类型、必填属性、枚举/范围、`Ref` / `Fn::GetAtt` 目标合法性；未执行的校验不得宣称已通过。`aliyun_api_doc` 仅返回 API/资源元数据，不能执行 ValidateTemplate；云端校验需要 API 执行工具（如 `aliyun_api`），环境未提供时如实说明云端校验不可用，仅完成离线 JSON 解析与结构核对，不得虚构云端校验结果。
- 校验通过仅证明模板结构与属性合法性（离线层面）；库存、权限、配额、部署与运行时健康未验证，不得据此宣称部署成功或虚构云端部署结果。

## 待确认项汇总

生成前按需查询官方 ROS schema（GetResourceType）或文末官方页面：`ECSClassList` 列表项内部结构；两类资源的 `Ref` 返回值；数据源输出类型（如 `ZoneIdList`）；`RefreshOptions` 默认值；`PasswordInherit` 与 `OsPassword` 的完整互斥表述；`OsPassword` 其余密码要求；`EcsHostName` / `EcsInstanceName` 的完整字符规则；`InternetMaxBandwidthOut` 的上限与大于 0 时的附加条件；创建专属主机组的资源类型与属性。

## 官方来源

- `ALIYUN::CDDC::MyBase`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-cddc-mybase
- `DATASOURCE::CDDC::DedicatedHostGroup`：https://help.aliyun.com/zh/ros/developer-reference/datasource-cddc-dedicatedhostgroup
- 字段、枚举与范围依据上述官方文档的 GetResourceType 属性摘要整理；URL 仅记录出处，不需要联网抓取；标注“摘要截断/待确认”的条目以上述官方页面与实时 schema 为准。