# 云原生多模数据库 Lindorm

本页地址：`knowledge://clouds/aliyun/products/lindorm/lindorm.md`。适用于在 ROS 模板（`ROSTemplateFormatVersion: "2015-09-01"`）中创建云原生多模数据库 Lindorm 实例、查询实例信息，以及编写或修改相关模板的场景，覆盖 `ALIYUN::Lindorm::Instance` 与 `DATASOURCE::Lindorm::Instances` 的用途、关键属性、返回值与离线校验要点。字段名、类型、枚举与范围以官方 ROS 资源文档与 `GetResourceType` 属性摘要为准（来源见文末）；摘要中被截断或未覆盖的细节，使用前须核对官方 schema。本页仅支撑模板生成与离线校验，不宣称库存、权限、部署或运行时健康已验证。

## 导航

| 资源类型 | 用途 | 关键输出（Fn::GetAtt） |
| --- | --- | --- |
| `ALIYUN::Lindorm::Instance` | 创建 Lindorm 实例 | `AuthInfos`、`InstanceId`、`JdbcUrlList` |
| `DATASOURCE::Lindorm::Instances` | 按条件查询实例信息 | `InstanceIds`、`Instances` |

- 资源关系、依赖表达与易错点：见「资源关系与易错点」。
- 字段约束与返回值：见两个资源小节。
- 典型场景（先创建实例、再按 ID 查询）：见「典型场景」。
- 逻辑 ID 保留、引用规则、属性填写边界：见「模板编写通用规则」。
- 交付前校验、查询顺序与临时故障重试：见「校验与重试指引」。

## 资源关系与易错点

- `ALIYUN::Lindorm::Instance` 创建实例，输出属性含 `InstanceId`；`DATASOURCE::Lindorm::Instances` 查询已有实例，输出属性为 `InstanceIds`、`Instances`。
- 数据源查询依赖实例创建完成：在数据源属性中通过 `Ref` / `Fn::GetAtt` 引用实例资源或其输出即建立隐式依赖，也可用 `DependsOn` 显式声明；查询栈外已有实例时不需要该依赖。
- 按 ID 精确查询用数据源输入属性 `InstanceIds`（列表，最多 20 项）；按名称模糊查询用 `QueryStr`（字符串关键字，可经 `Ref` 引用模板参数由调用方传入）。
- 实例的 `InstanceId` 与数据源的 `InstanceIds`、`Instances` 均可在 `Outputs` 中通过 `Fn::GetAtt` 引用。
- 易错点：数据源的输入属性 `InstanceIds`（位于 `Properties`，按 ID 过滤）与输出属性 `InstanceIds`（经 `Fn::GetAtt` 获取的查询结果）同名但层级不同；`QueryStr` 是实例名称关键词模糊搜索，不是按 ID 查询。

## ALIYUN::Lindorm::Instance（创建实例）

用途：创建云原生多模数据库 Lindorm 实例。下列属性均位于资源的 `Properties` 下；必填性以官方文档核实为准。

### 必填属性

| 属性 | 类型 | 约束 |
| --- | --- | --- |
| `DiskCategory` | string | 存储类型，AllowedValues：`capacity_cloud_storage`、`cloud_efficiency`、`cloud_ssd`、`local_hdd_pro`、`local_ssd_pro`；官方描述中 `cloud_efficiency` 为标准型存储，其余取值含义以官方文档为准 |
| `InstanceName` | string | 实例名称 |
| `VpcId` | string | 实例所属 VPC 的 ID |

### 条件相关属性

