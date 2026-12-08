# 开放搜索向量检索版/召回引擎版（SearchEngine）ROS 参考

本页路径：`knowledge://clouds/aliyun/products/searchengine/searchengine.md`。适用于在 ROS 模板中声明、配置开放搜索向量检索版/召回引擎版实例，以及查询已有实例；覆盖资源类型 `ALIYUN::SearchEngine::Instance` 与 `DATASOURCE::SearchEngine::Instances`。文中资源约束仅适用于这两类资源，不据此增删模板中的其他资源，也不推广为产品全局限制。本页仅支撑模板生成与离线校验，不代表库存、规格可售、权限、部署或运行时健康已验证。字段与取值依据随任务提供的离线官方摘要（ROS 资源目录与 `GetResourceType` 属性摘要，来源见文末）；通用模板编写指南见 [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)。

## 导航

- [资源关系与属性层级](#资源关系与属性层级)
- [ALIYUN::SearchEngine::Instance 字段与约束](#aliyunsearchengineinstance-字段与约束)
- [DATASOURCE::SearchEngine::Instances 字段与输出](#datasourcesearchengineinstances-字段与输出)
- [引用与模板编写通用规则](#引用与模板编写通用规则)
- [易错差异](#易错差异)
- [创建实例与条件查询示例](#创建实例与条件查询示例)
- [查询顺序与离线校验](#查询顺序与离线校验)
- [官方来源](#官方来源)

## 资源关系与属性层级

- `ALIYUN::SearchEngine::Instance`：创建并管理一个搜索引擎实例，部署在专有网络中；`Properties.VpcId` 指定 VPC，`Properties.VSwitchId` 指定该 VPC 内的交换机，两者必须匹配。创建后可通过 `Fn::GetAtt` 获取 `Endpoint`、`InstanceId`。
- `DATASOURCE::SearchEngine::Instances`：只读查询已存在的实例，不创建实例；可按 `Properties.InstanceId` 或 `Properties.ResourceGroupId` 过滤，输出 `InstanceIds`、`Instances` 供其他资源引用。两类资源相互独立，数据源不是创建实例的前置依赖。
- 网络依赖：`VpcId`、`VSwitchId` 填已有 VPC/交换机 ID，可 `Ref` 模板中已声明的 `ALIYUN::ECS::VPC`、`ALIYUN::ECS::VSwitch` 资源或相应参数（这两个网络资源类型见 [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)）；网络 ID 由参数传入时，不要求在同一模板中声明 VPC/交换机资源。
- 创建与查询的衔接：实例的输出属性 `InstanceId` 可作为数据源输入属性 `InstanceId` 的取值；也可仅用数据源查询既有实例并把结果写入输出。数据源查询可配合 `Conditions` 按参数选择性执行，需要条件化的资源与输出关联同一条件。
- 属性层级：输入字段一律位于资源的 `Properties` 下（完整路径 `Resources.<LogicalId>.Properties.<属性名>`）；本页两类资源的已核实输入字段均为 `Properties` 的直接子键，无嵌套配置对象。`Endpoint`、`InstanceId`、`InstanceIds`、`Instances` 是资源输出属性，只能通过 `Fn::GetAtt ["<LogicalId>", "<输出属性>"]` 获取，不得写入 `Properties`。`Instances` 列表项的内部字段未在离线摘要中展开，需要引用时先查官方 datasource 文档，不得凭字段名或 API/SDK 返回结构推断 ROS 层级。

## ALIYUN::SearchEngine::Instance 字段与约束

以下属性均位于该资源 `Properties` 下，按离线官方摘要全部必填；其他部署模式的条件必选项以对应资源定义（`GetResourceType` / 官方资源文档）为准，不得凭本表字段名推断，不预设未确认的取值。

| 属性 | 类型 | 必填 | 约束 |
| --- | --- | --- | --- |
| `ChargeType` | string | 是 | 计费方式，官方有效值 `POSTPAY`（按量付费）；`AllowedValues`：`PayAsYouGo`、`PostPaid`、`PayOnDemand`、`Postpaid`、`PostPay`、`Postpay`、`POSTPAY`、`POST`。预付费类取值不在允许列表，不得写入 |
| `UserName` | string | 是 | 实例用户名：字母开头，可含大小写字母、数字、下划线，长度 1–30（Length Min 1 / Max 30） |
| `Password` | string | 是 | 实例密码：仅支持小写字母和数字，长度 6–8 位。经无默认值的 String 参数传入，并设置 `NoEcho: true` |
| `QrsNum` | integer | 是 | 查询节点数量，Range Min 1 |
| `QrsSpec` | string | 是 | 查询节点规格；规格枚举未在摘要中给出，取值前查询官方 schema |
| `SearcherNum` | integer | 是 | 数据节点数量，Range Min 1 |
| `SearcherSpec` | string | 是 | 数据节点规格；规格枚举未在摘要中给出，取值前查询官方 schema |
| `SearcherDocSize` | integer | 是 | 单个数据节点存储容量；摘要未给出单位与范围，需要时查询官方定义确认 |
| `VpcId` | string | 是 | 已有 VPC 的 ID |
| `VSwitchId` | string | 是 | 已有交换机（vSwitch）的 ID，应属于 `VpcId` 指定的 VPC |

- 可用输出属性（`Fn::GetAtt` 合法目标）：`Endpoint`、`InstanceId`。
- 参数化惯例：integer 属性常由 `Type: Number` 参数经 `Ref` 传入，确保传入整数值；string 属性由 `Type: String` 参数传入；密码类参数按任务要求设置 `NoEcho: true`。

## DATASOURCE::SearchEngine::Instances 字段与输出

以下属性均位于该数据源 `Properties` 下，全部可选：

| 属性 | 类型 | 必填 | 约束 |
| --- | --- | --- | --- |
| `InstanceId` | string | 否 | 按实例 ID 过滤 |
| `ResourceGroupId` | string | 否 | 按资源组 ID 过滤 |
| `RefreshOptions` | string | 否 | 栈更新时数据源资源的刷新策略，`AllowedValues`：`Always`、`Never`；`Always` 在每次栈更新时刷新，`Never` 在栈更新时不刷新，默认 `Never` |

- 可用输出属性（`Fn::GetAtt` 合法目标）：`InstanceIds`（实例 ID 列表）、`Instances`（实例详情列表；嵌套子字段以官方 schema 为准，见上文属性层级）。
- 易混淆：`InstanceId` 是该资源的输入属性，不是输出属性；获取实例 ID 列表必须用 `InstanceIds`。
- 可选能力仅在用户要求或条件必填时写入：`RefreshOptions` 只在用户需要指定栈更新刷新策略时填写，`ResourceGroupId` 只在用户要求按资源组过滤时填写。

## 引用与模板编写通用规则

1. 用户命名逐字保留：用户明确指定的资源逻辑 ID、参数名、输出名必须逐字保留；`Ref` / `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用示例名称替代。用户指定命名及未授权改动的部分必须保留。
2. 引用目标分别核对（两个运算符的合法目标集合不同，不得合并为同一组规则）：
   - `Ref`：可以引用已声明资源、已声明参数或支持的 ROS 伪参数（如 `ALIYUN::Region`）。
   - `Fn::GetAtt`：只能获取已声明资源的合法输出属性（见各资源的输出属性列表）；参数或伪参数不能作为被取属性的资源。
3. 属性最小化：生成或修改业务模板时，仅补充用户要求、必填或条件必填的属性，不主动补齐可选默认值；可介绍常用可选能力（如数据源过滤、`RefreshOptions`）并说明启用条件。
4. 显式落实：用户明确要求写入的取值，以及以文字指定的资源模式、版本或规格，要落实到对应 ROS 属性，即使等于服务默认值也显式写入；用户明确选择默认或自定义配套云服务时，将选择写入对应 ROS 属性并在回读时确认无遗漏。
5. 参数与输出元数据：`AssociationProperty`、`AssociationPropertyMetadata` 位于 `Parameters` 下对应参数的定义内，只按用户明确指定的字段和值填写；它们属于参数元数据，不改变资源输入字段本身。参数、输出的通用元数据规范见 [模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md) 与 [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)。
6. 条件启用：环境选择类需求用 String 参数加 `AllowedValues`（顺序与取值按用户指定）；`Conditions` 中用 `Fn::Equals`，第一个操作数 `Ref` 该参数，第二个操作数为对应环境字面值；需要条件化的资源与输出挂同一 `Condition`。用户要求参数全部由调用方提供时，不为参数写 `Default`（无 `Default` 的参数即必填输入）。
7. 未确认字段：任务必需但未确认的字段应查询目标官方 schema（优先 ROS `GetResourceType`，再查官方文档）；无法确认则在交付说明中明确，不编造取值。

## 易错差异

- `ChargeType` 只接受 `POSTPAY` 及其允许的后付费别名；摘要未列出预付费取值，不得凭其他产品经验写入 `PREPAY` 等值，写入会校验失败，确需预付费时先查官方 schema。
- `Password` 与 `UserName` 约束不同：前者仅小写字母与数字、6–8 位，比常见 ECS 密码规则更严；后者字母开头、可含大小写字母/数字/下划线、1–30 位。勿混用，勿套用其他产品的密码复杂度约束。
- `QrsNum`、`SearcherNum`、`SearcherDocSize` 为 integer，前两者最小值 1；参数化时用 `Number` 而非 `String`，并确保传入整数值。`QrsSpec`、`SearcherSpec` 的规格枚举与 `SearcherDocSize` 的单位、范围未在摘要中给出，不要虚构，按需查官方定义。
- 实例输出为 `InstanceId`/`Endpoint`，数据源输出为 `InstanceIds`/`Instances`，勿混用；输出属性不是 `Properties` 输入。不要把数据源的输入属性名（如 `InstanceId`）当作其 `Fn::GetAtt` 输出属性；实例 ID 列表的输出是 `InstanceIds`。`Instances` 列表项字段不要凭 API 返回推断。
- 产品名中的「向量检索版/召回引擎版」是版本描述；离线摘要未提供版本选择属性，不得据此发明 schema 中不存在的属性。题面明确要求落实的版本或规格，须先核对官方 schema 中的对应属性再写入。

## 创建实例与条件查询示例

下例声明按量付费实例，规格、容量、网络和凭证由调用方提供。密码参数无默认值。

```json
{
  "ROSTemplateFormatVersion": "2015-09-01",
  "Parameters": {
    "UserName": {
      "Type": "String"
    },
    "SearchPassword": {
      "Type": "String",
      "NoEcho": true
    },
    "QrsNum": {
      "Type": "Number",
      "MinValue": 1
    },
    "QrsSpec": {
      "Type": "String"
    },
    "SearcherNum": {
      "Type": "Number",
      "MinValue": 1
    },
    "SearcherSpec": {
      "Type": "String"
    },
    "SearcherDocSize": {
      "Type": "Number"
    },
    "VpcId": {
      "Type": "String"
    },
    "VSwitchId": {
      "Type": "String"
    }
  },
  "Resources": {
    "SearchInstance": {
      "Type": "ALIYUN::SearchEngine::Instance",
      "Properties": {
        "ChargeType": "POSTPAY",
        "Password": {
          "Ref": "SearchPassword"
        },
        "UserName": {
          "Ref": "UserName"
        },
        "QrsNum": {
          "Ref": "QrsNum"
        },
        "QrsSpec": {
          "Ref": "QrsSpec"
        },
        "SearcherNum": {
          "Ref": "SearcherNum"
        },
        "SearcherSpec": {
          "Ref": "SearcherSpec"
        },
        "SearcherDocSize": {
          "Ref": "SearcherDocSize"
        },
        "VpcId": {
          "Ref": "VpcId"
        },
        "VSwitchId": {
          "Ref": "VSwitchId"
        }
      }
    }
  },
  "Outputs": {
    "SearchInstanceId": {
      "Label": "搜索引擎实例 ID",
      "Value": {
        "Fn::GetAtt": [
          "SearchInstance",
          "InstanceId"
        ]
      }
    }
  }
}
```

以下独立模板按开关查询已有实例。

```json
{
  "ROSTemplateFormatVersion": "2015-09-01",
  "Parameters": {
    "QueryEnabled": {
      "Type": "String",
      "AllowedValues": [
        "Yes",
        "No"
      ]
    },
    "InstanceId": {
      "Type": "String"
    }
  },
  "Conditions": {
    "QueryInstances": {
      "Fn::Equals": [
        {
          "Ref": "QueryEnabled"
        },
        "Yes"
      ]
    }
  },
  "Resources": {
    "SearchInstances": {
      "Type": "DATASOURCE::SearchEngine::Instances",
      "Properties": {
        "InstanceId": {
          "Ref": "InstanceId"
        }
      },
      "Condition": "QueryInstances"
    }
  },
  "Outputs": {
    "InstanceIds": {
      "Label": "匹配的实例 ID",
      "Value": {
        "Fn::GetAtt": [
          "SearchInstances",
          "InstanceIds"
        ]
      },
      "Condition": "QueryInstances"
    }
  }
}
```

- 输出挂 `Condition` 时，其 `Fn::GetAtt` 目标资源应挂同一条件，避免资源未创建时输出取属性失败。
- 获取已创建实例的连接地址或实例 ID（局部表达式）：`{"Fn::GetAtt": ["<InstanceLogicalId>", "Endpoint"]}`、`{"Fn::GetAtt": ["<InstanceLogicalId>", "InstanceId"]}`，其中 `<InstanceLogicalId>` 必须是已声明的 `ALIYUN::SearchEngine::Instance` 资源。

## 查询顺序与离线校验

1. 查找顺序：先查本页字段约束；字段未覆盖、规格枚举缺失或版本存疑时，查询目标官方 schema（ROS `GetResourceType`，指定目标资源类型）或文末官方文档核实；无法确认时明确说明，不得凭印象补值。
2. 瞬时故障处理：在线元数据或文档搜索临时不可用（服务瞬时不可用、域名解析失败如 `Temporary failure in name resolution` 等）时，短暂等待后对同一调用重试一次；仍失败则如实报告瞬时故障，回退到已核实的离线官方资料并标注待确认项，不得把临时故障当作接口不受支持，也不得虚构取值或反复重试网络检索。
3. JSON 可解析：模板写盘后回读并验证可解析（如用 Python `json.load`）；`ROSTemplateFormatVersion` 为 `2015-09-01`。
4. 逐项核对：用户指定的逻辑 ID、参数名、输出名与引用表达式逐字一致；必填属性齐全且类型匹配，枚举、范围、长度约束满足；每个 `Ref` 目标为已声明资源、参数或支持的伪参数；每个 `Fn::GetAtt` 的资源已声明且属性在其输出属性列表内；`Condition` 名已在 `Conditions` 中定义且资源与输出一致；参数 `AllowedValues` 的顺序与取值符合用户指定；参数元数据（如 `NoEcho`）按题面复核；回读模板确认无遗漏、无多余资源或属性。
5. 范围声明：以上仅证明模板生成与离线校验，不宣称库存、权限、部署或运行时健康已验证。

## 官方来源

- `ALIYUN::SearchEngine::Instance`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-searchengine-instance#concept-af82769
- `DATASOURCE::SearchEngine::Instances`：https://help.aliyun.com/zh/ros/developer-reference/datasource-searchengine-instances#concept-5dc1ec6
- 字段、类型、枚举与范围依据官方资源文档及 `GetResourceType` 属性摘要整理，URL 记录出处；本页不复制完整 schema，未覆盖字段与版本差异在使用时查询目标官方 schema 确认。
