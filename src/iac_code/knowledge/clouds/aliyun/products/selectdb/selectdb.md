# 云数据库SelectDB版 ROS 资源参考

本页路径：`knowledge://clouds/aliyun/products/selectdb/selectdb.md`。适用于生成与复核云数据库SelectDB版的原生 ROS JSON 模板，覆盖核心资源 `ALIYUN::SELECTDB::DBInstance`（创建 SelectDB 实例）；其他 SelectDB 资源类型不在本页覆盖范围内，需要时另行查询官方 schema。字段类型、必填性、枚举、范围与输出属性依据 ROS 官方资源文档及 GetResourceType 属性的离线摘要（来源见文末）；摘要未覆盖、截断或存疑的细节，生成前应查询官方文档或 ROS `GetResourceType` 确认，不得凭推测填值。本页仅覆盖模板生成与离线校验，不宣称库存、售卖、权限、部署或运行时健康已验证。

## 导航

- 产品知识与专题导航：knowledge://clouds/aliyun/products/index.md
- ROS 原生模板最佳实践：knowledge://clouds/aliyun/products/ros/ros-template.md
- 模板参数规范（AssociationProperty、Label、分组）：knowledge://clouds/aliyun/products/ros/template-parameters.md
- 页内速览：[资源关系](#资源关系与依赖) · [必填属性](#必填属性与取值约束) · [条件约束](#条件约束与预付费配套字段) · [可选属性](#常用可选属性) · [输出与引用](#输出属性与引用规则) · [条件创建](#条件创建通用模式) · [通用约束](#模板编写通用约束) · [查询与重试](#查询顺序与重试) · [易错差异](#易错差异) · [校验](#必要校验与未覆盖项) · [来源](#官方来源)

## 资源关系与依赖

- `ALIYUN::SELECTDB::DBInstance` 创建单个 SelectDB 实例，网络定位由 `Properties.VpcId`、`Properties.VSwitchId`、`Properties.ZoneId` 三个必填字段共同决定：实例部署在已有 VPC 与交换机内，交换机须属于该 VPC 且位于指定可用区，三者必须相互匹配。
- 网络 ID 可由调用方通过参数传入，或 `Ref` 同模板已声明的 `ALIYUN::ECS::VPC`、`ALIYUN::ECS::VSwitch` 等网络资源；引用已声明资源时 ROS 自动建立隐式依赖，引用目标必须先在 `Resources` 中声明。网络资源自身的字段不在本页离线来源覆盖范围内，以对应产品页与官方 schema 为准。
- `DBInstanceClass` 的合法取值随时间变化，官方文档要求调用 SelectDB API `DescribeAllDBInstanceClass` 查询最新规格列表；不要在知识页或模板中固化规格枚举，不得虚构规格字符串。规格与可用区、引擎版本的售卖组合属云端事实，需云端确认，离线校验不覆盖。
- `ChargeType` 决定是否启用预付费配套字段 `Period`、`UsedTime`（见条件约束节）。
- 按环境开关控制是否创建实例属于场景需求，并非产品强制约束，见[条件创建通用模式](#条件创建通用模式)。

## 必填属性与取值约束

以下属性均位于 `ALIYUN::SELECTDB::DBInstance` 的 `Properties` 下，创建实例时全部必填：

| 属性 | 类型 | 约束 |
| --- | --- | --- |
| `CacheSize` | integer | 预留缓存大小，范围 100–4000（`Range.Min=100`、`Range.Max=4000`）。摘要未注明单位，不得自行标注单位；经 `Ref` 引用 `Number` 参数传入时，调用方须保证取值为范围内整数。 |
| `ChargeType` | string | 付费类型，枚举 `Postpaid`（按量付费）、`Prepaid`（包年包月）。 |
| `DBInstanceClass` | string | 实例规格；无静态枚举，以 `DescribeAllDBInstanceClass` 查询结果或调用方明确输入为准；用户明确指定的规格逐字写入，不得凭记忆编造规格值。 |
| `EngineVersion` | string | 引擎版本，描述称默认 `4.1`；schema `AllowedValues` 为 `3.0`、`4.0`、`4.1`，描述文本仅列 `4.0`、`4.1`，两者不一致：以枚举为 schema 约束，但 `3.0` 可用性未确认，选用前按当前官方 schema/文档复核可售版本。 |
| `VpcId` | string | VPC ID。 |
| `VSwitchId` | string | 交换机 ID，须属于 `VpcId` 对应的 VPC。 |
| `ZoneId` | string | 可用区 ID，须与交换机所在可用区一致。 |

必填属性即使服务存在默认值（如 `EngineVersion`）也必须显式提供；用户以文字指定的模式、版本或规格要写入对应 ROS 属性，即使等于服务默认值。

## 条件约束与预付费配套字段

- `Period`（string）和 `UsedTime`（integer）均在 `ChargeType=Prepaid` 时必填并生效。`Period` 取 `Year` 或 `Month`。按量付费时省略两项。
- 使用公开 ROS 资源文档和冻结 `GetResourceType` 共同支持的时长：包年取 `1`、`2`、`3`、`5`，包月取 `1` 至 `9`。冻结 schema 说明还列出包年 `4` 与包月 `10` 至 `12`，公开文档未列出。使用这些额外取值前，核对目标环境的购买规则。

## 常用可选属性

均位于该资源的 `Properties` 下；仅在用户明确要求或场景必需时填写，不主动补齐可选默认值。

| 属性 | 类型 | 说明与约束 |
| --- | --- | --- |
| `Engine` | string | 数据库类型，默认 `selectdb`；可选而非必填，用户未要求时不主动写入该默认值。 |
| `AccountPassword` | string | 实例登录账号密码，账号名固定为 `admin`，不支持自定义账号名；须满足下方 AllowedPattern。建议经参数传入并按共享参数规范设置 `NoEcho: true`，避免明文硬编码。 |
| `Period` / `UsedTime` | string / integer | 预付费配套字段，约束见条件约束节。 |
| `SecurityIPList` | list | 实例默认 IP 白名单，完整路径 `Properties.SecurityIPList`，长度 1–1000，每项为字符串。仅允许业务所需来源。 |
| `Tags` | list | key/value 键值对标签列表，最多 20 个（长度 1–20），完整路径 `Properties.Tags`；每项为对象，含必填 `Key`（string）与可选 `Value`（string）。 |
| `DBInstanceDescription` | string | 实例备注信息。 |
| `ConnectionString` | string | 数据库连接地址（输入属性），区别于输出属性 `VpcConnectionString`。 |
| `ResourceGroupId` | string | 资源组 ID。 |

`AccountPassword` 的 AllowedPattern：

```text
^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)(?=.*[!@#$%^&*()_+-=]).{8,32}$
```

即长度 8–32 位，且同时包含小写字母、大写字母、数字和 `!@#$%^&*()_+-=` 中的特殊字符。

## 输出属性与引用规则

- `Fn::GetAtt` 已核实输出属性：`DBInstanceId`（实例 ID）、`VpcConnectionString`（VPC 连接地址）。输出属性列表之外的名称不得用于 `Fn::GetAtt`；其他属性未经确认，使用前查询官方 schema。
- `Ref` 对该资源的返回值未在离线摘要中给出；需要时查官方资源文档，不要假设 `Ref` 等价于返回 `DBInstanceId`。
- `Ref` 的合法目标：模板中已声明的资源、已声明的参数，或 ROS 支持的伪参数。
- `Fn::GetAtt` 只能获取已声明资源的合法属性，形如 `{"Fn::GetAtt": ["<资源逻辑ID>", "<属性名>"]}`；第一个元素必须是 `Resources` 中已声明的资源逻辑 ID，参数与伪参数不能作为被取属性的目标；第二个元素必须在该资源支持的输出属性列表内。两个运算符的合法目标集合不同，不得合并混用。
- 用户明确指定的资源逻辑 ID 应逐字保留，`Ref` / `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用示例名称替代。本条为通用规则，适用于任何用户指定命名；本页不固化任何具体场景的逻辑 ID。

下节示例展示必填属性、条件与 `Fn::GetAtt` 输出的完整结构。

## 条件创建通用模式

按环境开关控制是否创建实例属于场景需求，不得推广为产品全局限制。条件定义在 `Conditions`（如用 `Fn::Equals` 比较 `Ref` 参数与期望值）；资源级条件写在资源对象的 `Condition` 字段（与 `Type`、`Properties` 同级，不在 `Properties` 内）；输出条件写在 `Outputs.<输出名>.Condition`（与 `Value` 同级）。条件名必须与 `Conditions` 中定义一致，带条件的资源与引用它的输出应挂同一条件。以下示例按参数开关创建按量付费实例。

```json
{
  "ROSTemplateFormatVersion": "2015-09-01",
  "Parameters": {
    "CreateInstance": {
      "Type": "String",
      "AllowedValues": [
        "Yes",
        "No"
      ]
    },
    "CacheSize": {
      "Type": "Number",
      "MinValue": 100,
      "MaxValue": 4000
    },
    "DBInstanceClass": {
      "Type": "String"
    },
    "EngineVersion": {
      "Type": "String",
      "AllowedValues": [
        "4.0",
        "4.1"
      ]
    },
    "VpcId": {
      "Type": "String"
    },
    "VSwitchId": {
      "Type": "String"
    },
    "ZoneId": {
      "Type": "String"
    }
  },
  "Conditions": {
    "CreateSelectDB": {
      "Fn::Equals": [
        {
          "Ref": "CreateInstance"
        },
        "Yes"
      ]
    }
  },
  "Resources": {
    "SelectDB": {
      "Type": "ALIYUN::SELECTDB::DBInstance",
      "Properties": {
        "ChargeType": "Postpaid",
        "CacheSize": {
          "Ref": "CacheSize"
        },
        "DBInstanceClass": {
          "Ref": "DBInstanceClass"
        },
        "EngineVersion": {
          "Ref": "EngineVersion"
        },
        "VpcId": {
          "Ref": "VpcId"
        },
        "VSwitchId": {
          "Ref": "VSwitchId"
        },
        "ZoneId": {
          "Ref": "ZoneId"
        }
      },
      "Condition": "CreateSelectDB"
    }
  },
  "Outputs": {
    "SelectDBId": {
      "Label": "SelectDB 实例 ID",
      "Value": {
        "Fn::GetAtt": [
          "SelectDB",
          "DBInstanceId"
        ]
      },
      "Condition": "CreateSelectDB"
    }
  }
}
```

## 模板编写通用约束

- 生成或修改业务模板时，仅补充用户要求、必填或条件必填的属性，不主动补齐可选属性的默认值（如 `Engine`）；可选能力（如白名单、标签、资源组）仅在用户要求时启用，并满足上文对应约束。
- 用户明确指定的属性值即使等于服务默认值，也要显式写入对应 ROS 属性；用户指定的命名及未授权改动的部分必须保留。
- 修改既有模板时，本页资源约束只适用于 `ALIYUN::SELECTDB::DBInstance`，不据此删除既有非目标资源；模板中其他资源类型的字段约束须查各自官方 schema，不得据本页推断。
- `AssociationProperty` / `AssociationPropertyMetadata` 位于 `Parameters` 下对应参数的定义内。用户明确指定元数据字段和值时，只按指定内容逐项填写，不自行添加未指定的元数据；未指定时按共享参数规范 knowledge://clouds/aliyun/products/ros/template-parameters.md 配置（该页要求参数添加 AssociationProperty 并提供高频参考表，如可用区 `ALIYUN::ECS::ZoneId`、VPC `ALIYUN::ECS::VPC::VPCId`、交换机 `ALIYUN::VPC::VSwitch::VSwitchId`）；不在表中的取值用 `aliyun_doc_search` 搜索 ROS 文档获取，不得凭记忆虚构关联属性标识；搜索不可用或查无已核实条目时，省略该参数的 `AssociationProperty` / `AssociationPropertyMetadata` 并在交付说明中注明未核实，宁缺勿造。
- 要求“所有参数由调用方提供”时，参数不设置 `Default`；敏感参数设置 `NoEcho: true`（共享参数规范）。
- 任务必需但未确认的字段，先查询目标官方 schema；仍无法确认时在交付说明中明示，不写入未经核实的参数值、部署能力或云端执行结果。

## 查询顺序与重试

1. 先读本页获取已核实的字段与约束。
2. 未覆盖字段、版本差异、嵌套结构 → 查询 ROS 官方 schema。工具名以当前环境实际工具列表为准，不得调用列表中不存在的工具：提供 `aliyun_api` 执行工具时用 `aliyun_api(product="ros", action="GetResourceType", params={"ResourceType": "ALIYUN::SELECTDB::DBInstance"})`（ResourceType 经 `params` 传入，不显式设置 style/method/pathname）；仅提供 API 元数据工具 `aliyun_api_doc` 时改用它查询同一 API（product="ros"、action="GetResourceType"，可带 version、detail；ResourceType 等其余入参以该工具自身 schema 为准，不得臆造）；文档检索用 `aliyun_doc_search`（keywords="ALIYUN::SELECTDB::DBInstance"，category_id=28850）。
3. 临时性失败（如 "API metadata temporarily unavailable"、DNS 解析失败）不等于 API 不受支持：短暂等待后对同一调用重试一次；仍失败则如实报告临时故障，回退到本页与已核实的离线知识并标注未确认字段，不得凭记忆补写字段。
4. 规格取值 → `DescribeAllDBInstanceClass`；无法调用时以调用方输入为准并说明未核实。

## 易错差异

- `Engine` 是可选属性（默认 `selectdb`），不是必填；不要因“必须指定引擎”而主动写入默认值。
- `Period` 是 string（`Year`/`Month`），`UsedTime` 是 integer，勿混淆类型；二者仅对 `Prepaid` 生效，`Postpaid` 场景不应设置。
- `ConnectionString` 是可选输入属性，`VpcConnectionString` 是 `Fn::GetAtt` 输出属性，二者不可互换。
- `CacheSize` 低于 100 或高于 4000 均超出范围；摘要未注明单位，不要自行标注单位。
- `SecurityIPList` 的列表项是字符串，`Tags` 的列表项是包含 `Key` 和可选 `Value` 的对象。Length 约束作用于列表整体。
- `Ref` 与 `Fn::GetAtt` 合法目标不同：参数/伪参数可被 `Ref`，但不能作为 `Fn::GetAtt` 的资源目标。

## 必要校验与未覆盖项

交付前离线校验：

1. 模板写入后回读，确认可解析为 JSON，`ROSTemplateFormatVersion` 为 `2015-09-01`，资源 `Type` 拼写正确，顶层结构完整。
2. 逐项对照用户要求：资源类型与逻辑 ID、参数名与类型、每个 `Ref` / `Fn::GetAtt` 表达式、输出名与属性名、指定元数据；即使本页示例使用另一种有效写法，也按用户约束输出；用户指定的逻辑 ID、参数名及明确要求保留的内容逐字一致，未被改名或替换。
3. 七个必填属性齐全、类型正确；枚举、Range、Length、AllowedPattern 满足约束（`ChargeType`、`EngineVersion`、`CacheSize` 100–4000）；条件字段适用（`Period`/`UsedTime` 仅 Prepaid 且组合合法）。
4. 每个 `Ref` 目标为已声明参数、已声明资源或支持的伪参数；每个 `Fn::GetAtt` 第一个元素为已声明资源逻辑 ID，第二个元素在该资源输出列表内。
5. 使用条件创建时：条件名在 `Conditions` 中有定义，资源/输出级 `Condition` 拼写一致，带条件的资源与引用它的输出挂同一条件。
6. 不添加用户未要求的资源、输出或属性；参数元数据按[模板编写通用约束](#模板编写通用约束)中的元数据规则核对：用户指定时逐项照填、不自行添加，未指定时按共享参数规范配置。

无 ROS API 执行工具时只做本地解析与结构核对；不宣称已通过 ValidateTemplate、库存、权限、部署或运行时健康验证。离线校验仅覆盖语法与结构约束，不验证规格/可用区可售性，不得把离线核对宣称为云端校验或部署成功。

未覆盖项（生成前查官方文档/schema）：`Ref` 返回值、`CacheSize` 单位、`EngineVersion` `3.0` 可用性、规格/可用区/版本售卖组合。

## 官方来源

- ROS 资源文档（字段类型、必填性、约束与输出属性的离线摘要来源）：https://help.aliyun.com/zh/ros/developer-reference/aliyun-selectdb-dbinstance
- SelectDB API `DescribeAllDBInstanceClass`：查询最新实例规格列表（上述资源文档引用）。
- 共享参数规范 knowledge://clouds/aliyun/products/ros/template-parameters.md：AssociationProperty 高频参考表、NoEcho 与参数化要求的来源。
- 覆盖边界：本页仅依据上述离线摘录与已核实的共享规范整理，未包含云端执行验证；版本与规格可用性随时间变化，存疑时以官方 schema 复查为准。
