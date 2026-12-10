# 配置日志存储与查询

返回[日志服务 SLS 主入口](knowledge://clouds/aliyun/products/sls/sls.md)。本页覆盖在项目下配置日志库（Logstore）与索引（Index）的选型、条件约束与易错边界；项目的新建、复用与查询见[创建或复用项目](knowledge://clouds/aliyun/products/sls/create-or-reuse-project.md)。

## 何时采用、依赖什么

- 承载日志写入：`ALIYUN::SLS::Logstore`，必填 `Properties.ProjectName`、`Properties.LogstoreName`。`ProjectName` 绑定已有项目参数或同栈 Project 的 `Name`，引用规则见主入口。
- 让数据可查询、可分析：`ALIYUN::SLS::Index`，必填 `Properties.ProjectName`、`Properties.LogstoreName`，共同定位同一项目下的一个日志库，须与目标日志库一致。同栈日志库用 `Fn::GetAtt` 取其 `LogstoreName` 返回属性，同时建立依赖。
- 部署日志库不等于已有日志流入；查询有结果依赖采集写入数据且索引覆盖目标字段，能力分层见主入口。

## 日志库的存储与写入决策

资源定义见[官方 ROS 文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-sls-logstore)。存储类型、分区数与保留策略应分别从写入、查询与成本角度评估，单次场景的取值不构成产品全局限制。

- 日志库类型 `Mode`：`standard`（标准型，支持查询与分析）或 `query`（查询型，面向查询）。用户以文字指定类型（如“标准”“查询”型）时显式写入对应取值，即使与服务默认一致也不省略。
- 数据保留：`TTL` 为整数，1–3600 天，按查询回溯需求与成本权衡；永久保存用 `PreserveStorage=true` 表达，此时 `TTL` 不生效，不要靠调大 `TTL` 表达永久保留。
- 写入吞吐：`ShardCount` 为初始分区数；写入量可能增长时启用 `AutoSplit`（Boolean）自动分裂分区，启用时必须设置 `MaxSplitShard` 作为分裂上限，按实际写入量与分区策略适配，精确取值范围以官方 schema 为准。漏配 `MaxSplitShard` 是常见遗漏。
- 端上直采：`EnableTracking` 是 WebTracking 数据采集开关，需要端上直采时启用，需要关闭 WebTracking 写入时置为 `false`。
- 返回属性（`Fn::GetAtt`）：`LogstoreName`、`ProjectName`，下游输出与 Index 绑定应使用这些真实返回值。
- 本页未列出的属性以官方 schema 为准，使用前查询确认，不得凭记忆或 API/SDK 参数推断。

## 索引配置决策

资源定义见[官方 ROS 文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-sls-index)。

- 条件约束：全文索引与字段索引至少启用一种。仅需全文检索时设置 `FullTextIndex.Enable=true`，可不设 `KeyIndices`；需要按字段过滤或统计分析时配置 `KeyIndices`。
- 全文索引：`Properties.FullTextIndex` 是配置对象，字段路径为 `FullTextIndex.Enable`（是否启用）、`FullTextIndex.CaseSensitive`（大小写敏感）、`FullTextIndex.IncludeChinese`（中文支持），均为 Boolean，属该对象而非资源顶层属性。
- 字段索引：`Properties.KeyIndices` 是列表，列表项字段为 `KeyIndices[].Name`（字段名）、`KeyIndices[].Type`（字段类型，`text`、`long`、`double` 为常见示例，完整取值见官方定义）、`KeyIndices[].EnableAnalytics`（是否启用统计分析）。字段索引不等于统计分析，`EnableAnalytics` 由查询分析需求决定。
- 返回属性：官方资源文档未公布 Index 的返回属性；不要对 Index 使用或虚构 `Fn::GetAtt`，需要输出项目名或日志库名时绑定 Logstore 的 `ProjectName`、`LogstoreName` 或 Project 的 `Name`。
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

- 投递与告警是 SLS 的下游能力（[产品文档](https://help.aliyun.com/zh/sls/)），依赖已存在的 Project 与 Logstore 及已写入、可查询的数据；基于查询/分析的告警还依赖索引配置与查询能力（`Mode` 为 `standard` 时支持查询与分析）。
- 本知识库离线资料未覆盖投递/告警的 ROS 资源类型与属性；编写相关模板前查询官方 ROS 资源文档确认 schema，无法确认时明确说明，不得凭 API/SDK 名称推断。

## 易错边界

- 区分资源名称与数据查询表达式：Project 的 `Name`、Logstore 的 `LogstoreName` 是资源标识，用于资源定位与 `Ref` / `Fn::GetAtt` 引用；SLS 搜索/SQL 分析语句是索引启用后的数据面检索语法，不得当作资源名称或 ROS 属性值填写。
- 保留天数属性是 `TTL`，不是 `Retention`；不得凭记忆或 API/SDK 参数习惯替换 ROS 属性名。
- 全文索引中文支持开关是 `FullTextIndex` 内的 `IncludeChinese`；既有模板出现其他写法（如 `Chinese`）时，先核对目标官方 ROS schema 再决定沿用或修正，不得凭记忆混用。
- `FullTextIndex` 是 `Properties` 下的配置对象，`KeyIndices` 是 `Properties` 下的列表，字段属性属于列表项；不要平铺到资源顶层，也不要凭字段名推断 ROS 层级。
- 永久保留用 `PreserveStorage=true`，不是调大 `TTL`；启用 `AutoSplit` 时漏配 `MaxSplitShard` 是常见遗漏。
- 同一日志库重复创建索引会与现有索引冲突；Index 无公布返回属性，输出改绑 Project 或 Logstore 的真实返回值。
