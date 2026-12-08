# 消息队列RocketMQ版（RocketMQ 5.x）ROS 资源参考

本页适用于消息队列RocketMQ版 5.x（`ROCKETMQ5`）原生 ROS 模板的生成与离线校验，覆盖 `ALIYUN::ROCKETMQ5::Instance`（创建实例）与 `DATASOURCE::ROCKETMQ5::Instance`（查询已有实例）两类资源，不覆盖 4.x 或其他系列。属性名、类型、枚举、长度约束与输出清单已逐项对照官方 ROS 资源文档的离线摘要核实（见文末「官方来源」）。本页只覆盖模板层面的资源声明、属性约束与引用关系，仅证明模板生成与离线校验，不构成对库存、权限、部署结果或运行时健康的验证。正文未覆盖的嵌套子字段、组合约束或版本差异，应先查询官方 schema（ROS `GetResourceType`）或对应资源文档再写入模板，无法确认时在交付说明中明示。

本页 Wiki 路径：`knowledge://clouds/aliyun/products/rocketmq/rocketmq.md`。

## 导航

- 产品知识与专题导航（产品归属不明时先查）：knowledge://clouds/aliyun/products/index.md
- ROS 模板最佳实践：knowledge://clouds/aliyun/products/ros/ros-template.md
- ROS 模板参数规范（参数化、NoEcho、AssociationProperty）：knowledge://clouds/aliyun/products/ros/template-parameters.md
- 本页章节：资源概览与相互关系、典型场景、两类资源的属性与输出、引用与命名通用规则、易错差异、必要校验与查询顺序、官方来源。

## 资源概览与相互关系

| 资源类型 | 用途 | 关键输入 | 可用输出属性（Fn::GetAtt） |
| --- | --- | --- | --- |
| `ALIYUN::ROCKETMQ5::Instance` | 创建并管理 RocketMQ 5.x 实例的生命周期资源 | 5 个必填 Properties（见下） | `InstanceId`、`InstanceName`、`InternetEndpoint`、`VpcEndpoint` |
| `DATASOURCE::ROCKETMQ5::Instance` | 按实例 ID 查询已有实例详细信息的只读数据源，不创建实例 | 必填 `InstanceId` | 27 个查询输出属性（见下） |

关系要点：

- 查询同模板创建的实例时，数据源的 `Properties.InstanceId` 应通过 `{"Fn::GetAtt": ["<实例逻辑ID>", "InstanceId"]}` 引用实例资源的输出属性，由此建立对实例资源的引用依赖，数据源在实例创建完成后解析。
- 查询不在本模板内创建的已有实例时，`InstanceId` 由已声明的 String 参数（`{"Ref": "<参数名>"}`）或字面量实例 ID 提供，不产生对栈内资源的依赖。
- 实例资源的 `Fn::GetAtt` 输出可直接供 Outputs 引用；数据源输出适合获取实例状态、网络与配置等描述性字段（如 `Status`、`InstanceName`、`Bid`）。Outputs 经 `Fn::GetAtt` 取值时，属性必须在目标资源的可用输出清单内；`Value` 中使用 `Ref` 时仍遵循下文 `Ref` 的合法目标规则（已声明资源、参数或支持的伪参数）。

## 典型场景：创建实例并查询供 Outputs 引用

本示例创建仅从 VPC 接入的 RocketMQ 5 实例，再通过数据源读取状态。调用方提供消息收发规格与既有网络 ID。

```json
{
  "ROSTemplateFormatVersion": "2015-09-01",
  "Parameters": {
    "MsgProcessSpec": {
      "Type": "String"
    },
    "VpcId": {
      "Type": "String"
    },
    "VSwitchId": {
      "Type": "String"
    }
  },
  "Resources": {
    "RocketMqInstance": {
      "Type": "ALIYUN::ROCKETMQ5::Instance",
      "Properties": {
        "InternetInfo": {
          "InternetSpec": "disable"
        },
        "ProductInfo": {
          "MsgProcessSpec": {
            "Ref": "MsgProcessSpec"
          }
        },
        "SeriesCode": "standard",
        "SubSeriesCode": "cluster_ha",
        "VpcInfo": {
          "VpcId": {
            "Ref": "VpcId"
          },
          "VSwitchId": {
            "Ref": "VSwitchId"
          }
        }
      }
    },
    "InstanceQuery": {
      "Type": "DATASOURCE::ROCKETMQ5::Instance",
      "Properties": {
        "InstanceId": {
          "Fn::GetAtt": [
            "RocketMqInstance",
            "InstanceId"
          ]
        }
      }
    }
  },
  "Outputs": {
    "InstanceStatus": {
      "Value": {
        "Fn::GetAtt": [
          "InstanceQuery",
          "Status"
        ]
      }
    }
  }
}
```

