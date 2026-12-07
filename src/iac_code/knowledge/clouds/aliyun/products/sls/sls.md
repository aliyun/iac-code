# 日志服务 SLS

本页地址：`knowledge://clouds/aliyun/products/sls/sls.md`。适用于以 ROS 原生模板（`ROSTemplateFormatVersion` 为 `2015-09-01`）创建或变更日志服务 SLS 资源的场景：创建项目与日志库、在已有项目下新增日志库或索引、变更已有资源的边界，覆盖 `ALIYUN::SLS::Project`、`ALIYUN::SLS::Logstore`、`ALIYUN::SLS::Index` 的资源关系、关键属性、条件约束与引用规则。内容依据文末官方来源的离线摘录；本页仅支撑模板生成与离线校验，不宣称库存、权限、部署或运行时健康已验证。未覆盖的字段或版本差异，编写模板前应查询对应官方 ROS schema，无法确认时明确说明。

## 导航

- [产品知识与专题导航](knowledge://clouds/aliyun/products/index.md)
- [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)
- [模板参数规范（AssociationProperty、Label、分组）](knowledge://clouds/aliyun/products/ros/template-parameters.md)

| 能力 | 资源类型或说明 |
|---|---|
| 创建日志项目 | `ALIYUN::SLS::Project` |
| 在已有或新建项目下创建日志库 | `ALIYUN::SLS::Logstore` |
| 为日志库创建查询索引 | `ALIYUN::SLS::Index` |
| 采集写入、投递、告警 | 下游能力，见[资源关系与能力分层](#资源关系与能力分层)与[投递与告警](#投递与告警)；本页不覆盖其资源字段，需要时查询官方文档与 schema |

## 资源关系与能力分层

- 依赖链：`ALIYUN::SLS::Project` → `ALIYUN::SLS::Logstore` → `ALIYUN::SLS::Index`。一个 Project 下可创建多个 Logstore，Logstore 必须归属于一个 Project（`ProjectName`）；一个 Index 对应同一 Project 下的一个 Logstore，由 `ProjectName` 与 `LogstoreName` 共同定位索引目标。
- 区分四个层面：资源创建（ROS 部署）、写入采集（数据流入，需另行配置采集，WebTracking 采集由 `EnableTracking` 控制）、索引查询（Index 配置决定哪些字段可查询、可分析，完成采集并写入数据后查询才有结果）、投递与告警（下游能力，见[投递与告警](#投递与告警)）。部署一个 Logstore 本身不表示已有日志流入。
- 区分资源名称与数据查询表达式：Project 的 `Name`、Logstore 的 `LogstoreName` 是资源标识，用于资源定位与 `Ref` / `Fn::GetAtt` 引用；SLS 搜索/SQL 分析语句是索引启用后的数据面检索语法，不得当作资源名称或 ROS 属性值填写。

## 项目 Project

资源类型：`ALIYUN::SLS::Project`。

- 必填属性：`Properties.Name`（项目名称），需满足 SLS 命名与唯一性要求。命名字符集、长度与唯一性范围未在本页离线资料中给出，使用前以官方文档为准。
- 返回属性：`Name`（项目名称），可被 `Fn::GetAtt` 引用，也是同栈 Logstore、Index 的 `ProjectName` 来源。

## 日志库 Logstore

资源类型：`ALIYUN::SLS::Logstore`。必填属性：`Properties.ProjectName`、`Properties.LogstoreName`。常用属性均位于 `Resources.<LogstoreLogicalId>.Properties` 下：

| 属性 | 类型/取值 | 说明 |
|---|---|---|
| `ProjectName` | String | 所属项目名；已有项目用参数 `Ref`，同栈新建项目用 `Fn::GetAtt` 取 Project 的 `Name`，见[引用与命名规则](#引用与命名规则) |
| `LogstoreName` | String | 日志库名称 |
| `TTL` | 整数，1–3600 | 数据保留天数 |
| `PreserveStorage` | Boolean | 为 `true` 时启用永久保存，`TTL` 不生效 |
| `ShardCount` | 整数 | 初始分区数 |
| `AutoSplit` | Boolean | 是否自动分裂分区；启用时应设置 `MaxSplitShard` |
| `MaxSplitShard` | 整数 | 自动分裂分区上限，应适配实际写入量与分区策略；精确取值范围以官方 schema 为准 |
| `Mode` | `standard` / `query` | 日志库类型：`standard`（标准型）支持查询与分析，`query`（查询型）面向查询。用户以文字指定日志库类型（如“标准”“查询”型）时，应显式写入对应 `Mode` 取值，即使与服务默认一致也不省略 |
| `EnableTracking` | Boolean | WebTracking 数据采集开关；需要端上直采时启用，需要关闭 WebTracking 写入时置为 `false` |

- 返回属性（`Fn::GetAtt`）：`LogstoreName`、`ProjectName`；下游 `Outputs` 应绑定这些真实返回值。
- 选择存储模式、分区数与保留策略时，应分别从写入、查询与成本角度评估。
- 本页未列出的属性以官方 schema 为准，使用前查询确认，不得凭记忆或 API/SDK 参数推断。

## 索引 Index

资源类型：`ALIYUN::SLS::Index`。

- 必填属性：`Properties.ProjectName`、`Properties.LogstoreName`，共同确定索引目标，即一个项目中的一个日志库。同栈日志库的 `LogstoreName` 可用 `Fn::GetAtt` 读取日志库资源的 `LogstoreName` 返回属性，同时建立依赖关系。
- 全文索引：`Properties.FullTextIndex` 是配置对象，完整属性路径为 `FullTextIndex.Enable`（Boolean，是否启用全文索引）、`FullTextIndex.CaseSensitive`（Boolean，是否大小写敏感）、`FullTextIndex.IncludeChinese`（Boolean，是否支持中文），均位于 `Properties` 下、属于 `FullTextIndex` 对象，不是顶层属性。
- 字段索引：`Properties.KeyIndices` 是数组，完整属性路径为 `KeyIndices[].Name`（字段名）、`KeyIndices[].Type`（字段类型，`text`、`long`、`double` 等类型服务于不同查询）、`KeyIndices[].EnableAnalytics`（是否启用统计分析，按需设置），属于列表项字段，不是 Logstore 的属性。
- 条件约束：全文索引与字段索引至少启用一种；仅需全文索引时设置 `FullTextIndex.Enable=true`，不设置 `KeyIndices`。字段索引不等于统计分析，是否启用 `EnableAnalytics` 应由查询分析需求决定。
- 返回属性：官方资源文档未公布 Index 的返回属性；不要对 Index 使用或虚构 `Fn::GetAtt` 属性，下游输出应绑定 Project 或 Logstore 的真实返回值。
- 同一日志库已有索引时，应管理对应的现有栈资源，避免重复创建；编写更新示例时保留现有索引与采集配置。

索引目标绑定与嵌套结构的最短局部示例（占位符，仅示意配置对象与列表项两种结构，非完整模板）：

```json
{
  "<IndexLogicalId>": {
    "Type": "ALIYUN::SLS::Index",
    "Properties": {
      "ProjectName": { "Ref": "<ProjectNameParam>" },
      "LogstoreName": { "Fn::GetAtt": ["<LogstoreLogicalId>", "LogstoreName"] },
      "FullTextIndex": { "Enable": true },
      "KeyIndices": [ { "Name": "<字段名>", "Type": "text" } ]
    }
  }
}
```

## 投递与告警

- 投递与告警是 SLS 的下游能力，依赖已存在的 Project 与 Logstore 及已写入、可查询的数据；基于查询/分析的告警还依赖索引配置与查询能力（`Mode` 为 `standard` 时支持查询与分析）。
- 本页离线资料未覆盖投递/告警的 ROS 资源类型与属性；编写相关模板前应查询官方 ROS 资源文档确认 schema，无法确认时明确说明，不得凭 API/SDK 名称推断。

## 变更已有资源的边界

- 在已有项目下新增 Logstore 或 Index：项目名通过参数传入并用 `Ref` 绑定 `ProjectName`，不在本栈重复创建同名 Project 资源。
- 复用既有项目前，核对项目所在地域与模板/栈地域一致、名称拼写正确、所用凭证具备相应写入权限；这些属于运行时事实，模板生成与离线校验阶段无法验证。
- 项目改名或跨地域迁移不属于本页来源覆盖的更新能力，涉及时先查官方文档确认边界与可行路径。
- 更新已有栈时保留现有索引与采集配置，管理对应的现有资源，避免重复创建；用户指定的命名及未授权改动的部分必须保留。
- 产品资源类型约束只适用于本次涉及的资源，不据此删除既有非目标资源。

## 引用与命名规则

- 逻辑 ID 保留：用户明确指定的资源逻辑 ID 应逐字保留，`Ref` / `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用示例名称替代。
- `Ref` 的合法目标：已声明资源、已声明参数或支持的 ROS 伪参数。
- `Fn::GetAtt` 的合法目标：仅已声明资源的合法返回属性；不能把参数或伪参数作为被取属性的资源。两个运算符的合法目标集合不同，不得合并为同一组规则或混用。
- `ProjectName` 来源：已有项目用参数并通过 `Ref` 绑定；同栈新建项目用 `Fn::GetAtt` 取项目资源的 `Name`。最短局部示例（占位符）：

  ```json
  {
    "ProjectName": { "Fn::GetAtt": ["<项目资源逻辑ID>", "Name"] }
  }
  ```

- 需要用户提供的外部输入应参数化：通过 Parameters 声明并用 `Ref` 绑定，不硬编码业务名称；参数类型、`AssociationProperty`、约束与默认值按用户要求设置，不主动添加。参数规范见[模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)。
- 模板输出（Outputs）应通过 `Fn::GetAtt` 绑定各资源公布的真实返回属性：Project 的 `Name`，Logstore 的 `LogstoreName`、`ProjectName`；Index 未公布返回属性，输出应改绑项目或日志库的返回值。

## 易错差异

- 官方 schema 公布的保留天数属性是 `TTL`，不是 `Retention`；不得凭记忆或 API/SDK 参数习惯推断、替换 ROS 属性名。
- 全文索引中文支持开关的 ROS 属性名是 `IncludeChinese`（位于 `FullTextIndex` 内）；若既有模板出现其他写法（如 `Chinese`），应先核对目标官方 ROS schema 再决定沿用或修正，不得凭记忆混用。
- `FullTextIndex` 是 `Properties` 下的配置对象，`KeyIndices` 是 `Properties` 下的列表，字段属性属于列表项；不要平铺到资源顶层。
- 永久保留用 `PreserveStorage=true` 表达，而不是调大 `TTL`；启用 `AutoSplit` 时漏配 `MaxSplitShard` 是常见遗漏。
- Index 无公布返回属性；需要输出项目名或日志库名时，应绑定 Logstore 的 `ProjectName`、`LogstoreName` 或 Project 的 `Name`。
- 复用已有项目时不要重复创建 Project 资源；同一日志库重复创建索引会与现有索引冲突。

## 模板编写与必要校验

编写规则：

- 仅补充用户要求、必填或条件必填的属性，不主动补齐可选默认值；常用可选能力（如自动分裂、WebTracking、永久保存）可以介绍，启用时须满足其条件约束。
- 用户以文字明确指定的模式、规格或取值，应显式写入对应 ROS 属性，即使与服务默认值相同。
- 嵌套字段写明所属资源和完整属性路径，区分 `Properties`、配置对象（如 `FullTextIndex`）与列表项（如 `KeyIndices[]`）；不得凭字段名或 API/SDK 参数推断 ROS 层级。
- 任务必需但未确认的字段，查询目标官方 ROS 资源文档/schema；文档工具不可用或无法确认时，明确说明未确认，不得凭记忆猜测字段名或层级。
- 单次场景的选择（如保留天数、分区数、某阶段是否建索引）不构成产品全局限制，不得固化为通用规则。

必要校验（离线）：

- 模板为合法 JSON/YAML；ROS 原生模板的 `ROSTemplateFormatVersion` 为 `2015-09-01`；资源类型拼写正确。
- 资源类型、属性名与嵌套层级逐项对照官方 ROS schema；Logstore 与 Index 必填属性齐全，Index 的目标项目、日志库与目标日志库一致。
- 用户以文字指定的模式、版本或规格已逐项落实到对应 ROS 属性并显式写入（如日志库类型对应 `Mode`），即使等于服务默认值。
- 条件约束满足：`AutoSplit=true` 时已设置 `MaxSplitShard`；`PreserveStorage=true` 时 `TTL` 不生效，否则 `TTL` 在 1–3600 内；`FullTextIndex.Enable=true` 与非空 `KeyIndices` 至少其一。
- `Ref` / `Fn::GetAtt` 目标分别已声明且合法；`Fn::GetAtt` 的属性属于该资源公布的返回属性。用户指定的引用表达式逐项核对，即使知识库示例使用另一种有效写法，也按用户约束输出。
- 修改已有模板时，请求变更之外的部分均被保留；用户指定的逻辑 ID、命名与要求保留的内容逐字未改；资源集合与用户要求一致，未主动补齐可选默认属性。
- 以上仅为模板生成与离线校验，不宣称云 API 调用、部署、库存、权限或运行时健康已验证。

## 工具与重试指引

- 核对字段优先使用本离线知识页与官方资源文档；查询官方 schema 元数据属于编写期核对手段，不同于部署或库存调用，是否允许以当前任务约束为准。
- 文档搜索或元数据查询遇到临时故障（如域名解析失败、元数据暂不可用）时，短暂等待后重试同一调用一次；仍失败则如实报告临时故障，不要据此认定资源类型不受支持，可改用已提供的官方字段继续编写并标注未确认项。

## 官方来源

- `ALIYUN::SLS::Project`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-sls-project
- `ALIYUN::SLS::Logstore`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-sls-logstore
- `ALIYUN::SLS::Index`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-sls-index
- 官方模板仓库 SLS 示例：https://github.com/aliyun/ros-templates/blob/master/resources/sls/sls.yml

来源 URL 仅记录出处，使用本页不需要网络访问。