- `CoreSpec`（string，可选）：`DiskCategory` 为 `local_ssd_pro` / `local_hdd_pro` 时的节点规格；是否条件必填及完整规格约束在来源摘要中被截断，以官方文档为准。
- `InstanceChargeType`（string，可选）：计费方式，语义值 `PREPAY`（包年包月）/ `POSTPAY`（按量付费），默认 `POSTPAY`；AllowedValues 含别名：`PayAsYouGo`、`PostPaid`、`PayOnDemand`、`Postpaid`、`PostPay`、`Postpay`、`POSTPAY`、`POST`、`Subscription`、`PrePaid`、`Prepaid`、`PrePay`、`Prepay`、`PREPAY`、`PRE`。
- `Period`（integer，可选）：订阅购买时长，AllowedValues：1、2、3、4、5、6、7、8、9、12、24、36；合法取值依赖 `PeriodUnit`，有效组合以官方文档为准。
- `PeriodUnit`（string，可选）：计费周期单位，AllowedValues：`Month`、`Year`、`month`、`year`。选择订阅计费时按官方 schema 确认 `Period` / `PeriodUnit` 的必填性。
- `LindormNum`（integer，可选）：宽表引擎节点数，schema Range 0–400；官方描述单可用区实例为 0–90，多可用区分档以官方文档为准。
- `FilestoreNum`（integer，可选，Range 0–60）、`TsdbNum`（integer，可选，Range 0–32）：官方描述称有效取值依赖计费方式（描述使用 PayType 措辞且被截断，分档以官方文档为准）。

层级注意：官方摘要描述中提及的 `PayType` 未出现在属性列表中，本资源计费属性名为 `InstanceChargeType`；不得凭 API/SDK 参数名推断 ROS 属性名或层级。

### 其他可选属性

仅在用户要求或条件必填时填写，不主动补齐默认值。每个引擎分别提供节点数量与节点规格两类属性；规格完整枚举在来源摘要中被截断，除示例外的取值须核对官方 schema。

| 属性 | 类型 | 约束/说明 |
| --- | --- | --- |
| `InstanceStorage` | integer | 实例存储容量，单位 GB；摘要未给出范围，需要时核对官方 schema |
| `ColdStorage` | integer | 冷存储容量，Range 800–1000000；不指定则不开启冷存储 |
| `LindormSpec` | string | 宽表引擎（LindormTable）节点规格；官方描述示例 `lindorm.g.xlarge`（每节点 4 独享 CPU 核、16 GB 内存） |
| `TsdbSpec` | string | 时序引擎（LindormTSDB）节点规格；官方描述示例同上 |
| `SolrNum` | integer | 搜索引擎（LindormSearch）节点数，Range 0–60 |
| `SolrSpec` | string | 搜索引擎节点规格；官方描述示例同上 |
| `StreamNum` | integer | 流引擎（LindormStream）节点数，Range 0–90 |
| `StreamSpec` | string | 流引擎节点规格；官方描述示例同上 |
| `FilestoreSpec` | string | 文件引擎（LindormDFS）节点规格；官方描述给出 `lindorm.c.xlarge`，完整约束以官方文档为准 |
| `VSwitchId` | string | 实例连接的交换机 ID |
| `ZoneId` | string | 可用区 ID |
| `SecurityIpList` | list | IP 白名单；列表项结构摘要未给出，须核对官方 schema |
| `ResourceGroupId` | string | 资源组 ID |
| `DeletionProtection` | boolean | 释放保护，默认 `false` |

### 输出属性（Fn::GetAtt）

`AuthInfos`（认证信息）、`InstanceId`（实例 ID）、`JdbcUrlList`（JDBC URL 列表）。来源摘要仅给出属性名，`AuthInfos` 与 `JdbcUrlList` 的内部结构未提供，需要时核对官方资源文档。

## DATASOURCE::Lindorm::Instances（查询实例）

用途：按条件查询已有 Lindorm 实例。所有查询属性均为可选过滤条件，位于 `Properties` 下，按需组合；不填查询条件时的默认行为以官方文档为准。

| 属性 | 类型 | 约束/说明 |
| --- | --- | --- |
| `InstanceIds` | list | 按实例 ID 列表精确过滤，Length 0–20 |
| `QueryStr` | string | 实例名称关键字，模糊搜索 |
| `ServiceType` | string | 实例类型，AllowedValues：`lindorm`、`lindorm_multizone`、`serverless_lindorm`、`lindorm_standalone`、`lts` |
| `SupportEngine` | integer | 按支持的引擎过滤：1=搜索引擎、2=时序引擎、4=宽表引擎；描述在此处被截断，其余取值与组合规则以官方文档为准 |
| `ResourceGroupId` | string | 按资源组 ID 过滤 |
| `Tags` | list | 按标签过滤，最多 5 项；列表项结构须核对官方 schema |
| `RefreshOptions` | string | 栈更新时数据源刷新策略，AllowedValues：`Always`（更新时刷新）、`Never`（更新时不刷新）；完整语义以官方文档为准 |