- 查询已有实例（不在本模板中创建）时，将 `InstanceId` 改为 `{"Ref": "<参数名>"}`（对应参数为 String 类型）或字面量实例 ID，其余结构不变。
- ROS 通用能力（非本产品强制要求）：资源与输出定义内可写 `Condition` 字段，配合 `Conditions` 中的 `Fn::Equals`（第一个操作数 `Ref` 某参数，第二个为比较值）按参数取值控制是否生效；是否使用条件由用户需求决定。

## ALIYUN::ROCKETMQ5::Instance（创建实例）

### 必填属性（Properties）

| 属性 | 类型 | 说明与约束 |
|---|---|---|
| InternetInfo | map | 公网配置信息。Properties 下的配置对象，子字段见下文「嵌套 map 属性」 |
| ProductInfo | map | 实例规格信息。Properties 下的配置对象，子字段见下文「嵌套 map 属性」 |
| SeriesCode | string | 实例主系列。AllowedValues：standard、professional、ultimate、dedicated、shared |
| SubSeriesCode | string | 实例子系列。AllowedValues：single_node、cluster_ha、serverless |
| VpcInfo | map | 私网（VPC）配置信息。Properties 下的配置对象，子字段见下文「嵌套 map 属性」 |

### 可选属性（Properties）

仅在用户要求或条件必填时写入，不主动补齐默认值。

| 属性 | 类型 | 约束与生效条件 |
|---|---|---|
| PaymentType | string | 付费类型。AllowedValues 为两组别名：按量付费 PayAsYouGo、PostPaid、PayOnDemand、Postpaid、PostPay、Postpay、POSTPAY、POST；包年包月 Subscription、PrePaid、Prepaid、PrePay、Prepay、PREPAY、PRE |
| Period | integer | 包年包月购买时长，与 PeriodUnit 搭配。AllowedValues：1、2、3、4、5、6、12、24、36；PeriodUnit=Month 时可取 1–6、12、24、36；PeriodUnit=Year 时可取 1–3 |
| PeriodUnit | string | 时长单位。AllowedValues：Month、Year |
| AutoRenew | boolean | 是否自动续费，仅当 PaymentType=Subscription 时生效 |
| AutoRenewPeriod | integer | 自动续费周期，单位：月。AllowedValues：1、2、3、6、12；仅在开启自动续费时有效 |
| InstanceName | string | 实例名称，长度 3–64 个字符 |
| Remark | string | 实例备注 |
| ResourceGroupId | string | 资源组 ID |

### 输出属性（Fn::GetAtt）

`InstanceId`、`InstanceName`、`InternetEndpoint`、`VpcEndpoint`（仅这 4 项）。该资源 `Ref` 的返回值未在离线摘要中给出，如需以 `Ref` 指向实例，先查官方 schema 确认其返回含义。

### 嵌套 map 属性

| 路径 | 约束 |
|---|---|
| `InternetInfo.InternetSpec` | 必填。`enable` 开启公网，`disable` 关闭公网。开启公网时检查白名单及计费类型。固定带宽计费才填写 `FlowOutBandwidth`（整数）。 |
| `ProductInfo.MsgProcessSpec` | 必填的消息收发规格。按地域和实例系列选取实际可用规格。按需配置消息保留时长、突发弹性等选项。 |
| `VpcInfo.VpcId` | 必填的 VPC ID。提供 `VSwitchId` 或 `VSwitchIds` 指定交换机，两者同时设置时使用 `VSwitchIds`。Serverless 配置还需要 `SecurityGroupId`。 |

## DATASOURCE::ROCKETMQ5::Instance（查询已有实例）

### 属性（Properties）

| 属性 | 类型 | 必填 | 说明与约束 |
|---|---|---|---|
| InstanceId | string | 是 | 要查询的实例 ID，须指向已有实例（参数传入或同模板实例资源的输出） |
| RefreshOptions | string | 否 | `Never`（默认）在栈更新时不刷新数据源，`Always` 会重新查询 |

### 输出属性（Fn::GetAtt）

AccountInfo、AclInfo、Bid、CommodityCode、CreateTime、ExpireTime、ExtConfig、GroupCount、InstanceId、InstanceName、InstanceQuotas、NetworkInfo、PaymentType、ProductInfo、ReleaseTime、Remark、ResourceGroupId、SeriesCode、ServiceCode、Software、StartTime、Status、SubSeriesCode、Tags、TopicCount、UpdateTime、UserId（共 27 项）。经 `Fn::GetAtt` 从该数据源取值时，只能使用上述已列出的属性名。

对象/列表类输出（如 AccountInfo、AclInfo、ExtConfig、InstanceQuotas、NetworkInfo、ProductInfo、Software、Tags）的内部结构未在离线摘要中给出；需要取子字段时查询官方数据源文档确认完整属性路径，不得凭 API/SDK 返回参数推断 ROS 层级。

## 引用与命名通用规则

