# 实时计算（FOAS）ROS 资源参考

本页适用于在阿里云 ROS（资源编排服务）原生模板中声明实时计算（Alibaba Cloud Realtime Compute，FOAS）资源的场景，覆盖 `ALIYUN::FOAS::Project` 与 `ALIYUN::FOAS::Cluster` 的属性约束、资源依赖、输出、引用规则与典型写法。页面地址：`knowledge://clouds/aliyun/products/foas/foas.md`。内容依据离线核实的官方 ROS 资源文档与 GetResourceType 属性摘要整理（来源见文末）；本页仅支撑模板生成与离线校验，不代表已验证云端库存、权限、部署或运行时健康。

## 导航

- [资源关系](#资源关系)
- [ALIYUN::FOAS::Project](#aliyunfoasproject)
- [ALIYUN::FOAS::Cluster](#aliyunfoascluster)
- [引用与命名规则](#引用与命名规则)
- [条件化创建](#条件化创建)
- [典型示例：同一模板中的集群与项目](#典型示例同一模板中的集群与项目)
- [易错差异](#易错差异)
- [必要校验（离线）](#必要校验离线)
- [查询顺序与重试指引](#查询顺序与重试指引)
- [来源](#来源)

## 资源关系

- `ALIYUN::FOAS::Cluster` 声明实时计算集群，`ALIYUN::FOAS::Project` 声明实时计算项目。
- 项目通过 `Properties.ClusterId`（string，可选）绑定集群：同一模板中声明集群时，可用 `{"Fn::GetAtt": ["<ClusterLogicalId>", "ClusterId"]}` 建立隐式依赖；`ClusterId` 是集群的合法输出属性。
- 项目的 `Properties.OrderId` 官方描述为共享集群订单 ID（Order Id of Shared cluster），适用于共享集群（`DeployType` 为 `public`）场景；独享集群（`cell`）项目可通过 `ClusterId` 关联集群。
- `DeployType` 为必填；`ClusterId` 与 `OrderId` 在 schema 中均标记可选。它们与 `DeployType` 取值（`cell`/`public`）之间的条件配套关系未在离线摘要中完整给出，任务必需时应查询官方 schema 确认（见「查询顺序与重试指引」），不得臆断为硬性条件必填。
- 集群依赖 OSS 与 VPC 输入：`Properties.OssBucket` 指定调用方已有的 OSS Bucket 名称，`Properties.VSwitchId` 指定交换机 ID。二者为字符串属性，属于模板外部依赖，对应值应由调用方通过参数提供。
- 本文的资源类型约束仅适用于上述两种 FOAS 资源，不据此删除模板中既有的其他资源类型；场景化的取值选择不能推广为产品的全局限制。

## ALIYUN::FOAS::Project

项目资源，属性均位于 `Properties` 下：

| 属性路径 | 类型 | 必填 | 约束 |
| --- | --- | --- | --- |
| `Properties.DeployType` | string | 是 | 集群类型；`AllowedValues`：`cell`（独享集群）、`public`（共享集群） |
| `Properties.ManagerIds` | string | 是 | 管理员账号 ID 列表，英文逗号分隔的字符串，不是 JSON 列表；`Length.Min = 1` |
| `Properties.Name` | string | 是 | 项目名；`AllowedPattern`：`^[a-z][a-z0-9_]{2,63}$`，即以小写英文字母开头，仅含小写英文字母、数字、下划线（`_`），长度 3–64 |
| `Properties.ClusterId` | string | 否 | 集群 ID；`Length.Min = 1`；绑定集群时写入，可用 `Fn::GetAtt` 取已声明集群资源的 `ClusterId` 输出 |
| `Properties.Description` | string | 否 | 项目描述；`Length.Min = 1` |
| `Properties.OrderId` | string | 否 | 共享集群的订单 ID；`Length.Min = 1`；无互斥约束 |

可用输出属性（`Fn::GetAtt`）：仅 `State`。不得对未列出的属性名使用 `Fn::GetAtt`。`Ref` 作用于本资源的返回语义未在离线摘要中给出，需要时查询官方 schema 确认。

来源：https://help.aliyun.com/zh/ros/developer-reference/aliyun-foas-project#concept-2363542

## ALIYUN::FOAS::Cluster

集群资源，属性均位于 `Properties` 下：

| 属性路径 | 类型 | 必填 | 约束 |
| --- | --- | --- | --- |
| `Properties.ClusterName` | string | 是 | 集群名；`AllowedPattern`：`^[a-z][a-z0-9_]{2,63}$`，即以小写英文字母开头，仅含小写英文字母、数字、下划线（`_`），长度 3–64 |
| `Properties.Description` | string | 是 | 集群描述；`Length.Min = 1` |
| `Properties.OssBucket` | string | 是 | 调用方已有 OSS Bucket 名称；`Length.Min = 1` |
| `Properties.VSwitchId` | string | 是 | 交换机（VSwitch）ID；`Length.Min = 1` |
| `Properties.Order` | map | 否 | 订单详情配置对象；与 `OrderId` 互斥，只能指定其一；官方不建议使用；需授予 `AliyunBSSFullAccess` 权限策略（授权对象在离线摘要中被截断，以官方文档为准） |
| `Properties.OrderId` | string | 否 | 订单 ID；与 `Order` 互斥，只能指定其一；官方建议优先使用；`Length.Min = 1` |

条件约束与嵌套说明：

- `Order` 与 `OrderId` 最多指定其一，优先使用 `OrderId`。
- `Order` 是 `ALIYUN::FOAS::Cluster` 的 `Properties.Order` 配置对象（map），其内部子字段未在离线资料中展开；需要时查询目标官方 schema（ROS `GetResourceType` 或官方资源文档），不得凭字段名或 API/SDK 参数推断 ROS 层级。

可用输出属性（`Fn::GetAtt`）：`ClusterId`、`EngineVersions`、`MasterInstanceInfos`、`OrderId`、`SecurityGroupId`、`SlaveInstanceInfos`、`State`、`VSwitchIds`。

来源：https://help.aliyun.com/zh/ros/developer-reference/aliyun-foas-cluster#concept-2363380

## 引用与命名规则

- 用户明确指定的资源逻辑 ID 必须逐字保留：`Ref` / `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用本页示例名称替代。用户指定的命名及未授权改动的部分必须保留。
- `Ref` 可以引用：已声明资源、已声明参数、支持的 ROS 伪参数。
- `Fn::GetAtt` 只能获取已声明资源的合法属性（见各资源的输出属性列表）；不能把参数或伪参数作为被取属性的资源。
- 上述两个运算符的合法目标集合不同，不得合并为同一组目标，正文各处表述须一致。
- 生成或修改业务模板时，仅补充用户要求、必填或条件必填的属性，不主动补齐可选默认值；参数与输出的可选元数据（如 `Description`、`Label`）同样只在用户明确要求时写入或修改。可选能力（如 `Order`/`OrderId`、`ClusterId`）按启用条件介绍，仅在用户要求或满足条件时写入。
- 用户以文字指定的资源模式、版本或规格应落实到对应 ROS 属性，即使等于服务默认值也显式写入；用户指定的选择（如默认或自定义配套云服务）须写入对应属性并回读确认。
- `AssociationProperty`、`AssociationPropertyMetadata` 位于 `Parameters` 下对应参数的定义内，不放在模板顶层或资源内，只按用户指定的字段和值填写。
- 任务必需但离线资料未确认的字段，应查询目标官方 schema；无法确认时在交付中明确说明，不得臆造参数值或约束。

## 条件化创建

按参数取值选择性创建资源与输出时：

- 用 String 参数承载模式/环境选择，`AllowedValues` 按需求顺序列出取值；未设默认值的参数由调用方提供。参数定义不使用 `Required` 字段：必填语义通过不设 `Default` 表达，不要写入 `"Required": true`；用户以文字说明参数必填时，同样落实为不设 `Default`，而非添加该字段。
- 每个条件用 `Fn::Equals` 比较参数引用与对应环境值，最短局部示例（占位符）：

```json
{
  "Conditions": {
    "<ConditionName>": {"Fn::Equals": [{"Ref": "<SelectorParam>"}, "<EnvironmentValue>"]}
  }
}
```

- 资源与输出可绑定同一条件：在资源定义或输出定义中写 `"Condition": "<ConditionName>"`。
- 被条件控制的资源，其属性仍可引用已声明参数；引用目标必须先声明。

## 典型示例：同一模板中的集群与项目

最短示例演示必填字段、`ClusterId` 依赖与输出写法；逻辑 ID、参数名与输出名均为占位符，不对应任何实际任务命名，参数值由调用方提供，不预设未核实的参数值或云端部署结果：

```json
{
  "ROSTemplateFormatVersion": "2015-09-01",
  "Parameters": {
    "<ClusterNameParam>": { "Type": "String" },
    "<ClusterDescriptionParam>": { "Type": "String" },
    "<OssBucketParam>": { "Type": "String" },
    "<VSwitchIdParam>": { "Type": "String" },
    "<DeployTypeParam>": { "Type": "String" },
    "<ProjectNameParam>": { "Type": "String" },
    "<ManagerIdsParam>": { "Type": "String" }
  },
  "Resources": {
    "<ClusterLogicalId>": {
      "Type": "ALIYUN::FOAS::Cluster",
      "Properties": {
        "ClusterName": { "Ref": "<ClusterNameParam>" },
        "Description": { "Ref": "<ClusterDescriptionParam>" },
        "OssBucket": { "Ref": "<OssBucketParam>" },
        "VSwitchId": { "Ref": "<VSwitchIdParam>" }
      }
    },
    "<ProjectLogicalId>": {
      "Type": "ALIYUN::FOAS::Project",
      "Properties": {
        "DeployType": { "Ref": "<DeployTypeParam>" },
        "ManagerIds": { "Ref": "<ManagerIdsParam>" },
        "Name": { "Ref": "<ProjectNameParam>" },
        "ClusterId": { "Fn::GetAtt": ["<ClusterLogicalId>", "ClusterId"] }
      }
    }
  },
  "Outputs": {
    "<ClusterOrderIdOutputName>": {
      "Value": { "Fn::GetAtt": ["<ClusterLogicalId>", "OrderId"] }
    },
    "<ProjectStateOutputName>": {
      "Value": { "Fn::GetAtt": ["<ProjectLogicalId>", "State"] }
    }
  }
}
```

逐项复核要点：

- 集群四个必填属性齐全；`Order` / `OrderId` 为互斥可选项，示例未写入，仅在用户要求或条件必填时补充其一。
- 项目三个必填属性齐全；`ClusterId` 通过 `Fn::GetAtt` 指向同模板集群的合法输出 `ClusterId`，形成资源依赖。`DeployType` 取值必须落在 `cell` / `public`；本示例中 `DeployType` 由参数提供、不预设取值，演示通过 `ClusterId` 关联集群的绑定写法；共享集群（`public`）场景涉及共享集群订单 `OrderId`，其与 `DeployType`、`ClusterId` 的配套条件以官方 schema 为准，不直接套用本示例。
- 输出仅使用对应资源输出列表中的合法属性：集群的 `OrderId`（既是可选属性也是合法输出）、项目的 `State`；项目输出仅 `State`，不得对项目用 `Fn::GetAtt` 取 `OrderId`。若用户指定输出用 `{"Ref": "<ProjectLogicalId>"}` 等表达式，按用户要求逐字使用。
- `Ref` 目标均为已声明参数，`Fn::GetAtt` 目标均为已声明资源；示例未写入可选默认值（如项目的 `Description`、集群的 `Order`/`OrderId`），符合「仅补必需」规则。
- 实际任务中用户指定的逻辑 ID、参数名、参数元数据与引用表达式必须逐项保留，不得用本示例占位符替代用户命名。

## 易错差异

- `Description`：Cluster 必填，Project 可选。
- `OrderId`：Cluster 的 `OrderId` 与 `Order` 互斥，且既是可选属性也是合法输出属性；Project 的 `OrderId` 语义是共享集群订单，只是属性、无互斥约束——Project 输出仅 `State`，不得对 Project 用 `Fn::GetAtt` 取 `OrderId`。
- `ManagerIds` 是英文逗号分隔的 string，不是 JSON 列表；不得凭字段名推断类型或嵌套层级。
- `ClusterName`（Cluster）与 `Name`（Project）共用同一正则：首字符必须小写英文字母，总长 3–64；大写字母、连字符或数字开头均不合法。二者分属不同资源，字段名不可互换。
- 项目可用输出仅 `State`，集群输出见其列表；不要臆造未列出的属性名。
- `Ref` 与 `Fn::GetAtt` 合法目标不同，见「引用与命名规则」，各处表述须一致。

## 必要校验（离线）

生成或修改模板后至少完成：

1. 模板可解析为 JSON，`ROSTemplateFormatVersion` 为 `2015-09-01`；写入后回读确认。
2. 必填属性齐全：Cluster 的 `ClusterName`、`Description`、`OssBucket`、`VSwitchId`；Project 的 `DeployType`、`ManagerIds`、`Name`。`AllowedValues`、`AllowedPattern`、`Length` 约束逐项满足；用户文字指定的模式/规格值已显式写入对应属性。
3. Cluster 的 `Order` 与 `OrderId` 不同时出现。
4. 嵌套层级复核：区分 `Properties`、配置对象（如集群 `Order`）与列表项，常用嵌套字段写明所属资源和完整属性路径；不得凭字段名或 API/SDK 参数推断 ROS 层级。
5. 引用复核：`Ref` 目标为已声明资源、已声明参数或支持的伪参数；`Fn::GetAtt` 目标为已声明资源且属性在其输出列表内；用户明确指定的逻辑 ID、参数名与引用表达式逐字一致。
6. 条件复核：`Fn::Equals` 操作数正确，资源与输出的 `Condition` 绑定一致；仅使用用户指定的资源与输出。
7. 参数与输出元数据复核：`AssociationProperty`、`AssociationPropertyMetadata` 位于 `Parameters` 下对应参数的定义内，只按用户指定的字段和值填写；参数与输出的可选元数据（如 `Description`、`Label`）仅在用户明确要求时写入或修改，未要求的不得自行添加；参数定义中不得出现 `Required` 字段，必填以不设 `Default` 表达。

以上均为模板生成与离线校验，不验证云端库存、权限、部署或运行时状态。

## 查询顺序与重试指引

1. 优先使用本页与随任务提供的离线官方产品摘要，核对资源类型、必填、枚举、正则与输出列表。
2. 离线摘要未覆盖的字段、`Properties.Order` 内部子字段、条件必填性或版本差异，用 `aliyun_api_doc` 查询 ROS `GetResourceType` 对应资源类型的官方 schema，或查阅上文官方资源文档；仍不足时用 `aliyun_doc_search` 检索官方文档。无法确认时如实说明，不臆造约束。
3. 元数据服务返回「临时不可用」或域名解析失败（如 `Temporary failure in name resolution`）属于临时故障：短暂等待后原样重试同一调用一次；仍失败则如实报告临时失败，不得据此判定该 API 不受支持或字段不存在，也不得改用臆测值。网络搜索失败不要循环重试，回退到离线知识并标注未核实项。
4. 官方资源文档 URL 仅记录来源，不要求联网抓取。

## 来源

- `ALIYUN::FOAS::Cluster`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-foas-cluster#concept-2363380
- `ALIYUN::FOAS::Project`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-foas-project#concept-2363542
- 字段类型、必填性、枚举、正则与长度约束依据上述官方文档及 ROS GetResourceType 属性摘要整理；URL 仅记录出处，不需要网络访问。