输出属性（`Fn::GetAtt`）：`InstanceIds`（查询到的实例 ID 列表）、`Instances`（实例详情列表）。`Instances` 的嵌套字段未在来源摘要中给出，需要时查询官方 schema，不得凭字段名推断层级。

依赖提示：查询同一模板内创建的实例时，通过 `Fn::GetAtt` 把实例 `InstanceId` 传入 `InstanceIds`（或用 `DependsOn`），确保查询在创建完成后执行。

## 典型场景：先创建实例，再按 ID 查询

用 ROS 模板创建 Lindorm 实例，再通过数据源按实例 ID 查询该实例信息，最后在 `Outputs` 中输出实例 ID 或查询结果。最短局部示例（占位符须替换为用户指定的逻辑 ID 与经核实的取值，不是完整模板答案）：

```json
{
  "Resources": {
    "<实例逻辑ID>": {
      "Type": "ALIYUN::Lindorm::Instance",
      "Properties": {
        "InstanceName": "<实例名称>",
        "VpcId": "<VPC ID>",
        "DiskCategory": "<官方枚举值>"
      }
    },
    "<数据源逻辑ID>": {
      "Type": "DATASOURCE::Lindorm::Instances",
      "Properties": {
        "InstanceIds": [{ "Fn::GetAtt": ["<实例逻辑ID>", "InstanceId"] }]
      }
    }
  },
  "Outputs": {
    "<输出名>": {
      "Value": { "Fn::GetAtt": ["<数据源逻辑ID>", "InstanceIds"] }
    }
  }
}
```

- `Fn::GetAtt` 引用实例输出即建立隐式依赖，保证查询发生在实例创建完成后；也可用 `DependsOn` 显式声明。
- `Outputs` 也可引用 `{"Fn::GetAtt": ["<实例逻辑ID>", "InstanceId"]}`。
- 若按名称模糊查询，将过滤条件改为 `QueryStr`；其结果同样经输出属性 `InstanceIds` 获取。
- 需要按参数取值启用/跳过资源时，可在 `Conditions` 中定义 `Fn::Equals`（如第一操作数 `Ref` 参数、第二操作数为对应字面量），并在资源与输出上通过 `Condition` 键关联同一条件。

## 模板编写通用规则

- 用户明确指定的资源逻辑 ID 必须逐字保留：`Ref` / `Fn::GetAtt` 引用这些资源时必须使用原 ID，不得自行改名、添加后缀或用示例名称替代。本条为通用规则，产品文档不固化任何具体场景的 ID；用户指定的命名及未授权改动的部分必须保留。
- `Ref` 的合法目标：已声明的资源、已声明的参数、支持的 ROS 伪参数；引用资源时建立对该资源的依赖。
- `Fn::GetAtt` 的合法目标：仅 `["<已声明资源逻辑ID>", "<该资源的合法输出属性>"]`，属性必须属于该资源文档列出的输出（如实例的 `InstanceId`、数据源的 `InstanceIds`）；参数与伪参数不能作为被取属性的资源。
- 两个运算符的合法目标不同，不得合并为同一组目标：取参数值用 `Ref`，`Fn::GetAtt` 不能取参数或伪参数的属性。
- 生成或修改业务模板时，仅补充用户要求、必填或条件必填的属性，不主动补齐可选属性的默认值；可选能力按启用条件介绍与填写（如 `ColdStorage` 指定即开启且不小于 800，本地盘 `DiskCategory` 关联 `CoreSpec`，订阅计费关联 `Period` / `PeriodUnit`）。
- 用户以文字明确指定的资源模式、版本或规格要落实到对应 ROS 属性，即使等于服务默认值也显式写入。
- 每个资源显式给出 `Properties`；属性按 ROS 层级写入，区分 Properties、配置对象与列表项；条件化资源或输出用 `Condition` 关联 `Conditions` 中定义的条件。
- 参数元数据 `AssociationProperty` / `AssociationPropertyMetadata` 位于 `Parameters` 下对应参数的定义内，仅按用户指定的字段与值填写。
- 参数必填性通过不设置 `Default` 表达：无 `Default` 的参数部署时必须由调用方提供取值；ROS 参数定义没有 `Required` 字段，不得自造 `"Required": true` 等非标准键标记必填。选填参数按共享参数规范设置 `Default`（`Default: null` 表示可跳过不填，见 [template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)）。
- 任务必需但未确认的字段应查询目标官方 schema（ROS `GetResourceType` 或官方资源文档）；无法确认时在交付说明中如实注明，不引入未核实的参数值、部署能力或云端结果。
- 知识库示例与用户明确约束冲突时，以用户约束为准；本页资源类型约束只适用于本次涉及的资源，不据此删除既有非目标资源；个别场景仅使用部分资源或属性，不构成产品全局限制。

