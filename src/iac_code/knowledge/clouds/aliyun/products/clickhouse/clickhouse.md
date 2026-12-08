# 云数据库ClickHouse ROS 资源参考

本页覆盖云数据库ClickHouse 在阿里云 ROS 原生模板（`ROSTemplateFormatVersion: 2015-09-01`）中的资源能力、字段约束、引用关系与校验点，适用于生成或复核涉及 `ALIYUN::ClickHouse::SynDb`（RDS 到 ClickHouse 的数据库同步）与 `DATASOURCE::ClickHouse::DBCluster`（已有集群信息查询）的模板。页面地址：`knowledge://clouds/aliyun/products/clickhouse/clickhouse.md`。

字段、必填性、取值约束与输出清单按离线官方 `GetResourceType` 摘要逐字核对，仅覆盖所列资源类型；不据此推断其他 ClickHouse 资源或产品的行为，也不据此删除模板中既有的非目标资源。本页知识用于模板生成与离线校验，不代表库存、权限、部署或运行时健康已验证。

## 导航与查询顺序

1. 先读本页，获取资源用途、资源关系、必填属性、取值约束与输出属性。
2. 生成模板前阅读 [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)（ROS 原生模板最佳实践）；参数元数据规范见 [template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)；产品选型导航见 [产品导航](knowledge://clouds/aliyun/products/index.md)。
3. 需要精确 schema 或本页未覆盖的字段时，用 `aliyun_api` / `aliyun_api_doc` 查询 ROS `GetResourceType`（`product="ros"`、`action="GetResourceType"`，指定 `ResourceType`）。
4. 需要语义说明与官方示例时，用 `aliyun_doc_search`（ROS 传 `category_id=28850`）或官方帮助文档。

## 资源关系与依赖

- `ALIYUN::ClickHouse::SynDb`：把已有 RDS 实例中的指定表同步到已有 ClickHouse 集群。依赖两侧实例均已存在：`Properties.DbClusterId` 指向已有 ClickHouse 集群，`Properties.RdsId` 指向已有 RDS 实例；本资源不创建集群或 RDS 实例。
- `DATASOURCE::ClickHouse::DBCluster`：按 `Properties.DBClusterId` 只读查询一个已有集群的详情；不创建、不修改集群。在 `Resources` 中声明，输出可像普通资源属性一样经 `Fn::GetAtt` 获取。
- 组合方式：数据源输出 `DBClusterId` 可经 `Fn::GetAtt` 提供给 SynDb 的 `DbClusterId`，形成对数据源的隐式依赖，实现先查集群、再配置同步。两处字段名大小写不同，见易错差异。

## 同步数据库资源：ALIYUN::ClickHouse::SynDb

### 必填属性（Properties）

| 属性 | 类型 | 说明与约束 |
| --- | --- | --- |
| `CkUserName` | string | ClickHouse 数据库账号。 |
| `CkPassword` | string | ClickHouse 数据库账号密码；敏感值，建议经 `NoEcho: true` 的 String 参数传入。 |
| `DbClusterId` | string | 目标 ClickHouse 集群 ID，须指向已有集群（官方拼写为 `DbClusterId`）。 |
| `RdsId` | string | 源 RDS 实例 ID，须指向已有实例。 |
| `RdsUserName` | string | RDS 数据库账号。 |
| `RdsPassword` | string | RDS 数据库账号密码；敏感值，建议经 `NoEcho: true` 的 String 参数传入。 |
| `SkipUnsupported` | boolean | 是否跳过不支持的表；必填布尔值，须显式提供，不得写成字符串或省略。 |
| `SynDbTables` | list | 待同步的表列表；约束 `Length.Max = 10`（最多 10 项）。 |

`SynDbTables` 是 `Properties` 下的直接列表（完整路径 `Properties.SynDbTables`），可经 `Json` 参数 `Ref` 整体传入，取值须满足列表结构与长度上限。离线摘要未展开列表项内部字段，填写前必须查询官方 schema 确认项结构，不得凭字段名或 API/SDK 参数推断 ROS 层级。

### 可选属性（Properties，仅按需填写）

| 属性 | 类型 | 启用条件 |
| --- | --- | --- |
| `ClickhousePort` | integer | 用户明确指定 ClickHouse 连接端口时填写（官方拼写为 `ClickhousePort`，小写 h）。 |
| `RdsPort` | integer | 用户明确指定 RDS 连接端口时填写。 |
| `LimitUpper` | integer | 需要限制每秒同步最大行数时填写。 |
| `RdsVpcId` | string | 需要指定 RDS 实例所属 VPC ID 时填写。 |
| `RdsVpcUrl` | string | 需要指定 RDS 内网地址时填写。 |

离线摘要未给出可选属性的默认值、取值范围与条件必填关系；不主动补齐，启用前查询官方 schema。

### 输出属性（Fn::GetAtt）

`DbClusterId`、`RdsId`、`SynDbs`。属性名必须取自该列表且大小写逐字一致；`SynDbs` 的结构未在摘要中展开，作为输出使用前按官方 schema 核对。

## 集群查询数据源：DATASOURCE::ClickHouse::DBCluster

### 属性（Properties）

| 属性 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `DBClusterId` | string | 是 | 待查询的已有集群实例 ID（官方拼写为 `DBClusterId`，大写 B）。 |
| `RefreshOptions` | string | 否 | 栈更新时数据源资源的刷新策略；`AllowedValues` 为 `Always`、`Never`，`Never` 表示更新时不刷新。默认值未在摘要中给出，需要时查官方 schema。 |

### 输出属性（Fn::GetAtt）

共 41 个，名称与大小写须逐字一致，按用途分组：

- 身份与归属：`AliUid`、`Bid`、`Category`、`CommodityCode`、`DBClusterId`、`DBClusterName`、`DBClusterType`、`ResourceGroupId`、`ZoneId`
- 网络与连接：`ConnectionString`、`DBClusterIPArrayName`、`DbClusterNetworkType`、`Port`、`PublicConnectionString`、`PublicIpAddr`、`PublicPort`、`SecurityIps`、`VSwitchId`、`VpcCloudInstanceId`、`VpcId`、`VpcIpAddr`
- 规格与引擎：`DbNodeClass`、`DbNodeCount`、`DbNodeStorage`、`Engine`、`EngineVersion`、`StorageType`
- 计费与生命周期：`CreateTime`、`ExpireTime`、`IsExpired`、`LockMode`、`LockReason`、`MaintainTime`、`PaymentType`
- 能力与状态：`EncryptionKey`、`EncryptionType`、`ScaleOutStatus`、`SupportBackup`、`SupportHttpsPort`、`SupportMysqlPort`、`SupportOss`

`Fn::GetAtt` 只能使用上述清单（或官方 schema）中的属性名；数据源的 `Ref` 返回值未在离线摘要中给出，需要时查询官方 schema 确认，取具名属性优先用 `Fn::GetAtt`。各字段类型与含义以官方文档为准。

## 易错差异

- 集群 ID 拼写：SynDb 的属性与输出为 `DbClusterId`，数据源的属性与输出为 `DBClusterId`；两者指同一集群 ID，拼写不可互换。
- 数据源输出前缀不统一：`DBClusterId`、`DBClusterName`、`DBClusterType`、`DBClusterIPArrayName` 用 `DB` 前缀，而 `DbClusterNetworkType`、`DbNodeClass`、`DbNodeCount`、`DbNodeStorage` 用 `Db` 前缀，须逐字对照官方清单。
- `ClickhousePort` 的官方拼写是 `Clickhouse`（小写 h），不是 `ClickHousePort`。
- `SkipUnsupported` 是必填 boolean，不是可省略的开关；`SynDbTables` 是 list 且最多 10 项，不是逗号分隔字符串或无上限列表。
- `Fn::GetAtt` 的属性名必须在对应资源的官方输出清单内；不得把凭记忆或 API/SDK 返回字段想象出的属性（官方清单中不存在的名称、错误大小写）当作 ROS 输出。
- 数据源只查询、SynDb 只同步，二者都不创建底层实例；本页不覆盖其他 ClickHouse 资源类型，不能据此推断产品整体能力范围。

## 典型场景：先查询已有集群，再配置同步

适用条件：ClickHouse 集群已存在，模板需要先查询集群信息并在同步配置中引用其 ID。若用户直接提供集群 ID，SynDb 的 `DbClusterId` 可直接 `Ref` 对应参数，数据源查询步骤不是必需；是否引入数据源由任务要求决定。

步骤：

1. 声明 String 参数接收集群 ID；声明 `DATASOURCE::ClickHouse::DBCluster`，`Properties.DBClusterId` 用 `Ref` 引用该参数。
2. 数据源输出（如 `DBClusterName`、`ConnectionString`、`Port`、`VpcId`、`EngineVersion`）可用于其他资源属性或 `Outputs`。
3. 声明 `ALIYUN::ClickHouse::SynDb`，`Properties.DbClusterId` 用 `Fn::GetAtt` 取数据源的 `DBClusterId` 输出；`RdsId` 等其余必填属性按用户要求补齐。
4. 输出按需使用 `Fn::GetAtt` 取 SynDb 的输出属性（如 `RdsId`）。

最短局部示例（占位符仅示意结构，须逐字替换为用户指定的逻辑 ID 与参数名；SynDb 其余必填属性补齐后模板才能通过校验，本示例不是完整模板）：

```json
{
  "Resources": {
    "<数据源逻辑ID>": {
      "Type": "DATASOURCE::ClickHouse::DBCluster",
      "Properties": { "DBClusterId": { "Ref": "<集群ID参数名>" } }
    },
    "<同步任务逻辑ID>": {
      "Type": "ALIYUN::ClickHouse::SynDb",
      "Properties": {
        "DbClusterId": { "Fn::GetAtt": ["<数据源逻辑ID>", "DBClusterId"] },
        "RdsId": { "Ref": "<RDS实例ID参数名>" }
      }
    }
  }
}
```

条件化创建（通用 ROS 能力，非 ClickHouse 产品限制）：需要按参数值启用或跳过资源/输出时，在 `Conditions` 中用 `{"Fn::Equals": [{"Ref": "<参数逻辑ID>"}, "<期望值>"]}` 定义条件，并在资源或输出上写 `"Condition": "<条件名>"`。条件名、取值与是否使用由用户需求决定，不是产品的全局限制。

## 通用模板规则

- 逻辑 ID 保留：用户明确指定的资源逻辑 ID、参数名、输出名必须逐字保留，`Ref` / `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用示例名称替代。用户指定的命名及未授权改动部分必须保留；本页占位符不是命名建议。
- 引用规则（两类运算符合法目标不同，不可合并表述）：
  - `Ref` 可以引用已声明资源、已声明参数或支持的 ROS 伪参数（伪参数清单以 ROS 官方文档为准）。
  - `Fn::GetAtt` 只能获取已声明资源的合法属性，不能把参数或伪参数作为被取属性的资源；属性名须在该资源的输出属性清单内且大小写逐字一致。
- 最小填写：生成或修改业务模板时，仅补充用户要求、必填或条件必填的属性，不主动补齐可选默认值；常用可选能力已在各资源小节介绍并说明启用条件，由用户需求决定是否写入。
- 显式规格：用户以文字指定的资源模式、版本或规格要落实到对应 ROS 属性，即使等于服务默认值也显式写入。
- 参数传值：属性值可经参数 `Ref` 传入，参数 `Type` 与属性类型匹配（string 对应 `String`、boolean 对应 `Boolean`、list 对应 `Json`）；口令等敏感值使用 `NoEcho: true` 的 String 参数，避免明文回显。
- 参数元数据：`NoEcho`、`AssociationProperty`、`AssociationPropertyMetadata` 位于 `Parameters` 下对应参数的定义内，只按用户明确指定的字段和值填写；用户明确约束（命名、引用写法、元数据等）与通用最佳实践示例冲突时，以用户约束为准。
- 嵌套路径：写明字段所属资源与完整属性路径，区分 `Properties` 顶层属性、配置对象与列表项；不得凭字段名或 API/SDK 参数推断 ROS 层级。
- 资源范围：本页资源类型约束只适用于所列 ClickHouse 资源，不据此删除既有非目标资源。
- 未确认字段：任务必需但本页未覆盖的字段（如 `SynDbTables` 列表项结构、`SynDbs` 结构、可选属性取值范围、`RefreshOptions` 默认值、数据源 `Ref` 返回值），先查 ROS `GetResourceType` 或官方来源；无法确认时在交付说明中如实说明，不得填写猜测值。

## 校验清单与适用边界

离线自查：

1. 模板可解析为 JSON；`ROSTemplateFormatVersion` 为 `2015-09-01`。
2. 资源类型拼写精确：`ALIYUN::ClickHouse::SynDb`、`DATASOURCE::ClickHouse::DBCluster`。
3. SynDb 的 8 个必填属性齐全；`SkipUnsupported` 为显式布尔值；`SynDbTables` 满足列表结构与 `Length.Max = 10`。
4. 数据源 `DBClusterId` 必填且指向已有集群；`RefreshOptions` 如填写，只能是 `Always` 或 `Never`。
5. `Ref` 目标为已声明资源、参数或支持的伪参数；`Fn::GetAtt` 目标为已声明资源且属性在其输出属性清单内，大小写逐字一致（含 `DBClusterId` 与 `DbClusterId` 的区分）。
6. 用户指定的逻辑 ID、参数名、引用表达式与参数元数据逐项逐字保留。
7. 仅填写用户要求/必填/条件必填属性，未擅自添加可选默认值，未删除非目标资源。

在线校验与瞬时失败处理：

- 网络与凭证可用时，用 `aliyun_api` 调用 ROS `ValidateTemplate`（`product="ros"`、`action="ValidateTemplate"`）校验模板；交付前执行模板校验，不宣称部署或运行时结果。
- `ROS/GetResourceType` 返回 “temporarily unavailable” 属于瞬时失败：短暂等待后对同一调用重试一次；仍失败则如实报告临时失败，并回退到本页离线官方知识，不得据此判定 API 或资源类型不受支持，也不得编造字段或取值补齐。
- `aliyun_doc_search` 出现域名解析失败（如 `Temporary failure in name resolution`）属于瞬时网络错误：稍后重试或改用 `aliyun_api_doc` / 官方 schema，不得当作“产品文档不存在”。
- 网络不可用时回退到本页离线知识，完成本地 JSON 解析与模板回读核对，并明确说明 `ValidateTemplate` 未执行、未进行部署。

适用边界：本页与上述检查仅覆盖模板生成与模板校验；通过 JSON 解析或模板校验不代表库存、权限、部署或运行时健康已验证。场景中的条件名、环境取值、参数命名等属于用户需求，不是 ClickHouse 产品的全局限制。

## 官方来源

- `ALIYUN::ClickHouse::SynDb` 属性与输出：https://help.aliyun.com/zh/ros/developer-reference/aliyun-clickhouse-syndb
- `DATASOURCE::ClickHouse::DBCluster` 属性与输出：https://help.aliyun.com/zh/ros/developer-reference/datasource-clickhouse-dbcluster

以上 URL 为离线提供的官方知识（资源目录与 `GetResourceType` 属性摘要）的来源记录；本页不依赖实时抓取，字段、取值与版本差异以官方文档页与实时 schema 为准，未覆盖字段应在使用时查询目标官方 schema。
