# 日志服务 SLS

本页地址：`knowledge://clouds/aliyun/products/sls/sls.md`。适用于为阿里云日志服务 SLS 创建或修改 `ALIYUN::SLS::Project`、`ALIYUN::SLS::Logstore`、`ALIYUN::SLS::Index` 的 ROS 模板（`ROSTemplateFormatVersion: "2015-09-01"`）编写与离线校验。本页仅支撑模板生成与离线校验，不代表已验证云库存、权限、部署或运行时健康。

## 导航与查询顺序

- 产品导航：[knowledge://clouds/aliyun/products/index.md](knowledge://clouds/aliyun/products/index.md)
- ROS 模板最佳实践（生成模板前必读）：[knowledge://clouds/aliyun/products/ros/ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)
- 模板参数规范（AssociationProperty、Label、分组）：[knowledge://clouds/aliyun/products/ros/template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)

查询顺序：先读本页确认 SLS 资源关系与已核实字段；通用 ROS 规则查上述两页；本页未覆盖的字段、枚举或版本差异，用 `aliyun_doc_search`（ROS 传 `category_id=28850`）或文末官方文档查询目标官方 schema。

离线回退：离线环境下文档检索可能因名称解析等网络错误失败；同一检索失败后不要反复重试，回退到本页与随任务提供的离线官方资料；仍未确认的字段应在交付中注明「未确认，以目标官方 schema 为准」，不得臆造。若任务限定仅生成模板，则不调用云 API、不部署、不查询库存。

## 资源关系与能力边界

- 依赖链：Project → Logstore → Index。一个 Project 可含多个 Logstore；一个 Logstore 至多对应一个 Index。
- `ALIYUN::SLS::Project` 是日志的顶层容器，由 `Properties.Name` 命名，名称需满足 SLS 命名和唯一性要求；具体长度与字符限制以官方 schema 为准。
- 复用已有 Project：Logstore/Index 的 `ProjectName` 取已有项目名称（可由参数提供并用 `Ref` 绑定），不在栈内重复声明同名 `ALIYUN::SLS::Project`，不修改或删除项目本身。部署前应核对既有项目所在地域与栈部署地域一致、执行身份对该项目具备写入权限；这些属于部署前核对项，离线校验不覆盖。
- 同栈新建 Project：Logstore 的 `Properties.ProjectName` 用 `Fn::GetAtt [<ProjectLogicalId>, Name]` 读取项目返回属性，形成隐式依赖。
- `ALIYUN::SLS::Index` 与一个 Project 中的一个 Logstore 对应：`Properties.ProjectName` 与 `Properties.LogstoreName` 确定索引目标。目标 Logstore 为同栈新建时，`LogstoreName` 应使用 `Fn::GetAtt` 读取该 Logstore 的 `LogstoreName` 返回属性，同样形成隐式依赖。
- 返回属性：`Project` 返回 `Name`；`Logstore` 返回 `LogstoreName`、`ProjectName`。`Index` 的官方资源文档未公布返回属性，不得对 `Index` 使用 `Fn::GetAtt` 取属性；下游 `Outputs` 应绑定 Project 或 Logstore 的真实返回值。
- 同一 Logstore 已有索引时，应管理对应的现有栈资源，避免重复创建；编写更新示例时保留现有索引与采集配置。
- 能力边界：资源创建、写入采集、索引查询、告警与投递是不同环节。部署一个 Logstore 本身不表示已有日志流入；日志流入依赖写入采集配置（采集规则、WebTracking、SDK 写入等），查询分析需要相应索引支持。投递与告警是构建在项目、日志库与查询分析之上的下游能力，其具体资源类型与字段未包含在本页离线资料中，涉及时应查询对应官方 ROS schema。
- 区分资源名称与数据查询表达式：`Name`、`ProjectName`、`LogstoreName` 与资源逻辑 ID 是资源命名/标识；`KeyIndices` 中的字段名以及 SLS 查询/SQL 分析语句是数据面表达式，不得写入资源命名属性或用作逻辑 ID。
- 变更已有项目的边界：在已有项目下新增 Logstore/Index 不修改项目本身，仅在授权范围内新增或变更资源与属性。

## 常用字段与条件约束

以下均为自 `Properties` 起的完整属性路径，配置对象与列表项逐级标注；层级以官方 ROS Schema 为准，不得凭字段名或 API/SDK 参数（如 `project`）推断 ROS 属性名与层级。`ALIYUN::SLS::Logstore` 与 `ALIYUN::SLS::Index` 的项目属性均为 `Properties.ProjectName`，不要写成 `Project`。未覆盖的字段、枚举或版本差异，应先查询目标官方 schema 再写入；无法确认时在交付中说明。

### 项目资源（ALIYUN::SLS::Project）

| 属性路径 | 类型 | 说明 |
| --- | --- | --- |
| `Properties.Name` | String | 项目名称，需满足 SLS 命名和唯一性要求；具体长度与字符限制以官方 schema 为准 |

返回属性：`Name`，可作 `Fn::GetAtt` 目标，供同栈 Logstore/Index 引用。其他可选属性按需查询官方 schema 后再使用。

### 日志库资源（ALIYUN::SLS::Logstore）

| 属性路径 | 类型 | 说明 |
| --- | --- | --- |
| `Properties.ProjectName` | String | 必填，所属项目名称；已有项目用参数经 `Ref` 绑定，同栈新建项目用 `Fn::GetAtt` 取 `Name` |
| `Properties.LogstoreName` | String | 必填，日志库名称 |
| `Properties.TTL` | Integer | 数据保留天数，范围 1–3600；`PreserveStorage=true` 时不生效 |
| `Properties.PreserveStorage` | Boolean | `true` 启用永久保存，`TTL` 不生效；要求有限保留时应为 `false` 并设置 `TTL` |
| `Properties.ShardCount` | Integer | 初始分区数 |
| `Properties.AutoSplit` | Boolean | 是否自动分裂分区；启用（`true`）时应设置 `MaxSplitShard`；明确关闭时传 `false` |
| `Properties.MaxSplitShard` | Integer | 自动分裂上限，应适配实际写入量与分区策略；取值范围查官方 schema |
| `Properties.EnableTracking` | Boolean | 控制 WebTracking 数据采集，按需启用或关闭 |
| `Properties.Mode` | String | 存储模式：`standard` 支持查询与分析，`query` 面向查询 |

返回属性：`LogstoreName`、`ProjectName`。除 `ProjectName`、`LogstoreName` 外，其余属性的必填性以目标官方 schema 为准。选择存储模式、分区数与保留策略时，应分别权衡写入、查询及成本。本页未列出的其他可选属性（如分层存储、加密等），启用前查询目标官方 schema。

### 索引资源（ALIYUN::SLS::Index）

| 属性路径 | 类型 | 说明 |
| --- | --- | --- |
| `Properties.ProjectName` | String | 必填，索引目标的项目名称 |
| `Properties.LogstoreName` | String | 必填，索引目标的日志库名称 |
| `Properties.FullTextIndex` | Object | 全文索引配置对象 |
| `Properties.FullTextIndex.Enable` | Boolean | 是否启用全文索引 |
| `Properties.FullTextIndex.CaseSensitive` | Boolean | 是否大小写敏感；`false` 为大小写不敏感，按需设置 |
| `Properties.FullTextIndex.IncludeChinese` | Boolean | 是否支持中文，按需设置 |
| `Properties.KeyIndices` | Array | 字段索引列表 |
| `Properties.KeyIndices[].Name` | String | 字段名 |
| `Properties.KeyIndices[].Type` | String | 字段类型，如 `long`、`double`、`text`，不同类型服务于不同查询 |
| `Properties.KeyIndices[].EnableAnalytics` | Boolean | 是否对该字段启用统计分析，按需设置 |

条件规则：

- 全文索引与字段索引至少启用一种；仅启用全文索引时可不设置 `KeyIndices`。
- `FullTextIndex` 的 `CaseSensitive`、`IncludeChinese` 等子字段按需配置（完整路径见上表）；未列出的子字段与完整取值以官方 schema 为准。
- 字段索引与统计分析是不同能力，是否启用 `EnableAnalytics` 由查询需求决定，不应默认补齐。
- 本页未覆盖的索引配置子字段（如分词符、完整类型枚举），使用前查询目标官方 schema。

## 模板编写通用规则

- 逻辑 ID 保留：用户明确指定的资源逻辑 ID 必须逐字保留，`Ref` 与 `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用示例名称替代。不固化测试题 ID，不代表可以忽略当前用户的命名要求。
- `Ref` 可以引用已声明资源、已声明参数或支持的 ROS 伪参数（如 `ALIYUN::StackId`，完整列表以 ROS 文档为准）。
- `Fn::GetAtt` 只能获取已声明资源的已公布合法属性（见上文各资源）；参数与伪参数不能作为被取属性的资源。两个运算符的合法目标集合不同，不得合并或混用。
- 生成或修改业务模板时，仅补充用户要求、必填或条件必填的属性，不主动补齐可选默认值；用户以能力描述明确指定的属性（如「标准型」日志库对应 `Mode=standard`）属于用户要求，应显式写入对应取值，不得因该属性可选而省略。本页介绍的常用可选能力（如 `Mode`、`AutoSplit`、`EnableTracking`、字段统计分析）均附启用条件，用户未要求时不默认补齐。
- 资源名称等外部输入按用户要求通过 `Parameters` 提供并用 `Ref` 绑定；参数类型、默认值与 `AssociationProperty` 遵循用户明确设定，不得自行假定。
- 输出使用 `Fn::GetAtt` 绑定资源的真实返回属性。
- 修改已有项目或栈时，保留用户指定的命名及未授权改动的部分；任务的资源类型约束只适用于本次涉及的资源，不据此删除或修改既有非目标资源。
- 单次任务中的具体选择（保留天数、分区数、是否建索引、某种 `Mode` 等）是场景级决策，不能推广为产品的全局限制。

## 易错点与必要校验

易错点：

- 把 Logstore/Index 的项目属性写成 `Project`（正确为 `ProjectName`），或凭 API/SDK 参数推断 ROS 属性名。
- `PreserveStorage=true` 时仍以为 `TTL` 生效；永久保存启用后 `TTL` 不生效。
- 启用 `AutoSplit` 却未设置 `MaxSplitShard`。
- 对参数或伪参数使用 `Fn::GetAtt`，或为 `Index` 虚构返回属性。
- 目标日志库已有索引时仍新建 `Index`，造成重复创建。
- 把日志库部署完成当作日志已流入，或把查询表达式当作资源名称。

必要校验（离线）：

- 模板可被 JSON 解析且结构完整，声明 `ROSTemplateFormatVersion: "2015-09-01"`。
- 必填属性齐全：`Logstore` 的 `ProjectName`、`LogstoreName`，`Index` 的目标定位属性。
- 有限保留时 `TTL` 为 1–3600 的整数，且与 `PreserveStorage` 的组合符合保留意图；启用 `AutoSplit` 时已设置 `MaxSplitShard`。
- 存在 `Index` 时，全文/字段索引至少启用一种，且未与既有索引重复。
- 所有 `Fn::GetAtt` 的目标均为已声明资源，且属性是该资源已公布的返回属性；`Ref` 目标为已声明资源、参数或支持的伪参数。
- 以上仅证明模板生成与结构正确，不宣称库存、权限、部署或运行时健康已验证。

## 最短局部示例

占位符仅示意结构；实际逻辑 ID 与参数名以用户指定为准。

Project 与 Logstore 的引用绑定：

```yaml
Resources:
  <ProjectLogicalId>:
    Type: ALIYUN::SLS::Project
    Properties:
      Name: {Ref: <ProjectNameParam>}
  <LogstoreLogicalId>:
    Type: ALIYUN::SLS::Logstore
    Properties:
      ProjectName: {Fn::GetAtt: [<ProjectLogicalId>, Name]}
      LogstoreName: {Ref: <LogstoreNameParam>}
```

Index 的 `Properties` 嵌套与目标绑定（配置对象与列表项）：

```json
{
  "ProjectName": { "Ref": "<ProjectNameParam>" },
  "LogstoreName": { "Fn::GetAtt": ["<LogstoreLogicalId>", "LogstoreName"] },
  "FullTextIndex": { "Enable": true },
  "KeyIndices": [
    { "Name": "<FieldName>", "Type": "text", "EnableAnalytics": true }
  ]
}
```

## 官方来源

以下 URL 记录知识出处（本页依据离线官方资料整理，离线环境不访问网络）：

- `ALIYUN::SLS::Project`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-sls-project
- `ALIYUN::SLS::Logstore`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-sls-logstore
- `ALIYUN::SLS::Index`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-sls-index
- ROS 模板示例：https://github.com/aliyun/ros-templates/blob/master/resources/sls/sls.yml