## 校验与重试指引

交付前逐项核对：

- 必填核对：实例资源必须包含 `DiskCategory`、`InstanceName`、`VpcId`；`DiskCategory` 取值必须在枚举内。
- 范围核对：`ColdStorage` 800–1000000；`LindormNum` 0–400（单可用区 0–90）；`TsdbNum` 0–32；`SolrNum` 0–60；`StreamNum` 0–90；`FilestoreNum` 0–60；数据源 `InstanceIds` 长度 ≤20、`Tags` ≤5 项。
- 条件核对：订阅计费（`PREPAY`）下按官方 schema 确认 `Period` / `PeriodUnit` 的必填性与取值映射；本地盘类型下确认 `CoreSpec` 的条件要求。
- 引用核对：`Fn::GetAtt` 目标必须是已声明资源，属性必须在该资源输出列表内（实例：`InstanceId` / `AuthInfos` / `JdbcUrlList`；数据源：`InstanceIds` / `Instances`）；`Ref` 目标按已声明资源、已声明参数、支持的伪参数分别核对。
- 命名核对：用户指定的逻辑 ID、参数名、输出名与 `AllowedValues` 顺序逐字保留。
- 回读核对：交付前回读模板文件，确认 JSON 有效，并逐项核对 `Ref` / `Fn::GetAtt` 表达式、`Condition` 与 `Outputs`；JSON 解析通过不能发现非标准键（如参数定义中自造的 `Required`），参数与资源字段仍须对照官方 schema 逐项核对。

查询顺序与临时故障处理：

1. 优先使用本页与本地 knowledge 离线官方摘要；未覆盖字段、截断描述或版本差异，查询目标官方 schema（ROS `GetResourceType`）或官方资源文档；仍无法确认的字段如实说明。
2. `GetResourceType`、`ValidateTemplate` 等元数据接口报“暂时不可用”时：短暂等待后对同一调用原样重试一次；仍失败则报告临时故障，不得据此判定 API 不受支持，也不得改用未经核实的字段值。
3. 文档搜索因网络/DNS 解析失败时：改用离线知识继续，标注未核实字段并说明待核实目标，不要无限重试。

适用边界：以上仅覆盖模板生成与离线校验（JSON 解析、结构与引用表达式检查）；实例规格库存、账号权限、实际部署与运行时健康须另行验证，本页不作保证。

## 官方来源

- `ALIYUN::Lindorm::Instance` 属性与输出：https://help.aliyun.com/zh/ros/developer-reference/aliyun-lindorm-instance#concept-022e1f1
- `DATASOURCE::Lindorm::Instances` 属性与输出：https://help.aliyun.com/zh/ros/developer-reference/alibaba-cloud-data-source-resource-lindorm-instances

以上字段类型、必填性、枚举与范围来自离线提供的官方 ROS 资源目录与 `GetResourceType` 属性摘要；来源 URL 仅记录出处，被截断或未覆盖的字段以对应官方资源文档 / `GetResourceType` 为准。