- 逻辑 ID 逐字保留：用户明确指定的资源逻辑 ID、参数名与输出名必须逐字保留，`Ref` / `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用示例名称替代。
- `Ref` 的合法目标：已声明资源、已声明参数或支持的 ROS 伪参数。
- `Fn::GetAtt` 的合法目标：只能是已声明资源的合法输出属性（第一个元素为资源逻辑 ID，第二个为该资源类型支持的输出属性名，且属性必须在其可用输出清单内）；参数和伪参数不能作为被取属性的资源。两个运算符的合法目标集合不同，不得混用或合并为同一组规则。
- 属性补齐边界：生成或修改业务模板时，仅补充用户要求、必填或条件必填的属性，不主动补齐可选默认值；常用可选能力可按本页介绍并说明启用条件。
- 保留用户指定内容：用户指定的命名及未授权改动的部分必须保留；本页资源类型约束只适用于涉及的资源，不得据此删除模板中既有的非目标资源；具体场景中的资源选择、条件开关等不构成产品全局限制。
- 显式落实用户选择：用户以文字指定的资源模式、版本或规格要落实到对应 ROS 属性，即使等于服务默认值也显式写入；用户明确指定的参数元数据（如 `AssociationProperty`、`AssociationPropertyMetadata`、`NoEcho`）位于 `Parameters` 下对应参数的定义内，只按指定字段和值填写，不写入 Resources；用户明确指定的参数约束（如 `AllowedValues` 的取值与顺序）逐字落实，不擅自重排、增删或替换。
- 未确认字段：任务必需但本页未覆盖的字段应查询目标官方 schema（ROS `GetResourceType` 或官方资源文档）；仍无法确认则在交付说明中说明，不写入未经核实的参数取值、规格地域范围或云端部署结果。

## 易错差异

- 两类资源的输出属性集不同：`InternetEndpoint`、`VpcEndpoint` 只能从 `ALIYUN::ROCKETMQ5::Instance` 获取；`Bid`、`Status`、`NetworkInfo` 等查询属性仅属于 `DATASOURCE::ROCKETMQ5::Instance`；`InstanceId`、`InstanceName` 两者均有。写 `Fn::GetAtt` 前逐项核对属性属于目标资源类型的输出列表，对实例资源取查询类属性会导致 `Fn::GetAtt` 非法。
- 数据源不创建实例；`InstanceId` 必填且必须指向已有实例。
- 条件生效链：`AutoRenew` 仅在 `PaymentType=Subscription` 时生效；`AutoRenewPeriod` 仅在开启自动续费时有效；`Period`/`PeriodUnit` 用于订阅时长与单位。

## 必要校验与查询顺序

离线校验（生成后逐项执行）：

1. 回读模板并做 JSON 解析，确认结构完整。
2. `Type` 字符串拼写精确；必填 Properties 齐全；枚举值在 AllowedValues 内；`InstanceName` 长度 3–64；条件必填属性满足生效条件。
3. 引用表达式逐项核对：`Ref` 目标为已声明资源/参数/支持的伪参数；`Fn::GetAtt` 目标为已声明资源且属性在其输出清单内；用户指定的逻辑 ID、参数名逐字一致。
4. 仅包含用户要求、必填或条件必填的属性，无擅自添加的可选默认值。

任务要求在线校验且工具可用时，可调用 `aliyun_api(product="ros", action="ValidateTemplate", params={"TemplateURL": <模板文件路径>})` 做官方模板校验；校验失败时分析错误原因，必要时查 `GetResourceType` schema，修复后重试（最多 5 轮）。纯离线任务完成上述离线校验即可，不发起在线调用。

按地域和实例系列核对消息收发规格。查询返回的 `AccountInfo` 等详细对象时，避免把潜在敏感值直接写入栈输出。

查询顺序与临时失败重试：

1. 先读本页、导航页与随任务提供的离线官方摘要，获取已核实的资源关系与约束。
2. 需要嵌套子字段、组合约束或版本差异时，用 `aliyun_api(product="ros", action="GetResourceType", params={"ResourceType": "<资源类型>"})` 查询官方 schema（工具名为 `aliyun_api`，ROS 的参数键为 `ResourceType`）；或用 `aliyun_doc_search`（ROS 传 category_id=28850）检索官方资源文档；摘要仍不够且网络可用时，用 `web_fetch` 获取完整官方文档。
3. 工具返回「临时不可用」或 DNS 解析失败等网络错误时：短暂等待后对同一调用重试一次；仍失败则如实报告临时失败，并基于已核实的离线知识继续，不得把临时失败当作 API 不支持，也不得编造 schema 内容。
4. 来源 URL 仅记录出处；离线环境下不尝试网络抓取。

## 官方来源

- ALIYUN::ROCKETMQ5::Instance：https://help.aliyun.com/zh/ros/developer-reference/aliyun-rocketmq5-instance#concept-8fc6fdb
- DATASOURCE::ROCKETMQ5::Instance：https://help.aliyun.com/zh/ros/developer-reference/datasource-rocketmq5-instance
